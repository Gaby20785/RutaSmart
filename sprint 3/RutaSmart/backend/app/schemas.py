import re
from base64 import b64decode
from binascii import Error as Base64Error
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models import OrderStatus, Role, RouteStatus, StopStatus


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Usuarios y autenticación ----------


class UserOut(ORMModel):
    id: int
    email: str
    full_name: str
    role: Role
    is_active: bool


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=72)
    role: Role


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Conductores ----------


class DriverBase(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=6, max_length=30)
    license_number: str = Field(min_length=3, max_length=30)


class DriverCreate(DriverBase):
    """Si se indican email y contraseña, se crea también la cuenta de acceso del conductor."""

    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=72)

    @model_validator(mode="after")
    def account_fields_together(self):
        if (self.email is None) != (self.password is None):
            raise ValueError("Para crear la cuenta del conductor indica email y contraseña")
        return self


class DriverUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, min_length=6, max_length=30)
    license_number: str | None = Field(default=None, min_length=3, max_length=30)
    is_active: bool | None = None


class DriverOut(DriverBase, ORMModel):
    id: int
    is_active: bool
    user_id: int | None


class DriverBrief(ORMModel):
    id: int
    full_name: str
    phone: str


# ---------- Vehículos ----------


def _normalize_plate(value: str) -> str:
    return value.replace(" ", "").replace("-", "").upper()


class VehicleBase(BaseModel):
    plate: str = Field(min_length=4, max_length=15)
    model: str = Field(default="", max_length=80)
    capacity_kg: float = Field(gt=0, le=40000)
    capacity_m3: float = Field(gt=0, le=100)
    driver_id: int | None = None

    @field_validator("plate")
    @classmethod
    def normalize_plate(cls, v: str) -> str:
        return _normalize_plate(v)


class VehicleCreate(VehicleBase):
    pass


class VehicleUpdate(BaseModel):
    plate: str | None = Field(default=None, min_length=4, max_length=15)
    model: str | None = Field(default=None, max_length=80)
    capacity_kg: float | None = Field(default=None, gt=0, le=40000)
    capacity_m3: float | None = Field(default=None, gt=0, le=100)
    driver_id: int | None = None
    is_active: bool | None = None

    @field_validator("plate")
    @classmethod
    def normalize_plate(cls, v: str | None) -> str | None:
        return _normalize_plate(v) if v else v


class VehicleBrief(ORMModel):
    id: int
    plate: str
    model: str
    capacity_kg: float
    capacity_m3: float


class VehicleOut(VehicleBase, ORMModel):
    id: int
    is_active: bool
    is_broken: bool
    driver: DriverBrief | None


# ---------- Pedidos ----------


class OrderBase(BaseModel):
    reference: str = Field(min_length=1, max_length=40)
    customer_name: str = Field(min_length=2, max_length=120)
    customer_phone: str = Field(default="", max_length=30)
    address: str = Field(min_length=5, max_length=255)
    delivery_date: date
    window_start: time
    window_end: time
    weight_kg: float = Field(gt=0, le=5000)
    volume_m3: float = Field(gt=0, le=50)
    service_minutes: int = Field(default=5, ge=1, le=120)

    @model_validator(mode="after")
    def window_is_valid(self):
        if self.window_end <= self.window_start:
            raise ValueError("La hora de fin de la ventana debe ser posterior a la de inicio")
        return self


