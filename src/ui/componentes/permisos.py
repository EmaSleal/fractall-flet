"""Condiciona controles de las vistas según los permisos del perfil (ADR-067).
Es solo cosmético: si algo se cuela, el backend responde 403 y la vista
muestra el mensaje (ApiSinPermiso)."""

import flet as ft

import rutas
from api import permisos as p
from api.errores import MENSAJE_SIN_PERMISO
from api.perfil import perfil_actual
from diseno import tokens

MENSAJE_SECCION_SIN_PERMISO = "No tiene permiso para ver esta sección."

# Permiso mínimo para entrar a cada ruta protegida (lectura para las
# secciones, el de la acción para los asistentes de creación).
REQUISITO_RUTA: dict[str, p.Requisito] = {
    rutas.FACTURAS: p.FACTURA_VER,
    rutas.FACTURAS_DETALLE: p.FACTURA_VER,
    rutas.FACTURAS_NUEVA: p.FACTURA_CREAR,
    rutas.FACTURAS_TIQUETES_NUEVA: p.FACTURA_CREAR,
    rutas.FACTURAS_NOTA_DEBITO_NUEVA: p.FACTURA_CREAR,
    rutas.FACTURAS_NOTA_CREDITO_NUEVA: p.FACTURA_ANULAR,
    rutas.CLIENTES: p.CLIENTE_VER,
    rutas.CLIENTES_DETALLE: p.CLIENTE_VER,
    rutas.CLIENTES_EXONERACIONES: p.CLIENTE_VER,
    rutas.CLIENTES_NUEVO: p.CLIENTE_CREAR,
    rutas.PRODUCTOS: p.PRODUCTO_VER,
    rutas.PRODUCTOS_DETALLE: p.PRODUCTO_VER,
    rutas.PRODUCTOS_NUEVO: p.PRODUCTO_CREAR,
    rutas.EMPRESA: p.EMPRESA_VER,
}


def texto_sin_permiso(mensaje: str = MENSAJE_SIN_PERMISO) -> ft.Text:
    return ft.Text(mensaje, theme_style=ft.TextThemeStyle.BODY_MEDIUM, color=tokens.GRAFITO)


async def aplicar_visibilidad(
    page: ft.Page, reglas: list[tuple[ft.Control, p.Requisito]]
) -> None:
    """Muestra cada control solo si el perfil cumple su requisito; los
    controles deben partir con visible=False."""
    perfil = await perfil_actual()
    for control, requisito in reglas:
        control.visible = p.cumple(perfil, requisito)
    page.update()


def condicionar(page: ft.Page, *reglas: tuple[ft.Control, p.Requisito]) -> None:
    page.run_task(aplicar_visibilidad, page, list(reglas))
