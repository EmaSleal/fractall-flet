import pytest

from api.cliente import ApiExito, ApiFallo
from api.cliente_autenticado import SesionExpirada
from api.errores import ErrorApi
from api.facturas import _factura_detalle_desde
from estado_hacienda import (
    MENSAJE_RECARGA_FALLIDA,
    MENSAJE_SESION_EXPIRADA,
    TEXTO_APOYO,
    aviso_reenvio,
    describir_estado_hacienda as d,
    ejecutar_reenvio,
)
from ui.componentes.bloque_estado_hacienda import construir_bloque_estado, construir_boton_reenviar

T_COM = "Hacienda no respondió; el sistema reintentará automáticamente (intento 3 de 10)."
T_ERR3 = "No se pudo confirmar la factura con Hacienda después de 10 intentos."
T_CFG = "Hay un problema con la credencial o el certificado de Hacienda de la empresa."
T_REC = "Hacienda no aceptó el envío de esta factura."


@pytest.mark.parametrize(
    "args,esperado",
    [
        (("GENERADO", None, None, False), ("ninguno", None, False, "ninguna")),
        (("FIRMADO", None, None, False), ("ninguno", None, False, "ninguna")),
        (("ENVIADO", "PENDIENTE", 1, False), ("ninguno", None, False, "ninguna")),
        (("ENVIADO", "ERROR_COMUNICACION", 3, False), ("info", T_COM, False, "ninguna")),
        (("ERROR", "ERROR_COMUNICACION", 10, True), ("advertencia", T_ERR3, True, "reenviar")),
        (("ERROR", "PENDIENTE", 10, True), ("advertencia", T_ERR3, True, "reenviar")),
        (("ERROR", None, 10, True), ("advertencia", T_ERR3, True, "reenviar")),
        (
            ("ERROR", "ERROR_CONFIGURACION", 2, True),
            ("advertencia", T_CFG, True, "revisar_configuracion_y_reenviar"),
        ),
        (("ERROR", "ERROR_RECEPCION", 1, True), ("error", T_REC, True, "reenviar_secundario")),
        (
            ("RECHAZADO", "RECHAZADO", 1, False),
            ("error", "Hacienda rechazó esta factura.", True, "emitir_nueva"),
        ),
        (
            ("FIRMADO", None, None, True),
            (
                "advertencia",
                "La factura está firmada pero no se ha enviado a Hacienda.",
                False,
                "reenviar",
            ),
        ),
        (("ACEPTADO", "ACEPTADO", 1, False), ("ninguno", None, False, "ninguna")),
    ],
)
def test_tabla(args, esperado):
    p = d(*args)
    assert (p.tono, p.titulo, p.detalle, p.accion) == esperado


def test_intentos_nulos_omiten_la_cifra():
    assert (
        d("ENVIADO", "ERROR_COMUNICACION", None, False).titulo
        == "Hacienda no respondió; el sistema reintentará automáticamente."
    )
    assert (
        d("ERROR", None, None, True).titulo
        == "No se pudo confirmar la factura con Hacienda después de varios intentos."
    )


def test_textos_de_apoyo_literales():
    assert TEXTO_APOYO["reenviar"] == 'Use "Reenviar factura" para intentarlo de nuevo.'
    assert TEXTO_APOYO["emitir_nueva"] == (
        "Un comprobante rechazado no tiene efecto fiscal. Corrija los datos y emita una nueva factura."
    )
    assert TEXTO_APOYO["reenviar_secundario"].startswith("Reenviar el mismo comprobante")
    assert TEXTO_APOYO["revisar_configuracion_y_reenviar"].startswith("Revise la credencial")


@pytest.mark.parametrize(
    "estado,ultimo,tipo,texto",
    [
        ("ACEPTADO", None, "exito", "Hacienda aceptó la factura."),
        ("ENVIADO", None, "info", "Factura enviada; esperando la respuesta de Hacienda."),
        ("RECHAZADO", None, "error", "Hacienda rechazó la factura."),
        ("ERROR", "ERROR_CONFIGURACION", "advertencia", T_CFG),
        ("ERROR", "ERROR_RECEPCION", "advertencia", T_REC),
        ("ERROR", "ERROR_COMUNICACION", "advertencia", T_ERR3),
        ("FIRMADO", None, "info", "Factura enviada; esperando la respuesta de Hacienda."),
    ],
)
def test_aviso_reenvio(estado, ultimo, tipo, texto):
    a = aviso_reenvio(estado, ultimo, 10)
    assert (a.tipo, a.texto) == (tipo, texto)


def _factura(**extra):
    return _factura_detalle_desde({"id": "f-1", "estado": "ERROR", **extra})


def _textos(c):
    if isinstance(getattr(c, "value", None), str):
        yield c.value
    if isinstance(getattr(c, "content", None), str):
        yield c.content
    for h in getattr(c, "controls", None) or []:
        yield from _textos(h)
    if getattr(c, "content", None) is not None and not isinstance(c.content, str):
        yield from _textos(c.content)


