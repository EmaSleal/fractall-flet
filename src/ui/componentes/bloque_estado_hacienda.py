from typing import Awaitable, Callable, Optional

import flet as ft

import rutas
from api.facturas import FacturaDetalle, reenviar_factura
from diseno import tokens
from estado_hacienda import (
    TEXTO_APOYO,
    TEXTO_BOTON_REENVIAR,
    AvisoReenvio,
    describir_estado_hacienda,
    ejecutar_reenvio,
)

COLOR_TONO = {
    "info": tokens.ESTADO_PENDIENTE,
    "advertencia": tokens.ESTADO_ERROR_COMUNICACION,
    "error": tokens.ESTADO_RECHAZADO,
}
COLOR_AVISO = {
    "exito": tokens.ESTADO_ACEPTADO,
    "info": tokens.ESTADO_PENDIENTE,
    "advertencia": tokens.ESTADO_ERROR_COMUNICACION,
    "error": tokens.ESTADO_RECHAZADO,
}


def accion_de(factura: FacturaDetalle) -> str:
    return describir_estado_hacienda(
        factura.estado, factura.ultimo_resultado_consulta, factura.intentos_envio, factura.reenviable
    ).accion


def construir_bloque_estado(page: ft.Page, factura: FacturaDetalle) -> Optional[ft.Control]:
    p = describir_estado_hacienda(
        factura.estado, factura.ultimo_resultado_consulta, factura.intentos_envio, factura.reenviable
    )
    if p.tono == "ninguno":
        return None
    color = COLOR_TONO[p.tono]
    controles: list[ft.Control] = [
        ft.Text(p.titulo, theme_style=ft.TextThemeStyle.TITLE_SMALL, color=color)
    ]
    if p.detalle:
        if factura.codigo_respuesta:
            controles.append(
                ft.Text(
                    f"Código: {factura.codigo_respuesta}",
                    theme_style=ft.TextThemeStyle.BODY_SMALL,
                    font_family=tokens.FUENTE_MONO,
                )
            )
        if factura.mensaje_respuesta:
            controles.append(
                ft.Text(factura.mensaje_respuesta, theme_style=ft.TextThemeStyle.BODY_MEDIUM)
            )
    apoyo = TEXTO_APOYO[p.accion]
    if apoyo:
        if p.accion == "revisar_configuracion_y_reenviar":
            # Flet tiene página de empresa con la configuración de credenciales.
            controles.append(
                ft.TextButton(content=apoyo, on_click=lambda e: page.navigate(rutas.EMPRESA))
            )
        else:
            controles.append(
                ft.Text(apoyo, theme_style=ft.TextThemeStyle.BODY_SMALL, color=tokens.GRAFITO)
            )
    return ft.Container(
        padding=16,
        border=ft.Border.all(1, color),
        border_radius=tokens.RADIO_LG,
        content=ft.Column(spacing=4, controls=controles),
    )


def construir_boton_reenviar(
    page: ft.Page,
    factura: FacturaDetalle,
    recargar: Callable[[], Awaitable[bool]],
    mostrar_error: Callable[[Optional[str]], None],
) -> ft.Control:
    secundario = accion_de(factura) == "reenviar_secundario"
    boton = (ft.OutlinedButton if secundario else ft.Button)(content=TEXTO_BOTON_REENVIAR)

    def mostrar_aviso(aviso: AvisoReenvio) -> None:
        page.show_dialog(ft.SnackBar(content=aviso.texto, bgcolor=COLOR_AVISO[aviso.tipo]))

    async def al_reenviar(e) -> None:
        await ejecutar_reenvio(
            factura.id,
            reenviar=reenviar_factura,
            recargar=recargar,
            boton=boton,
            actualizar=page.update,
            mostrar_error=mostrar_error,
            mostrar_aviso=mostrar_aviso,
        )

    boton.on_click = al_reenviar
    return boton
