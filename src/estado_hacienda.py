"""Presentación del estado ante Hacienda (ADR-066).

Fuente única de textos: fractall/docs/presentacion-estado-hacienda.md. Copiar
literal; la web (fractall-frontend/lib/estado-hacienda.ts) muestra los mismos.
Módulo sin dependencias de Flet.
"""

from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Optional

from api.cliente import ApiFallo
from api.cliente_autenticado import SesionExpirada

TEXTO_APOYO: dict[str, Optional[str]] = {
    "ninguna": None,
    "reenviar": 'Use "Reenviar factura" para intentarlo de nuevo.',
    "revisar_configuracion_y_reenviar": (
        "Revise la credencial y el certificado de Hacienda de la empresa y luego reenvíe la factura."
    ),
    "reenviar_secundario": (
        "Reenviar el mismo comprobante probablemente dará el mismo resultado. "
        "Si la causa indica un dato incorrecto, corríjalo y emita una nueva factura."
    ),
    "emitir_nueva": (
        "Un comprobante rechazado no tiene efecto fiscal. "
        "Corrija los datos y emita una nueva factura."
    ),
}

MENSAJE_REENVIO_FALLIDO = "No se puede reenviar la factura en este momento."
MENSAJE_SESION_EXPIRADA = "Su sesión expiró. Inicie sesión de nuevo."
MENSAJE_RECARGA_FALLIDA = (
    "La factura se reenvió, pero no se pudo actualizar la vista. Recargue la página."
)
TEXTO_BOTON_REENVIAR = "Reenviar factura"
TEXTO_BOTON_REENVIANDO = "Reenviando..."
_AVISO_ENVIADO = "Factura enviada; esperando la respuesta de Hacienda."


@dataclass(frozen=True)
class PresentacionEstado:
    tono: str  # ninguno | info | advertencia | error
    titulo: Optional[str]
    detalle: bool  # True: mostrar mensaje_respuesta del backend
    accion: str


@dataclass(frozen=True)
class AvisoReenvio:
    tipo: str  # exito | info | error | advertencia
    texto: str


_SIN_BLOQUE = PresentacionEstado("ninguno", None, False, "ninguna")


def describir_estado_hacienda(
    estado: str,
    ultimo_resultado_consulta: Optional[str],
    intentos_envio: Optional[int],
    reenviable: bool,
) -> PresentacionEstado:
    if estado == "ENVIADO" and ultimo_resultado_consulta == "ERROR_COMUNICACION":
        titulo = "Hacienda no respondió; el sistema reintentará automáticamente"
        titulo += "." if intentos_envio is None else f" (intento {intentos_envio} de 10)."
        return PresentacionEstado("info", titulo, False, "ninguna")
    if estado == "ERROR":
        if ultimo_resultado_consulta == "ERROR_CONFIGURACION":
            return PresentacionEstado(
                "advertencia",
                "Hay un problema con la credencial o el certificado de Hacienda de la empresa.",
                True,
                "revisar_configuracion_y_reenviar",
            )
        if ultimo_resultado_consulta == "ERROR_RECEPCION":
            return PresentacionEstado(
                "error", "Hacienda no aceptó el envío de esta factura.", True, "reenviar_secundario"
            )
        # Fila 3 y fallback para combinaciones no listadas.
        cifra = "varios" if intentos_envio is None else str(intentos_envio)
        return PresentacionEstado(
            "advertencia",
            f"No se pudo confirmar la factura con Hacienda después de {cifra} intentos.",
            True,
            "reenviar",
        )
    if estado == "RECHAZADO":
        return PresentacionEstado("error", "Hacienda rechazó esta factura.", True, "emitir_nueva")
    if estado == "FIRMADO" and reenviable:
        return PresentacionEstado(
            "advertencia",
            "La factura está firmada pero no se ha enviado a Hacienda.",
            False,
            "reenviar",
        )
    return _SIN_BLOQUE


def aviso_reenvio(
    estado: str, ultimo_resultado_consulta: Optional[str], intentos_envio: Optional[int]
) -> AvisoReenvio:
    """Aviso posterior a un reenvío exitoso (HTTP 2xx), según el estado devuelto."""
    if estado == "ACEPTADO":
        return AvisoReenvio("exito", "Hacienda aceptó la factura.")
    if estado == "RECHAZADO":
        return AvisoReenvio("error", "Hacienda rechazó la factura.")
    if estado == "ERROR":
        titulo = describir_estado_hacienda("ERROR", ultimo_resultado_consulta, intentos_envio, True).titulo
        return AvisoReenvio("advertencia", titulo or MENSAJE_REENVIO_FALLIDO)
    # ENVIADO y estados no previstos: no afirmar un resultado.
    return AvisoReenvio("info", _AVISO_ENVIADO)


async def ejecutar_reenvio(
    factura_id: str,
    *,
    reenviar: Callable[[str], Awaitable[Any]],
    recargar: Callable[[], Awaitable[bool]],
    boton: Any,
    actualizar: Callable[[], None],
    mostrar_error: Callable[[Optional[str]], None],
    mostrar_aviso: Callable[[AvisoReenvio], None],
) -> None:
    """Handler del botón Reenviar. `recargar` devuelve True si la vista se rearmó."""

    def restaurar_boton() -> None:
        boton.disabled = False
        boton.content = TEXTO_BOTON_REENVIAR
        actualizar()

    boton.disabled = True
    boton.content = TEXTO_BOTON_REENVIANDO
    actualizar()

    try:
        resultado = await reenviar(factura_id)
    except SesionExpirada:
        restaurar_boton()
        mostrar_error(MENSAJE_SESION_EXPIRADA)
        return
    if isinstance(resultado, ApiFallo):
        restaurar_boton()
        mostrar_error(resultado.error.mensaje or MENSAJE_REENVIO_FALLIDO)
        return

    mostrar_error(None)
    factura = resultado.datos
    if factura is not None:
        mostrar_aviso(
            aviso_reenvio(factura.estado, factura.ultimo_resultado_consulta, factura.intentos_envio)
        )
    else:
        mostrar_aviso(aviso_reenvio("", None, None))
    try:
        recargado = await recargar()
    except SesionExpirada:
        recargado = False
    if not recargado:
        restaurar_boton()
        mostrar_error(MENSAJE_RECARGA_FALLIDA)
