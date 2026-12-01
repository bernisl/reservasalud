"""Pruebas unitarias de las reglas puras del dominio (validar_solicitud)."""

from datetime import datetime

import pytest

from citas_api.dominio.errores import DatosNoValidos
from citas_api.dominio.modelos import normalizar_telefono, validar_solicitud

AHORA = datetime(2026, 11, 23, 9, 0)  # lunes


def test_solicitud_valida_devuelve_telefono_normalizado_e_intervalo():
    tel, ini, fin = validar_solicitud(
        "Paciente", "+34 600 111 222", "cardiologia", "2026-11-30T19:30:00", AHORA
    )
    assert (tel, ini, fin) == (
        "+34600111222",
        datetime(2026, 11, 30, 19, 30),
        datetime(2026, 11, 30, 20, 15),
    )


@pytest.mark.parametrize(
    ("paciente", "telefono", "especialidad", "inicio", "mensaje"),
    [
        ("P", "600111222", "traumatologia", "2026-11-30T10:00:00", "Especialidad desconocida"),
        ("", "600111222", "dermatologia", "2026-11-30T10:00:00", "Faltan datos del paciente"),
        ("P", "", "dermatologia", "2026-11-30T10:00:00", "Faltan datos del paciente"),
        ("P", "60011122", "dermatologia", "2026-11-30T10:00:00", "Teléfono no válido"),
        ("P", "600111222", "dermatologia", "mañana", "Fecha no válida"),
        ("P", "600111222", "dermatologia", "2026-11-23T08:45:00", "No se puede reservar"),
        ("P", "600111222", "dermatologia", "2026-11-28T10:00:00", "fin de semana"),
        ("P", "600111222", "dermatologia", "2026-11-30T10:10:00", "cada 15 minutos"),
        ("P", "600111222", "dermatologia", "2026-11-30T10:00:30", "cada 15 minutos"),
        ("P", "600111222", "dermatologia", "2026-11-30T07:45:00", "Fuera del horario"),
        ("P", "600111222", "dermatologia", "2026-11-30T19:45:00", "Fuera del horario"),
    ],
    ids=[
        "especialidad",
        "paciente-vacio",
        "telefono-vacio",
        "telefono-corto",
        "fecha-ilegible",
        "pasado",
        "sabado",
        "minuto-10",
        "con-segundos",
        "07:45",
        "19:45",
    ],
)
def test_reglas_de_validacion(paciente, telefono, especialidad, inicio, mensaje):
    with pytest.raises(DatosNoValidos, match=mensaje):
        validar_solicitud(paciente, telefono, especialidad, inicio, AHORA)


@pytest.mark.parametrize("telefono", ["600-111-222", "+34 600 abc 222"])
def test_telefono_con_caracteres_no_numericos(telefono):
    with pytest.raises(DatosNoValidos, match="Teléfono no válido"):
        normalizar_telefono(telefono)
