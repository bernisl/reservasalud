Herramienta: Claude (Anthropic) dentro de Claude Code · Fecha: 2026-12-01 · Revisión en un chat, no en el PR · Archivo revisado: src/citas_api/servicio_citas.py de la etiqueta lab2-inicio (versión 0.9 original)

Prompt: "Actúa como revisor senior de código Python. Revisa este archivo como si fuera un Pull Request. Para cada problema indica: línea, principio o regla que incumple, gravedad (alta, media, baja) y una propuesta concreta de cambio. Incluye diseño (SOLID), seguridad, pruebas y estilo."

---

## Revisión de `servicio_citas.py`

### Seguridad

1. **Línea 179-183 · Inyección SQL (CWE-89) · Gravedad: alta.**
   `historial` construye la consulta con un f-string: `f" WHERE telefono = '{tel}' ORDER BY inicio"`. El teléfono llega de la URL, así que un valor como `x' OR '1'='1` devuelve las citas de todos los pacientes.
   **Propuesta:** usar un parámetro con nombre, como en el resto del archivo: `text("... WHERE telefono = :t ORDER BY inicio")` con `{"t": tel}`. Añadir una prueba de regresión.

2. **Línea 33 · Credenciales en el código · Gravedad: media.**
   La URL por defecto de la base de datos incluye usuario y contraseña (`reservasalud:reservasalud`). Si la variable `DATABASE_URL` no está definida en producción, el servicio intentará conectarse con esas credenciales.
   **Propuesta:** no dar valor por defecto en producción y fallar al arrancar si falta `DATABASE_URL`, o leer las credenciales de un gestor de secretos.

3. **Líneas 131 y 172 · Conexión SMTP sin cifrar · Gravedad: media.**
   `smtplib.SMTP(...)` envía el teléfono y el contenido de la cita en claro. No se llama a `starttls()`.
   **Propuesta:** usar `smtp.starttls()` (o `SMTP_SSL`) cuando el servidor lo soporte, configurable por variable de entorno.

### Diseño (SOLID)

4. **Líneas 29-201 · SRP (responsabilidad única) · Gravedad: alta.**
   `ServicioCitas` crea las tablas, valida la solicitud, elige profesional, persiste, envía SMS y traduce a errores HTTP. Tiene muchos motivos para cambiar.
   **Propuesta:** separar validación (dominio), casos de uso (reservar, cancelar, historial), repositorio y notificador.

5. **Líneas 35, 131, 172, 80 y 153-155 · DIP (inversión de dependencias) · Gravedad: alta.**
   La clase crea sus dependencias (`create_engine`, `smtplib.SMTP`, `datetime.now()`). No se pueden sustituir en una prueba.
   **Propuesta:** inyectar por el constructor un repositorio, un notificador y un reloj definidos como interfaces (`typing.Protocol`).

6. **Líneas 70-86, 150-157 · La lógica de negocio lanza `HTTPException` · Gravedad: media.**
   El servicio sabe que vive detrás de FastAPI. Si mañana se usa desde una tarea programada o una cola, los errores no tienen sentido.
   **Propuesta:** excepciones de dominio propias (`DatosNoValidos`, `SinDisponibilidad`...) y un manejador en la capa HTTP que las traduzca a 404/409/422.

7. **Líneas 88-91 · OCP / dos fuentes de verdad · Gravedad: media.**
   La duración se calcula con `if esp == "cardiologia": 45 else 30`, aunque ya existe `DURACIONES` en la línea 15. Una especialidad nueva de 60 minutos obligaría a tocar dos sitios, y `/especialidades` podría mentir.
   **Propuesta:** `fin = inicio + timedelta(minutes=DURACIONES[esp])`.

### Corrección y fiabilidad

8. **Líneas 100-106 · Disponibilidad mal calculada · Gravedad: alta.**
   Solo se comprueba si otra cita empieza exactamente a la misma hora (`inicio = :i`). Una cita de cardiología de 10:00 a 10:45 no impide otra a las 10:15 con la misma profesional.
   **Propuesta:** comprobar solapamiento de intervalos: `inicio < :fin AND fin > :inicio`.

