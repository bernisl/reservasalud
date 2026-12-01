"""Pruebas unitarias de los casos de uso: sin base de datos, sin red, sin reloj real."""

from datetime import datetime, timedelta

import pytest

from citas_api.aplicacion.citas import CancelarCita, ConsultarHistorial, ReservarCita
from citas_api.dominio.errores import (
    CitaNoEncontrada,
    DatosNoValidos,
    OperacionNoPermitida,
    SinDisponibilidad,
)
from tests.unit.dobles import NotificadorEspia, RelojFijo, RepositorioEnMemoria

AHORA = datetime(2026, 11, 23, 9, 0)  # lunes
LUNES_10 = "2026-11-30T10:00:00"
MARTES_10 = datetime(2026, 11, 24, 10, 0)  # 25 horas después de AHORA


@pytest.fixture
def repo():
    return RepositorioEnMemoria()


@pytest.fixture
def espia():
    return NotificadorEspia()


@pytest.fixture
def reloj():
    return RelojFijo(AHORA)


@pytest.fixture
def reservar(repo, espia, reloj):
    return ReservarCita(repo, espia, reloj)


@pytest.fixture
def cancelar(repo, espia, reloj):
    return CancelarCita(repo, espia, reloj)


def test_reserva_asigna_primer_profesional_libre_y_notifica(reservar, espia):
    cita = reservar("Paciente Uno", "600 111 222", "dermatologia", LUNES_10)
    assert (cita.id, cita.profesional.nombre) == (1, "Dr. Pablo Santos")
    assert cita.fin == datetime(2026, 11, 30, 10, 30)
    assert espia.enviados == [
        (
            "600111222",
            "Cita confirmada",
            "ReservaSalud: cita de dermatologia el 30/11/2026 a las 10:00"
            " con Dr. Pablo Santos. Ref. 1",
        )
    ]


def test_segunda_reserva_a_la_misma_hora_va_al_siguiente(reservar):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    assert reservar("B", "600111333", "dermatologia", LUNES_10).profesional.id == 5


def test_sin_profesionales_libres_lanza_sin_disponibilidad_y_no_envia_sms(reservar, espia):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    reservar("B", "600111333", "dermatologia", LUNES_10)
    espia.enviados.clear()

    with pytest.raises(SinDisponibilidad, match="No hay profesionales libres"):
        reservar("C", "600111444", "dermatologia", LUNES_10)

    assert espia.enviados == []


def test_reserva_no_valida_no_guarda_ni_notifica(reservar, repo, espia):
    with pytest.raises(DatosNoValidos, match="Especialidad desconocida"):
        reservar("A", "600111222", "traumatologia", LUNES_10)

    assert repo.historial("600111222") == []
    assert espia.enviados == []


def test_cancelar_cita_inexistente_lanza_cita_no_encontrada(cancelar, espia):
    with pytest.raises(CitaNoEncontrada, match="La cita no existe"):
        cancelar(99)
    assert espia.enviados == []


def test_cancelar_cita_pasada_se_rechaza(reservar, cancelar, reloj, repo):
    cita = reservar("A", "600111222", "dermatologia", MARTES_10.isoformat())
    reloj.momento = MARTES_10 + timedelta(minutes=1)

    with pytest.raises(OperacionNoPermitida, match="La cita ya ha pasado"):
        cancelar(cita.id)

    assert repo.obtener(cita.id).estado == "activa"


def test_cancelar_dos_veces_se_rechaza(reservar, cancelar):
    cita = reservar("A", "600111222", "dermatologia", LUNES_10)
    cancelar(cita.id)

    with pytest.raises(OperacionNoPermitida, match="La cita ya estaba cancelada"):
        cancelar(cita.id)


# --- Regla de las 24 horas: valores límite con el reloj controlado ------------------------
# comprobar_cancelable rechaza si (inicio - ahora) < 24 h. Con «<», exactamente 24 h se permite.


@pytest.mark.parametrize(
    ("antelacion", "se_permite"),
    [
        (timedelta(hours=24, minutes=1), True),
        (timedelta(hours=24), True),
        (timedelta(hours=23, minutes=59), False),
    ],
    ids=["24h01m-se-permite", "24h00m-se-permite", "23h59m-se-rechaza"],
)
def test_regla_de_las_24_horas(reservar, cancelar, reloj, repo, espia, antelacion, se_permite):
    cita = reservar("A", "600111222", "dermatologia", MARTES_10.isoformat())
    espia.enviados.clear()
    reloj.momento = MARTES_10 - antelacion

    if se_permite:
        cancelar(cita.id)
        assert repo.obtener(cita.id).estado == "cancelada"
        assert espia.enviados == [
            (
                "600111222",
                "Cita cancelada",
                "ReservaSalud: se ha cancelado su cita de dermatologia del 24/11/2026"
                " a las 10:00. Ref. 1",
            )
        ]
    else:
        with pytest.raises(OperacionNoPermitida, match="24 horas de antelación"):
            cancelar(cita.id)
        assert repo.obtener(cita.id).estado == "activa"
        assert espia.enviados == []


def test_cita_cancelada_libera_el_hueco(reservar, cancelar):
    a = reservar("A", "600111222", "dermatologia", LUNES_10)
    cancelar(a.id)
    assert reservar("B", "600111333", "dermatologia", LUNES_10).profesional.id == 4


def test_historial_normaliza_espacios_y_ordena_por_fecha(reservar, repo):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    reservar("A", "600111222", "cardiologia", MARTES_10.isoformat())
    reservar("B", "600111999", "dermatologia", LUNES_10)

    citas = ConsultarHistorial(repo)("600 111 222")

    assert [c.inicio for c in citas] == [MARTES_10, datetime(2026, 11, 30, 10, 0)]
