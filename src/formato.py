from datetime import date, datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo


ZONA_CR = ZoneInfo("America/Costa_Rica")
SIN_DATO = "—"


def _a_instante_cr(iso: str) -> datetime:
    """Parsea un instante ISO; sin offset se interpreta como UTC (ADR-065)."""
    valor = datetime.fromisoformat(iso.strip().replace("Z", "+00:00"))
    if valor.tzinfo is None:
        valor = valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(ZONA_CR)


def formatear_instante(iso: Optional[str]) -> str:
    """Instante -> dd/mm/aaaa HH:MM en America/Costa_Rica."""
    if not iso:
        return SIN_DATO
    try:
        return _a_instante_cr(iso).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return iso


def formatear_fecha_instante(iso: Optional[str]) -> str:
    """Instante -> dd/mm/aaaa (fecha de Costa Rica)."""
    if not iso:
        return SIN_DATO
    try:
        return _a_instante_cr(iso).strftime("%d/%m/%Y")
    except ValueError:
        return iso


def formatear_fecha_calendario(valor: Optional[str]) -> str:
    """Fecha de calendario (yyyy-MM-dd) -> dd/mm/aaaa, sin conversion de zona.

    Acepta 'yyyy-MM-ddTHH:MM:SS' tomando solo la parte de fecha.
    """
    if not valor:
        return SIN_DATO
    try:
        return date.fromisoformat(valor.strip()[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return valor


def fecha_a_iso(valor: datetime) -> str:
    return valor.strftime("%Y-%m-%d")


_SIMBOLOS_MONEDA = {"CRC": "₡", "USD": "$"}


def formatear_moneda(valor: float, moneda: str = "CRC") -> str:
    simbolo = _SIMBOLOS_MONEDA.get(moneda, moneda + " ")
    return f"{simbolo}{valor:,.2f}"
