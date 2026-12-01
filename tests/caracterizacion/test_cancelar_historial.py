"""Caracterización de DELETE /citas/{id}, GET /pacientes/{telefono}/citas y /especialidades."""

from tests.caracterizacion.conftest import dia_laborable, solicitud


def test_cancelar_con_antelacion_devuelve_204_y_envia_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=10)
    cita = cliente.post("/citas", json=solicitud(inicio=inicio.isoformat())).json()
    buzon_sms.limpiar()

    r = cliente.delete(f"/citas/{cita['id']}")

    assert r.status_code == 204
    assert buzon_sms.mensajes() == [
        {
            "para": "34600111222@sms.reservasalud.test",
            "asunto": "Cita cancelada",
            "texto": "ReservaSalud: se ha cancelado su cita de dermatologia del"
            f" {inicio:%d/%m/%Y} a las 10:00. Ref. {cita['id']}",
        }
    ]


def test_cancelar_dos_veces_devuelve_409(cliente):
    cita = cliente.post("/citas", json=solicitud()).json()
    cliente.delete(f"/citas/{cita['id']}")

    r = cliente.delete(f"/citas/{cita['id']}")

    assert r.status_code == 409
    assert r.json() == {"detail": "La cita ya estaba cancelada"}


def test_cancelar_cita_inexistente_devuelve_404(cliente, buzon_sms):
    r = cliente.delete("/citas/999")

    assert r.status_code == 404
    assert r.json() == {"detail": "La cita no existe"}
    assert buzon_sms.mensajes() == []


def test_cita_cancelada_libera_el_hueco(cliente):
    inicio = dia_laborable(hora=13).isoformat()
    a = cliente.post("/citas", json=solicitud(telefono="600111001", inicio=inicio)).json()
    cliente.post("/citas", json=solicitud(telefono="600111002", inicio=inicio))
    cliente.delete(f"/citas/{a['id']}")

    r = cliente.post("/citas", json=solicitud(telefono="600111003", inicio=inicio))

    assert r.status_code == 201
    assert r.json()["profesional"] == "Dr. Pablo Santos"


def test_historial_ordenado_por_fecha_y_con_estado(cliente):
    tarde = dia_laborable(dias_vista=14, hora=12)
    pronto = dia_laborable(dias_vista=7, hora=9)
    t = "600111333"
    c1 = cliente.post("/citas", json=solicitud(telefono=t, inicio=tarde.isoformat())).json()
    c2 = cliente.post(
        "/citas",
        json=solicitud(telefono=t, especialidad="cardiologia", inicio=pronto.isoformat()),
    ).json()
    cliente.delete(f"/citas/{c1['id']}")

    r = cliente.get("/pacientes/600 111 333/citas")

    assert r.status_code == 200
    assert r.json() == [
        {**c2, "estado": "activa"},
        {**c1, "estado": "cancelada"},
    ]


def test_paciente_sin_citas_recibe_lista_vacia(cliente):
    cliente.post("/citas", json=solicitud(telefono="600111001"))

    r = cliente.get("/pacientes/699999999/citas")

    assert r.status_code == 200
    assert r.json() == []


def test_especialidades_con_su_duracion(cliente):
    r = cliente.get("/especialidades")

    assert r.status_code == 200
    assert r.json() == [
        {"especialidad": "cardiologia", "duracion_min": 45},
        {"especialidad": "dermatologia", "duracion_min": 30},
        {"especialidad": "medicina_general", "duracion_min": 30},
    ]
