from app.config import settings
from app.services.integrations import mapbox_directions, mapbox_geocode, send_sms


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_mapbox_directions_converts_geojson_order(monkeypatch):
    monkeypatch.setattr(settings, "mapbox_access_token", "token-de-prueba")
    requested = {}

    def fake_get(url, **kwargs):
        requested["url"] = url
        requested.update(kwargs)
        return FakeResponse(
            {
                "routes": [
                    {
                        "distance": 2500,
                        "duration": 600,
                        "geometry": {"coordinates": [[-3.7, 40.4], [-3.8, 40.5]]},
                        "legs": [{"steps": [{"maneuver": {"instruction": "Gira a la derecha"}}]}],
                    }
                ]
            }
        )

    monkeypatch.setattr("app.services.integrations.httpx.get", fake_get)
    result = mapbox_directions([(40.4, -3.7), (40.5, -3.8)])
    assert result["provider"] == "mapbox"
    assert result["geometry"] == [[40.4, -3.7], [40.5, -3.8]]
    assert result["distance_km"] == 2.5
    assert result["steps"] == ["Gira a la derecha"]
    assert requested["params"]["access_token"] == "token-de-prueba"


def test_mapbox_geocoder_uses_token_and_lon_lat_order(monkeypatch):
    monkeypatch.setattr(settings, "mapbox_access_token", "token-de-prueba")
    monkeypatch.setattr(
        "app.services.integrations.httpx.get",
        lambda *_args, **_kwargs: FakeResponse({"features": [{"center": [-3.7, 40.4]}]}),
    )
    assert mapbox_geocode("Calle Mayor, Madrid") == (40.4, -3.7)


def test_twilio_sms_is_a_demo_when_credentials_are_missing(monkeypatch):
    monkeypatch.setattr(settings, "sms_provider", "demo")
    assert send_sms("600000000", "Ruta asignada") == ("sms", "demo", None)


def test_twilio_sms_uses_account_credentials(monkeypatch):
    monkeypatch.setattr(settings, "sms_provider", "twilio")
    monkeypatch.setattr(settings, "twilio_account_sid", "AC-demo")
    monkeypatch.setattr(settings, "twilio_auth_token", "auth-demo")
    monkeypatch.setattr(settings, "twilio_from_number", "+15550000000")
    calls = {}

    def fake_post(url, **kwargs):
        calls["url"] = url
        calls.update(kwargs)
        return FakeResponse({"sid": "SM-demo"})

    monkeypatch.setattr("app.services.integrations.httpx.post", fake_post)
    assert send_sms("+15551112222", "Ruta asignada") == ("sms", "sent", None)
    assert calls["auth"] == ("AC-demo", "auth-demo")
    assert calls["data"]["To"] == "+15551112222"
