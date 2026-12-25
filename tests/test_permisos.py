import httpx
import pytest

import rutas
from api import cliente, perfil as modulo_perfil
from api.cliente import ApiFallo, ApiSinPermiso
from api.errores import MENSAJE_SIN_PERMISO, normalizar_error
from api.perfil import EmpresaResumen, PerfilUsuario
from api.permisos import cumple, tiene_algun_permiso, tiene_permiso
from ui.componentes.permisos import REQUISITO_RUTA
from ui.componentes.shell_protegido import items_nav_visibles


def _perfil(*permisos: str) -> PerfilUsuario:
    return PerfilUsuario(
        usuario_id="u1",
        nombre="Ana",
        email="a@b.cr",
        mfa_habilitado=False,
        empresa_activa=EmpresaResumen("e1", "Acme", None, None, None),
        permisos=list(permisos),
    )


PERFIL_CONSULTA = _perfil("factura.ver", "reporte.ver")
PERFIL_EMPLEADO = _perfil(
    "producto.crear", "producto.editar", "producto.ver", "producto.desactivar",
    "cliente.crear", "cliente.editar", "cliente.ver",
    "factura.crear", "factura.ver", "factura.reenviar",
)  # fmt: skip


def test_tiene_permiso():
    assert tiene_permiso(PERFIL_CONSULTA, "factura.ver")
    assert not tiene_permiso(PERFIL_CONSULTA, "factura.crear")
    assert not tiene_permiso(None, "factura.ver")


def test_tiene_algun_permiso_y_cumple():
    assert tiene_algun_permiso(PERFIL_CONSULTA, ["cliente.crear", "factura.ver"])
    assert not tiene_algun_permiso(PERFIL_CONSULTA, ["cliente.crear", "cliente.ver"])
    assert cumple(PERFIL_CONSULTA, ("cliente.ver", "reporte.ver"))
    assert not cumple(PERFIL_CONSULTA, "empresa.ver_configuracion")


def test_navegacion_consulta_solo_facturas():
    rutas_visibles = [r for r, _, _ in items_nav_visibles(PERFIL_CONSULTA)]
    assert rutas_visibles == [rutas.FACTURAS]


def test_navegacion_empleado_facturacion_sin_empresa():
    rutas_visibles = [r for r, _, _ in items_nav_visibles(PERFIL_EMPLEADO)]
    assert rutas_visibles == [rutas.FACTURAS, rutas.CLIENTES, rutas.PRODUCTOS]


def test_navegacion_sin_perfil_oculta_todo():
    assert items_nav_visibles(None) == []


def test_ruta_nota_credito_exige_anular_y_empleado_no_entra():
    assert not cumple(PERFIL_EMPLEADO, REQUISITO_RUTA[rutas.FACTURAS_NOTA_CREDITO_NUEVA])
    assert cumple(PERFIL_EMPLEADO, REQUISITO_RUTA[rutas.FACTURAS_NUEVA])
    assert not cumple(PERFIL_CONSULTA, REQUISITO_RUTA[rutas.CLIENTES])


def test_normalizar_error_403_sin_cuerpo_usa_mensaje_por_defecto():
    assert normalizar_error(403, None).mensaje == MENSAJE_SIN_PERMISO


class _HttpFalso:
    def __init__(self, respuesta: httpx.Response):
        self._respuesta = respuesta

    async def request(self, *args, **kwargs):
        return self._respuesta


async def test_peticion_403_devuelve_api_sin_permiso_con_mensaje_del_backend(monkeypatch):
    respuesta = httpx.Response(
        403, json={"mensaje": "No tienes permiso para realizar esta acción."}
    )
    monkeypatch.setattr(cliente, "_obtener_cliente_http", lambda: _HttpFalso(respuesta))

    resultado = await cliente.peticion("GET", "/empresa")

    assert isinstance(resultado, ApiSinPermiso)
    assert isinstance(resultado, ApiFallo)  # los llamadores existentes siguen funcionando
    assert resultado.error.status == 403
    assert resultado.error.mensaje == "No tienes permiso para realizar esta acción."


async def test_peticion_403_sin_cuerpo_usa_mensaje_por_defecto(monkeypatch):
    monkeypatch.setattr(
        cliente, "_obtener_cliente_http", lambda: _HttpFalso(httpx.Response(403))
    )
    resultado = await cliente.peticion("POST", "/facturas")
    assert isinstance(resultado, ApiSinPermiso)
    assert resultado.error.mensaje == MENSAJE_SIN_PERMISO


async def test_peticion_binaria_403_devuelve_api_sin_permiso(monkeypatch):
    monkeypatch.setattr(
        cliente, "_obtener_cliente_http", lambda: _HttpFalso(httpx.Response(403))
    )
    assert isinstance(await cliente.peticion_binaria("GET", "/facturas/1/pdf"), ApiSinPermiso)


async def test_otros_errores_siguen_siendo_api_fallo_simple(monkeypatch):
    monkeypatch.setattr(
        cliente,
        "_obtener_cliente_http",
        lambda: _HttpFalso(httpx.Response(404, json={"mensaje": "no existe"})),
    )
    resultado = await cliente.peticion("GET", "/x")
    assert type(resultado) is ApiFallo


async def test_perfil_actual_usa_cache_y_se_invalida(monkeypatch):
    llamadas = []

    async def falsa(metodo, ruta, **kw):
        llamadas.append(ruta)
        return cliente.ApiExito(
            datos={
                "usuarioId": "u1",
                "nombre": "Ana",
                "email": "a@b.cr",
                "mfaHabilitado": False,
                "empresaActiva": {"empresaId": "e1"},
                "permisos": ["factura.ver"],
            }
        )

    monkeypatch.setattr(modulo_perfil, "peticion_autenticada", falsa)
    modulo_perfil.invalidar_perfil()
    primero = await modulo_perfil.perfil_actual()
    segundo = await modulo_perfil.perfil_actual()
    assert primero is segundo and len(llamadas) == 1
    modulo_perfil.invalidar_perfil()
    await modulo_perfil.perfil_actual()
    assert len(llamadas) == 2
    modulo_perfil.invalidar_perfil()