9. **Líneas 99-119 · Condición de carrera al reservar · Gravedad: media.**
   Dos peticiones simultáneas pueden ver al mismo profesional libre y reservarlo las dos, porque la comprobación y el `INSERT` no están protegidos.
   **Propuesta:** una restricción única o de exclusión en la base de datos (`EXCLUDE USING gist` sobre el intervalo) o `SELECT ... FOR UPDATE` sobre el profesional.

10. **Líneas 121-133 y 163-174 · SMS fuera de la transacción y conexión sin cerrar si falla · Gravedad: media.**
    La cita se confirma en la base de datos y después se envía el SMS. Si el envío falla, el cliente recibe un 500 pero la cita queda creada. Además, si `send_message` lanza una excepción, `s.quit()` no se ejecuta.
    **Propuesta:** `with smtplib.SMTP(...) as s:` para cerrar siempre la conexión, y decidir qué hacer si falla el SMS (reintentar o encolar).

11. **Líneas 80 y 153-155 · `datetime.now()` sin zona horaria y llamado dos veces · Gravedad: media.**
    En `cancelar`, `datetime.now()` se evalúa dos veces; además las fechas son "naive", así que el resultado depende de la zona horaria del servidor.
    **Propuesta:** tomar `ahora` una sola vez de un reloj inyectado y usar fechas con zona horaria (`Europe/Madrid`).

### Rendimiento

12. **Líneas 186-191 · Consultas N+1 en `historial` · Gravedad: baja.**
    Por cada cita se lanza otra consulta para el nombre del profesional.
    **Propuesta:** un `JOIN` con `profesionales` en la consulta principal.

### Duplicación y estilo

13. **Líneas 121-133 y 163-174 · DRY · Gravedad: media.**
    El código que monta y envía el correo-SMS está repetido en `reservar` y `cancelar`.
    **Propuesta:** un método o clase `Notificador.enviar(telefono, asunto, texto)`.

14. **Línea 79 · B904 · Gravedad: baja.**
    `raise HTTPException(...)` dentro de `except ValueError` sin `from`: se pierde la causa original.
    **Propuesta:** `raise ... from exc`.

15. **Líneas 68-78 · Validación a mano en vez de Pydantic · Gravedad: baja.**
    FastAPI ya usa Pydantic. La especialidad podría ser un `Literal["cardiologia", "dermatologia", "medicina_general"]` y el teléfono un campo con `pattern`.
    **Propuesta:** mover estas validaciones al modelo `SolicitudCita` de `main.py`.

16. **Líneas 127-129 y 168-170 · Concatenación de cadenas · Gravedad: baja.**
    Es difícil de leer.
    **Propuesta:** f-strings: `f"ReservaSalud: cita de {esp} el {inicio:%d/%m/%Y} a las {inicio:%H:%M} ..."`.

17. **Todo el archivo · Sin anotaciones de tipo · Gravedad: baja.**
    `reservar(self, datos)` recibe un `dict` sin tipo; las herramientas no pueden ayudar.
    **Propuesta:** anotar parámetros y retornos (`datos: dict[str, str] -> dict[str, object]`).

### Pruebas

18. **General · Sin pruebas · Gravedad: alta.**
    No hay pruebas del servicio, y la regla de las 24 horas no se puede probar sin controlar el reloj.
    **Propuesta:** primero pruebas de caracterización con la base de datos real; después, tras inyectar el reloj, pruebas unitarias con valores límite (23 h 59 min, 24 h, 24 h 1 min).

**Resumen:** lo más urgente es la inyección SQL (1) y el cálculo de disponibilidad (8). Para poder cambiar el resto con seguridad, primero hay que añadir pruebas (18) y después separar responsabilidades e inyectar dependencias (4, 5).
