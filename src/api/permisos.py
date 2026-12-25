"""Helper único de permisos del perfil (ADR-067). Solo cosmético: el backend
es la autoridad y responde 403 si falta el permiso."""

from typing import Iterable, Optional, Union

from .perfil import PerfilUsuario

Requisito = Union[str, tuple[str, ...]]

# Permisos de lectura que habilitan cada sección (mismo criterio que la web).
EMPRESA_VER = "empresa.ver_configuracion"
EMPRESA_EDITAR = "empresa.editar_configuracion"
EMPRESA_CERTIFICADO = "empresa.gestionar_certificado"
EMPRESA_AMBIENTE = "empresa.gestionar_ambiente_hacienda"
CLIENTE_VER = "cliente.ver"
CLIENTE_CREAR = "cliente.crear"
CLIENTE_EDITAR = "cliente.editar"
PRODUCTO_VER = "producto.ver"
PRODUCTO_CREAR = "producto.crear"
PRODUCTO_EDITAR = "producto.editar"
PRODUCTO_DESACTIVAR = "producto.desactivar"
FACTURA_VER = "factura.ver"
FACTURA_CREAR = "factura.crear"
FACTURA_ANULAR = "factura.anular"
FACTURA_REENVIAR = "factura.reenviar"


def tiene_permiso(perfil: Optional[PerfilUsuario], codigo: str) -> bool:
    return perfil is not None and codigo in perfil.permisos


def tiene_algun_permiso(perfil: Optional[PerfilUsuario], codigos: Iterable[str]) -> bool:
    return any(tiene_permiso(perfil, c) for c in codigos)


def cumple(perfil: Optional[PerfilUsuario], requisito: Requisito) -> bool:
    """`str` = ese permiso; `tuple` = al menos uno (igual que tieneAlguno)."""
    if isinstance(requisito, str):
        return tiene_permiso(perfil, requisito)
    return tiene_algun_permiso(perfil, requisito)