class OrderCreate(OrderBase):
    """Si no se indican lat/lng, la dirección se geocodifica automáticamente."""

    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def coordinates_together(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Indica latitud y longitud, o ninguna de las dos")
        return self


class OrderOut(OrderBase, ORMModel):
    id: int
    lat: float
    lng: float
    status: OrderStatus


class ImportRowError(BaseModel):
    row: int
    reference: str | None
    error: str


class ImportResult(BaseModel):
    created: int
    errors: list[ImportRowError]


# ---------- Rutas ----------


class OptimizeRequest(BaseModel):
    plan_date: date
    vehicle_ids: list[int] | None = None
    # True: reparte el trabajo entre conductores (algo más de km). False: mínimos km.
    balance_workload: bool = True


class StopOut(ORMModel):
    id: int
    sequence: int
    eta: time
    order: OrderOut
    status: StopStatus
    arrived_at: datetime | None
    arrived_lat: float | None
    arrived_lng: float | None
    completed_at: datetime | None
    delivery_notes: str | None
    failure_reason: str | None
    has_signature: bool = False
    has_photo: bool = False

    @model_validator(mode="before")
    @classmethod
    def add_evidence_flags(cls, obj):
        if not isinstance(obj, dict):
            obj = {
                "id": obj.id,
                "sequence": obj.sequence,
                "eta": obj.eta,
                "order": obj.order,
                "status": obj.status,
                "arrived_at": obj.arrived_at,
                "arrived_lat": obj.arrived_lat,
                "arrived_lng": obj.arrived_lng,
                "completed_at": obj.completed_at,
                "delivery_notes": obj.delivery_notes,
                "failure_reason": obj.failure_reason,
                "has_signature": bool(obj.signature_data),
                "has_photo": bool(obj.photo_data),
            }
        return obj


class RouteOut(ORMModel):
    id: int
    vehicle: VehicleBrief
    driver: DriverBrief | None
    distance_km: float
    duration_min: int
    load_kg: float
    load_m3: float
    start_time: time
    end_time: time
    stops: list[StopOut]
    status: RouteStatus
    assigned_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None


class AvailableDriverOut(ORMModel):
    id: int
    full_name: str
    phone: str
    is_available: bool


class RouteAssignmentIn(BaseModel):
    driver_id: int = Field(gt=0)


class CheckInIn(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class DeliveryCompleteIn(BaseModel):
    status: Literal[StopStatus.delivered, StopStatus.failed]
    notes: str | None = Field(default=None, max_length=1000)
    failure_reason: str | None = Field(default=None, max_length=300)
    signature_data: str | None = Field(default=None, max_length=2_800_000)
    photo_data: str | None = Field(default=None, max_length=2_800_000)

    @field_validator("signature_data", "photo_data")
    @classmethod
    def validate_image_data(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not re.fullmatch(r"data:image/(?:png|jpeg);base64,[A-Za-z0-9+/]+={0,2}", value):
            raise ValueError("La evidencia debe ser una imagen PNG o JPEG válida")
        mime, payload = value.split(";base64,", maxsplit=1)
        try:
            image = b64decode(payload, validate=True)
        except (Base64Error, ValueError) as exc:
            raise ValueError("La evidencia contiene datos de imagen inválidos") from exc
        if mime == "data:image/png" and not image.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("El archivo no contiene una imagen PNG válida")
        if mime == "data:image/jpeg" and not image.startswith(b"\xff\xd8\xff"):
            raise ValueError("El archivo no contiene una imagen JPEG válida")
        return value

    @model_validator(mode="after")
    def evidence_for_outcome(self):
        if self.status == StopStatus.delivered and not (self.signature_data and self.photo_data):
            raise ValueError("Para marcar una entrega como realizada se requiere firma y foto")
        if self.status == StopStatus.failed and not self.failure_reason:
            raise ValueError("Indica el motivo para registrar una entrega fallida")
        return self


class DriverNotificationOut(ORMModel):
    id: int
    route_id: int
    message: str
    channel: str
    status: str
    created_at: datetime
    read_at: datetime | None


class RouteDirectionsOut(BaseModel):
    provider: str
    distance_km: float
    duration_min: int
    geometry: list[list[float]]
    steps: list[str]


class IntegrationStatusOut(BaseModel):
    mapbox_configured: bool
    geocoder: str
    sms_configured: bool
    notification_mode: str


class DriverPositionIn(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    accuracy_m: float | None = Field(default=None, ge=0, le=100_000)
    # RF11: hora de envío del teléfono, para medir la latencia extremo a extremo.
    client_sent_at: datetime | None = None


class DriverPositionOut(BaseModel):
    route_id: int
    driver_id: int
    driver_name: str
    vehicle_plate: str
    plan_date: date
    lat: float
    lng: float
    accuracy_m: float | None
    updated_at: datetime
    client_sent_at: datetime | None = None


# ---------- RF10 · Cliente final ----------


class CustomerNotificationOut(ORMModel):
    id: int
    order_id: int
    route_id: int
    reference: str
    phone_masked: str
    channel: str
    status: str
    tracking_url: str
    created_at: datetime


class PublicPositionOut(BaseModel):
    lat: float
    lng: float
    updated_at: datetime


class PublicTrackingOut(BaseModel):
    """Lo que ve el cliente final: sin nombre, teléfono ni dirección completa (RF14)."""

    reference: str
    delivery_date: date
    status: str
    status_label: str
    eta_from: time | None
    eta_to: time | None
    stops_before: int | None
    driver_first_name: str | None
    vehicle_position: PublicPositionOut | None
    destination_lat: float
    destination_lng: float
    completed_at: datetime | None


class BreakdownIn(BaseModel):
    reason: str = Field(min_length=5, max_length=300)


class ReassignedOrderOut(BaseModel):
    order_id: int
    reference: str
    route_id: int
    driver_name: str


class ReassignmentOut(BaseModel):
    id: int
    broken_route_id: int
    vehicle_id: int
    vehicle_plate: str
    reason: str
    moved_orders: list[int]
    assignments: list[ReassignedOrderOut]
    created_at: datetime


class KpiDayOut(BaseModel):
    date: date
    delivered: int
    failed: int
    total: int
    avg_minutes: float | None
    success_rate_pct: float | None


class KpiReportOut(BaseModel):
    start_date: date
    end_date: date
    driver_id: int | None
    delivered: int
    failed: int
    total: int
    avg_minutes: float | None
    success_rate_pct: float | None
    days: list[KpiDayOut]


class UnassignedOut(BaseModel):
    order: OrderOut
    reason: str


class RoutePlanOut(BaseModel):
    id: int
    plan_date: date
    created_at: datetime | None
    total_distance_km: float
    baseline_distance_km: float
    savings_pct: float
    orders_planned: int
    vehicles_used: int
    routes: list[RouteOut]
    unassigned: list[UnassignedOut]


class DepotOut(BaseModel):
    name: str
    lat: float
    lng: float


class AppConfigOut(BaseModel):
    depot: DepotOut
    shift_start: time
    shift_end: time
