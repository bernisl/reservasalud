"""Caracterización del horario de consulta: partición de equivalencia y valores límite."""

from datetime import timedelta

import pytest

from tests.caracterizacion.conftest import dia_laborable, solicitud

FUERA = (422, "Fuera del horario de consulta")
CADA_15 = (422, "Las citas empiezan cada 15 minutos")
VALIDA = (201, None)


@pytest.mark.parametrize(
    ("hora", "minuto", "esperado"),
    [
        # Clases de equivalencia (un representante de cada una)
        (7, 0, FUERA),  # antes de la apertura
        (10, 0, VALIDA),  # dentro del horario, múltiplo de 15
        (20, 0, FUERA),  # después del último inicio permitido
        (10, 10, CADA_15),  # minuto que no es múltiplo de 15
        # Valores límite de la apertura (08:00), con paso de 15 minutos
        (7, 45, FUERA),
        (8, 0, VALIDA),
        (8, 15, VALIDA),
        # Valores límite del último inicio (19:30), con paso de 15 minutos
        (19, 15, VALIDA),
        (19, 30, VALIDA),
        (19, 45, FUERA),
    ],
    ids=[
        "EP-07:00",
        "EP-10:00",
        "EP-20:00",
        "EP-10:10",
        "07:45",
        "08:00",
        "08:15",
        "19:15",
        "19:30",
        "19:45",
    ],
)
def test_hora_de_inicio(cliente, hora, minuto, esperado):
    inicio = dia_laborable(hora=hora, minuto=minuto)

    r = cliente.post("/citas", json=solicitud(inicio=inicio.isoformat()))

    estado, detalle = esperado
    assert r.status_code == estado
    if detalle:
        assert r.json() == {"detail": detalle}


def test_sabado_no_abre(cliente, buzon_sms):
    d = dia_laborable(dias_vista=14)
    sabado = d + timedelta(days=5 - d.weekday())

    r = cliente.post("/citas", json=solicitud(inicio=sabado.isoformat()))

    assert r.status_code == 422
    assert r.json() == {"detail": "La consulta no abre en fin de semana"}
    assert buzon_sms.mensajes() == []


def test_cardiologia_a_las_19_30_termina_a_las_20_15(cliente):
    # Pregunta incómoda: el último inicio permitido es 19:30, pero una cita de cardiología dura
    # 45 minutos y termina a las 20:15, después del cierre. La API la acepta: el horario solo
    # se comprueba con la hora de inicio, nunca con la de fin.
    inicio = dia_laborable(hora=19, minuto=30)

    r = cliente.post(
        "/citas", json=solicitud(especialidad="cardiologia", inicio=inicio.isoformat())
    )

    assert r.status_code == 201
    assert r.json()["fin"] == (inicio + timedelta(minutes=45)).isoformat()
    assert r.json()["fin"].endswith("T20:15:00")
