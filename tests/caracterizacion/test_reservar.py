"""Caracterización de POST /citas: fija lo que la versión 0.9 HACE hoy, sea correcto o no."""

import pytest

from tests.caracterizacion.conftest import dia_laborable, solicitud


def test_cardiologia_dura_45_minutos(cliente):
    inicio = dia_laborable(hora=9)

    r = cliente.post(
        "/citas", json=solicitud(especialidad="cardiologia", inicio=inicio.isoformat())
    )

    assert r.status_code == 201
    assert r.json()["fin"] == inicio.replace(minute=45).isoformat()
    assert r.json()["profesional"] == "Dra. Lucía Ferrer"


def test_hora_ocupada_asigna_el_siguiente_profesional(cliente):
    inicio = dia_laborable(hora=11).isoformat()

    primera = cliente.post("/citas", json=solicitud(telefono="600111001", inicio=inicio))
    segunda = cliente.post("/citas", json=solicitud(telefono="600111002", inicio=inicio))

    assert [primera.status_code, segunda.status_code] == [201, 201]
    assert [primera.json()["profesional"], segunda.json()["profesional"]] == [
        "Dr. Pablo Santos",
        "Dra. Elena Vidal",
    ]


def test_todos_ocupados_devuelve_409_sin_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=12).isoformat()
    cliente.post("/citas", json=solicitud(telefono="600111001", inicio=inicio))
    cliente.post("/citas", json=solicitud(telefono="600111002", inicio=inicio))
    buzon_sms.limpiar()

    r = cliente.post("/citas", json=solicitud(telefono="600111003", inicio=inicio))

    assert r.status_code == 409
    assert r.json() == {"detail": "No hay profesionales libres"}
    assert buzon_sms.mensajes() == []


def test_telefono_con_espacios_se_normaliza(cliente, buzon_sms):
    r = cliente.post("/citas", json=solicitud(telefono="+34 600 111 222"))

    assert r.status_code == 201
    assert buzon_sms.mensajes()[0]["para"] == "34600111222@sms.reservasalud.test"


def test_texto_exacto_del_sms_de_confirmacion(cliente, buzon_sms):
    inicio = dia_laborable(hora=16, minuto=15)

    r = cliente.post(
        "/citas", json=solicitud(especialidad="medicina_general", inicio=inicio.isoformat())
    )

    assert r.status_code == 201
    assert buzon_sms.mensajes() == [
        {
            "para": "34600111222@sms.reservasalud.test",
            "asunto": "Cita confirmada",
            "texto": f"ReservaSalud: cita de medicina_general el {inicio:%d/%m/%Y} a las 16:15"
            " con Dr. Javier Ortega. Ref. 1",
        }
    ]


@pytest.mark.parametrize(
    ("cambios", "detalle"),
    [
        ({"especialidad": "traumatologia"}, "Especialidad desconocida"),
        ({"paciente": ""}, "Faltan datos del paciente"),
        ({"telefono": "60011122"}, "Teléfono no válido"),
        ({"telefono": "600-111-222"}, "Teléfono no válido"),
        ({"inicio": "mañana a las diez"}, "Fecha no válida"),
        ({"inicio": "2020-01-06T10:00:00"}, "No se puede reservar en el pasado"),
    ],
    ids=[
        "especialidad",
        "paciente-vacio",
        "telefono-corto",
        "telefono-guiones",
        "fecha-ilegible",
        "fecha-pasada",
    ],
)
def test_datos_no_validos_devuelven_422_sin_sms(cliente, buzon_sms, cambios, detalle):
    r = cliente.post("/citas", json=solicitud(**cambios))

    assert r.status_code == 422
    assert r.json() == {"detail": detalle}
    assert buzon_sms.mensajes() == []


def test_cardiologia_10_00_y_10_15_van_a_la_misma_profesional(cliente):
    # COMPORTAMIENTO SOSPECHOSO, fijado a propósito (Issue «Citas solapadas en cardiología»).
    # La cita de las 10:00 dura 45 minutos, así que la Dra. Ferrer está ocupada hasta las 10:45.
    # Aun así, la de las 10:15 también se le asigna a ella: el sistema solo comprueba si otra cita
    # EMPIEZA a la misma hora, no si se solapa. En una clínica, dos pacientes a la vez con la
    # misma cardióloga. No se corrige en el Lab 2: se refactoriza sin cambiar comportamiento.
    diez = dia_laborable(hora=10)

    a = cliente.post(
        "/citas",
        json=solicitud(telefono="600111001", especialidad="cardiologia", inicio=diez.isoformat()),
    )
    b = cliente.post(
        "/citas",
        json=solicitud(
            telefono="600111002",
            especialidad="cardiologia",
            inicio=diez.replace(minute=15).isoformat(),
        ),
    )

    assert [a.status_code, b.status_code] == [201, 201]
    assert a.json()["profesional"] == "Dra. Lucía Ferrer"
    assert b.json()["profesional"] == "Dra. Lucía Ferrer"
