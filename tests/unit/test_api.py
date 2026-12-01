"""La capa HTTP montada con dobles: traduce los errores de dominio a 404, 409 y 422."""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from citas_api.api.app import Dependencias, crear_app, dependencias_de_produccion
from tests.unit.dobles import NotificadorEspia, RelojFijo, RepositorioEnMemoria

AHORA = datetime(2026, 11, 23, 9, 0)
SOLICITUD = {
    "paciente": "Paciente Prueba Uno",
    "telefono": "600 111 222",
    "especialidad": "dermatologia",
    "inicio": "2026-11-30T10:00:00",
}


@pytest.fixture
def espia():
    return NotificadorEspia()


@pytest.fixture
def cliente(espia):
    deps = Dependencias(RepositorioEnMemoria(), espia, RelojFijo(AHORA))
    return TestClient(crear_app(deps))


def test_reservar_devuelve_201_con_la_cita(cliente, espia):
    r = cliente.post("/citas", json=SOLICITUD)

    assert r.status_code == 201
    assert r.json() == {
        "id": 1,
        "profesional": "Dr. Pablo Santos",
        "especialidad": "dermatologia",
        "inicio": "2026-11-30T10:00:00",
        "fin": "2026-11-30T10:30:00",
    }
    assert len(espia.enviados) == 1


def test_datos_no_validos_se_traducen_a_422(cliente):
    r = cliente.post("/citas", json={**SOLICITUD, "especialidad": "traumatologia"})

    assert r.status_code == 422
    assert r.json() == {"detail": "Especialidad desconocida"}


def test_sin_disponibilidad_se_traduce_a_409(cliente):
    cliente.post("/citas", json=SOLICITUD)
    cliente.post("/citas", json={**SOLICITUD, "telefono": "600111333"})

    r = cliente.post("/citas", json={**SOLICITUD, "telefono": "600111444"})

    assert r.status_code == 409
    assert r.json() == {"detail": "No hay profesionales libres"}


def test_cita_no_encontrada_se_traduce_a_404(cliente):
    r = cliente.delete("/citas/99")

    assert r.status_code == 404
    assert r.json() == {"detail": "La cita no existe"}


def test_cancelar_dos_veces_se_traduce_a_409(cliente):
    cliente.post("/citas", json=SOLICITUD)
    assert cliente.delete("/citas/1").status_code == 204

    r = cliente.delete("/citas/1")

    assert r.status_code == 409
    assert r.json() == {"detail": "La cita ya estaba cancelada"}


def test_historial_con_estado(cliente):
    cliente.post("/citas", json=SOLICITUD)

    r = cliente.get("/pacientes/600 111 222/citas")

    assert r.status_code == 200
    assert r.json()[0]["estado"] == "activa"


def test_salud_y_especialidades(cliente):
    assert cliente.get("/salud").json() == {"estado": "ok"}
    assert [e["duracion_min"] for e in cliente.get("/especialidades").json()] == [45, 30, 30]


def test_sin_database_url_no_arranca(monkeypatch):
    # Las credenciales no tienen valor por defecto en el código: sin la variable, no arranca.
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        dependencias_de_produccion()
