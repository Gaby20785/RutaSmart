"""RF14 · Anonimización de datos personales del cliente final en los logs.

Dos capas:
1. Funciones `mask_*` que el código usa al escribir mensajes que mencionan a un cliente.
2. `PersonalDataFilter`, un filtro de logging que, como red de seguridad, reemplaza
   teléfonos, correos y RUT que lleguen a cualquier log (incluidos los de uvicorn).
"""

import logging
import re

# 8 a 13 dígitos separados solo por espacios, con prefijo internacional opcional.
# No coincide con fechas (2026-11-30), horas, IP ni coordenadas.
PHONE_RE = re.compile(r"(?<![\w.:/-])(?:\+\d{1,3}[\s-]?)?\d(?:\s?\d){7,12}(?![\w.:/-])")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
RUT_RE = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b")

LOGGERS_TO_PROTECT = ("", "uvicorn", "uvicorn.error", "uvicorn.access", "app")


def mask_phone(phone: str | None) -> str:
    """+56 9 1234 5678 → ********5678 (solo los 4 últimos dígitos)."""
    digits = re.sub(r"\D", "", phone or "")
    if not digits:
        return ""
    return "*" * max(len(digits) - 4, 0) + digits[-4:]


def mask_name(name: str | None) -> str:
    """María José Pérez → M. J. P."""
    parts = [part for part in (name or "").split() if part]
    return " ".join(f"{part[0].upper()}." for part in parts)


def mask_email(email: str | None) -> str:
    """cliente@correo.cl → c***@correo.cl"""
    if not email or "@" not in email:
        return ""
    user, domain = email.split("@", 1)
    return f"{user[:1]}***@{domain}"


def redact(text: str) -> str:
    """Reemplaza datos personales reconocibles dentro de un texto libre."""
    text = EMAIL_RE.sub(lambda m: mask_email(m.group(0)), text)
    text = RUT_RE.sub("[RUT]", text)
    return PHONE_RE.sub(lambda m: mask_phone(m.group(0)), text)


class PersonalDataFilter(logging.Filter):
    """Filtro de logging que enmascara teléfonos, correos y RUT antes de escribir."""

    def filter(self, record: logging.LogRecord) -> bool:
        # Se limpian el mensaje y cada argumento por separado para no romper
        # formateadores que leen record.args (por ejemplo, el log de accesos de uvicorn).
        if isinstance(record.msg, str):
            record.msg = redact(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(redact(arg) if isinstance(arg, str) else arg for arg in record.args)
        elif isinstance(record.args, dict):
            record.args = {
                key: redact(value) if isinstance(value, str) else value
                for key, value in record.args.items()
            }
        return True


_FILTER = PersonalDataFilter()


def install_log_redaction() -> None:
    """Instala el filtro en los loggers y handlers principales (idempotente)."""
    for name in LOGGERS_TO_PROTECT:
        logger = logging.getLogger(name)
        if _FILTER not in logger.filters:
            logger.addFilter(_FILTER)
        for handler in logger.handlers:
            if _FILTER not in handler.filters:
                handler.addFilter(_FILTER)
