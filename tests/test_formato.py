import time

import pytest

from formato import (
    formatear_fecha_calendario,
    formatear_fecha_instante,
    formatear_instante,
)


@pytest.fixture(params=["UTC", "Asia/Tokyo"])
def tz_proceso(request, monkeypatch):
    monkeypatch.setenv("TZ", request.param)
    time.tzset()
    yield request.param
    monkeypatch.undo()
    time.tzset()


def test_instante_cr(tz_proceso):
    assert formatear_instante("2027-01-01T05:00:00Z") == "31/12/2026 23:00"
    assert formatear_instante("2027-01-01T05:00:00+00:00") == "31/12/2026 23:00"


def test_fecha_instante_cr(tz_proceso):
    assert formatear_fecha_instante("2027-01-01T05:00:00Z") == "31/12/2026"


def test_instante_sin_offset_es_utc(tz_proceso):
    assert formatear_instante("2027-01-01T05:00:00") == "31/12/2026 23:00"
    assert formatear_fecha_instante("2027-01-01T05:00:00") == "31/12/2026"


def test_calendario_sin_conversion(tz_proceso):
    assert formatear_fecha_calendario("2026-12-24") == "24/12/2026"
    assert formatear_fecha_calendario("2026-12-24T00:00:00") == "24/12/2026"


def test_vacios(tz_proceso):
    for f in (formatear_instante, formatear_fecha_instante, formatear_fecha_calendario):
        assert f(None) == "—"
        assert f("") == "—"


def test_invalido_devuelve_valor_crudo():
    assert formatear_instante("basura") == "basura"
    assert formatear_fecha_calendario("basura") == "basura"