def test_bloque_muestra_titulo_detalle_y_apoyo():
    f = _factura(
        ultimoResultadoConsulta="ERROR_RECEPCION", mensajeRespuesta="XML inválido", reenviable=True
    )
    textos = list(_textos(construir_bloque_estado(None, f)))
    assert T_REC in textos and "XML inválido" in textos
    assert TEXTO_APOYO["reenviar_secundario"] in textos


def test_bloque_enviado_informativo_sin_mensaje():
    f = _factura(estado="ENVIADO", ultimoResultadoConsulta="ERROR_COMUNICACION",
                 intentosEnvio=3, mensajeRespuesta="oculto")
    textos = list(_textos(construir_bloque_estado(None, f)))
    assert T_COM in textos and "oculto" not in textos


def test_bloque_aceptado_sin_bloque():
    assert construir_bloque_estado(None, _factura(estado="ACEPTADO")) is None


def test_boton_secundario_es_outlined():
    import flet as ft

    b = construir_boton_reenviar(None, _factura(ultimoResultadoConsulta="ERROR_RECEPCION",
                                                reenviable=True), None, None)
    assert isinstance(b, ft.OutlinedButton)
    b = construir_boton_reenviar(None, _factura(reenviable=True), None, None)
    assert not isinstance(b, ft.OutlinedButton)


class _Boton:
    disabled = False
    content = "Reenviar factura"


class _Arnes:
    def __init__(self, reenviar, recargado=True, recarga_lanza=False):
        self.boton, self.errores, self.avisos, self.act = _Boton(), [], [], 0
        self._reenviar, self._rec, self._lanza = reenviar, recargado, recarga_lanza
        self.estado_boton_en_recarga = None

    async def reenviar(self, _id):
        return await self._reenviar()

    async def recargar(self):
        self.estado_boton_en_recarga = (self.boton.disabled, self.boton.content)
        if self._lanza:
            raise SesionExpirada()
        return self._rec

    async def correr(self):
        await ejecutar_reenvio(
            "f-1",
            reenviar=self.reenviar,
            recargar=self.recargar,
            boton=self.boton,
            actualizar=lambda: setattr(self, "act", self.act + 1),
            mostrar_error=self.errores.append,
            mostrar_aviso=self.avisos.append,
        )


def _exito(**extra):
    async def f():
        return ApiExito(datos=_factura(**extra))

    return f


@pytest.mark.parametrize(
    "extra,texto",
    [
        ({"estado": "ACEPTADO"}, "Hacienda aceptó la factura."),
        ({"estado": "ENVIADO"}, "Factura enviada; esperando la respuesta de Hacienda."),
        ({"estado": "RECHAZADO"}, "Hacienda rechazó la factura."),
        ({"estado": "ERROR", "ultimoResultadoConsulta": "ERROR_CONFIGURACION"}, T_CFG),
    ],
)
async def test_handler_exito_avisa_segun_estado_devuelto(extra, texto):
    h = _Arnes(_exito(**extra))
    await h.correr()
    assert [a.texto for a in h.avisos] == [texto]
    assert h.estado_boton_en_recarga == (True, "Reenviando...")
    assert h.errores == [None]


async def test_handler_409_restaura_boton_y_muestra_mensaje():
    async def f():
        return ApiFallo(error=ErrorApi(mensaje="Reenvío en curso.", status=409))

    h = _Arnes(f)
    await h.correr()
    assert h.errores == ["Reenvío en curso."]
    assert h.avisos == []
    assert (h.boton.disabled, h.boton.content) == (False, "Reenviar factura")


async def test_handler_409_sin_mensaje_usa_respaldo():
    async def f():
        return ApiFallo(error=ErrorApi(mensaje="", status=409))

    h = _Arnes(f)
    await h.correr()
    assert h.errores == ["No se puede reenviar la factura en este momento."]


async def test_handler_falla_recarga_reactiva_boton():
    h = _Arnes(_exito(estado="ENVIADO"), recargado=False)
    await h.correr()
    assert (h.boton.disabled, h.boton.content) == (False, "Reenviar factura")
    assert h.errores[-1] == MENSAJE_RECARGA_FALLIDA


async def test_handler_sesion_expirada_en_recarga_reactiva_boton():
    h = _Arnes(_exito(estado="ENVIADO"), recarga_lanza=True)
    await h.correr()
    assert (h.boton.disabled, h.boton.content) == (False, "Reenviar factura")
    assert h.errores[-1] == MENSAJE_RECARGA_FALLIDA


async def test_handler_sesion_expirada_en_reenvio():
    async def f():
        raise SesionExpirada()

    h = _Arnes(f)
    await h.correr()
    assert h.errores == [MENSAJE_SESION_EXPIRADA]
    assert (h.boton.disabled, h.boton.content) == (False, "Reenviar factura")
