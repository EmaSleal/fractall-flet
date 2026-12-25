from dataclasses import dataclass
from typing import Any


MENSAJE_SIN_PERMISO = "No tiene permiso para realizar esta acción."


@dataclass
class ErrorApi:
    mensaje: str
    status: int


def normalizar_error(status: int, cuerpo: Any) -> ErrorApi:
    """El backend devuelve MensajeResponse{mensaje} de forma uniforme para errores."""
    if isinstance(cuerpo, dict) and isinstance(cuerpo.get("mensaje"), str):
        return ErrorApi(mensaje=cuerpo["mensaje"], status=status)
    if status == 403:
        return ErrorApi(mensaje=MENSAJE_SIN_PERMISO, status=status)
    return ErrorApi(mensaje="Ocurrió un error inesperado.", status=status)
