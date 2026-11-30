"""Conectores externos de RutaSmart. Las credenciales se leen del entorno."""

from typing import Any
from urllib.parse import quote

import httpx

from app.config import settings


class IntegrationError(Exception):
    """Error controlado al comunicarse con un proveedor externo."""


def mapbox_directions(coordinates: list[tuple[float, float]]) -> dict[str, Any]:
    """Obtiene un trayecto por calles; las coordenadas de entrada son (latitud, longitud)."""
    if not settings.mapbox_access_token:
        raise IntegrationError(
            "Mapbox no está configurado; se utiliza el recorrido de demostración"
        )
    if not 2 <= len(coordinates) <= 25:
        raise IntegrationError("El trayecto debe contener entre 2 y 25 coordenadas")

    encoded = ";".join(f"{lng},{lat}" for lat, lng in coordinates)
    url = f"https://api.mapbox.com/directions/v5/mapbox/driving/{encoded}"
    try:
        response = httpx.get(
            url,
            params={
                "access_token": settings.mapbox_access_token,
                "geometries": "geojson",
                "overview": "full",
                "steps": "true",
                "language": "es",
            },
            timeout=12,
        )
        response.raise_for_status()
        route = response.json()["routes"][0]
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise IntegrationError("No se pudo obtener el recorrido de Mapbox") from exc

    steps = [
        step["maneuver"]["instruction"]
        for leg in route.get("legs", [])
        for step in leg.get("steps", [])
    ]
    return {
        "provider": "mapbox",
        "distance_km": round(route["distance"] / 1000, 2),
        "duration_min": round(route["duration"] / 60),
        "geometry": [[lat, lng] for lng, lat in route["geometry"]["coordinates"]],
        "steps": steps,
    }


def mapbox_geocode(address: str) -> tuple[float, float]:
    if not settings.mapbox_access_token:
        raise IntegrationError(
            "Mapbox no está configurado; indica coordenadas o configura el geocodificador"
        )
    url = f"https://api.mapbox.com/geocoding/v5/mapbox.places/{quote(address, safe='')}"
    try:
        response = httpx.get(
            url,
            params={"access_token": settings.mapbox_access_token, "limit": 1},
            timeout=8,
        )
        response.raise_for_status()
        center = response.json()["features"][0]["center"]
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise IntegrationError(f"No se pudo geocodificar la dirección: {address}") from exc
    return float(center[1]), float(center[0])


def send_sms(to_number: str, body: str) -> tuple[str, str, str | None]:
    """Envía SMS por Twilio; devuelve el canal/estado sin impedir una asignación válida."""
    credentials = (
        settings.sms_provider == "twilio"
        and settings.twilio_account_sid
        and settings.twilio_auth_token
        and settings.twilio_from_number
    )
    if not credentials or not to_number:
        return "sms", "demo", None

    try:
        response = httpx.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{settings.twilio_account_sid}/Messages.json",
            auth=(settings.twilio_account_sid, settings.twilio_auth_token),
            data={"From": settings.twilio_from_number, "To": to_number, "Body": body},
            timeout=10,
        )
        response.raise_for_status()
    except httpx.HTTPError:
        return (
            "sms",
            "demo",
            "No se pudo contactar con Twilio; se conserva el aviso dentro de la aplicación",
        )
    return "sms", "sent", None
