# Revisión estructural de servicio_citas.py · Lab 2 · Parte F

Archivo revisado: `src/citas_api/servicio_citas.py` (versión 0.9 heredada, etiqueta `lab2-inicio`; las
líneas se refieren a esa versión). Referencias: Tema 2, §2.5 (code smells y SOLID) y §2.2
(Conventional Comments).

## 1. Mi revisión (SOLID y code smells)

| Smell o principio | Dónde (línea) | Severidad | Comentario con Conventional Comments |
|---|---|---|---|
| SRP | `ServicioCitas` (29-201) | Alta | **issue (blocking):** la clase crea tablas, valida, decide la asignación, persiste, envía SMS y devuelve errores HTTP. Seis motivos para cambiar en una sola clase. Propongo separar dominio, casos de uso y adaptadores (ADR-0001). |
| DIP | `__init__` (35), `reservar` (80, 131), `cancelar` (153, 155, 172) | Alta | **issue (blocking):** el servicio crea él mismo el motor de SQLAlchemy, el cliente SMTP y lee `datetime.now()`. Por eso no se puede probar sin Docker y la regla de las 24 horas no se puede probar de forma determinista. Propongo puertos `RepositorioCitas`, `Notificador` y `Reloj` inyectados por el constructor. |
| OCP y dos fuentes de verdad | 88-91 frente a 15 | Media | **issue (non-blocking):** la duración se decide con `if esp == "cardiologia"` aunque existe `DURACIONES`. Si mañana se añade una especialidad de 60 minutos, hay que tocar dos sitios y `/especialidades` podría decir 60 mientras la cita dura 30. Propongo usar solo `DURACIONES[esp]`. |
| DRY (código duplicado) | 121-133 y 163-174 | Media | **suggestion (non-blocking):** el bloque que monta el `EmailMessage` y abre `smtplib.SMTP` está copiado en `reservar` y `cancelar`. Propongo un único `Notificador.enviar(telefono, asunto, texto)`, que además cierre la conexión con `with`. |
| Capa que conoce HTTP (acoplamiento) | 70, 72, 75, 79, 81-86, 111, 150-157 | Media | **issue (non-blocking):** la lógica de negocio lanza `HTTPException` con códigos 404, 409 y 422. El dominio no debería saber que vive detrás de HTTP. Propongo errores de dominio propios y un único traductor a HTTP en la capa api. |
| Función larga / complejidad | `reservar` (67-141), V(G) 13, complejidad cognitiva 18 | Media | **suggestion (non-blocking):** 75 líneas con ocho validaciones, la búsqueda de profesional, el INSERT y el SMS. Propongo `validar_solicitud()` como función pura en el dominio y que el caso de uso solo orqueste. |
| Defecto de lógica | 100-106 | Alta | **thought:** la disponibilidad solo compara la hora de inicio exacta, así que dos citas de cardiología a las 10:00 y a las 10:15 van a la misma profesional. Está fijado por una prueba de caracterización y abierto en el Issue #10; no lo corrijo mientras refactorizo. |

## 2. Auditoría de la revisión de la IA

La revisión completa, tal cual la dio la herramienta, está en
`docs/evidencias/lab2/E8_revision-ia.md` (Claude, en un chat, el 2026-12-01). Clasifico sus 18
comentarios; cada clasificación lleva su prueba.

| Comentario de la IA (resumido) | Clasificación | Prueba que lo demuestra |
|---|---|---|
| 1. Inyección SQL por el f-string de `historial` (179-183), alta | Correcto | La reproduje en C.5 con `curl ".../pacientes/x'%20OR%20'1'='1/citas"` y en la prueba `test_historial_no_es_vulnerable_a_inyeccion_sql`, que falló antes de corregir (E7a). SonarQube la marca como blocker (S3649, E4). |
| 2. Credenciales en la URL por defecto (33), media | Correcto | Línea 33 de `lab2-inicio`: `postgresql+psycopg://reservasalud:reservasalud@...`. SonarQube la marca como blocker (secrets:S6698). La gravedad media es razonable porque son las del entorno de desarrollo, no las de producción. |
| 3. SMTP sin STARTTLS (131, 172), media | Discutible | Es cierto que no hay `starttls()` (SonarQube S5332 la marca como menor). Pero el servidor es la pasarela interna de SMS (Mailpit en desarrollo, que no ofrece TLS por defecto) y el plan no define todavía la red de producción. Activarlo ahora rompería el envío local: las pruebas de SMS de la caracterización fallarían. Depende de la infraestructura. |
| 4. SRP: la clase hace de todo, alta | Correcto | Coincide con mi revisión: en el código se ven `crear_tablas`, validaciones, SQL, `smtplib` y `HTTPException` en la misma clase. |
| 5. DIP: crea `create_engine`, `smtplib.SMTP` y `datetime.now()`, alta | Correcto | Líneas 35, 131, 172, 80, 153 y 155. Demostrado en E.4: no pude escribir una prueba determinista de la regla de 24 horas. |
| 6. La lógica de negocio lanza `HTTPException`, media | Correcto | Líneas 70 a 157: todas las reglas lanzan `HTTPException`; `from fastapi import HTTPException` en la línea 12. |
| 7. Duración calculada con if aunque existe `DURACIONES` (88-91), media | Correcto | Líneas 88-91 frente a la 15. La prueba `test_especialidades_con_su_duracion` lee `DURACIONES` y `test_cardiologia_dura_45_minutos` sale del if: son dos fuentes distintas. |
| 8. Disponibilidad solo por hora exacta (100-106), alta | Correcto | Prueba `test_cardiologia_10_00_y_10_15_van_a_la_misma_profesional`: las dos citas se asignan a la Dra. Ferrer. Issue #10. |
| 9. Condición de carrera entre comprobar y reservar (99-119), media | Discutible | Es posible en teoría: la comprobación y el INSERT van en la misma transacción, pero con el aislamiento por defecto de PostgreSQL (READ COMMITTED) otra transacción no ve la fila nueva hasta el commit. No lo he podido reproducir con mis pruebas, que son secuenciales. La solución que propone (EXCLUDE USING gist) cambia el esquema y es una decisión para más adelante, con datos de concurrencia del Lab 5. |
| 10. El SMS va después del commit y `s.quit()` no se ejecuta si falla el envío, media | Correcto | Líneas 112-119 (commit al salir del `with`) y 131-133 (`quit()` sin `try` ni `with`). Si el SMS falla, la cita queda en la base de datos. La guía pide usar `with smtplib.SMTP(...)` en el adaptador (paso G.4). |
| 11. `datetime.now()` sin zona horaria y llamado dos veces en `cancelar`, media | Correcto | Líneas 153 y 155: dos llamadas distintas a `datetime.now()`. Las columnas son `TIMESTAMP` sin zona (línea 55). |
| 12. N+1 consultas en `historial` (186-191), baja | Correcto | Líneas 187-191: una consulta por cita. Pero no lo cambio ahora: la guía (paso G.4) lo mantiene porque estamos refactorizando, no optimizando, y aún no hay datos de que sea un problema. |
| 13. DRY: envío del SMS repetido (121-133 y 163-174), media | Correcto | Los dos bloques son iguales salvo el asunto y el texto. Coincide con mi revisión. |
| 14. B904: `raise` sin `from` en la línea 79, baja | Correcto | `ruff check src` da exactamente ese error (B904 en `servicio_citas.py:79:13`, sesión 1). |
| 15. Mover la validación a Pydantic (`Literal` y `pattern`), baja | Discutible | Funcionaría, pero cambiaría el comportamiento: FastAPI respondería 422 con un `detail` en forma de lista de errores en lugar de `{"detail": "Especialidad desconocida"}`. La prueba parametrizada `test_datos_no_validos_devuelven_422_sin_sms` se pondría en rojo, y además las reglas de negocio quedarían atadas al framework. |
| 16. Usar f-strings en lugar de concatenar, baja | Discutible | Es una preferencia de estilo; el resultado es el mismo. Ruff con las reglas del proyecto no lo marca. Lo aplico al escribir el caso de uso nuevo, pero no es un error. |
| 17. Añadir anotaciones de tipo, baja | Discutible | Mejora la ayuda del editor, pero el proyecto no tiene comprobación de tipos (no hay mypy en el pipeline), así que hoy no se verifica nada. Es una mejora, no un defecto. |
| 18. No hay pruebas; primero caracterización y después unitarias con reloj, alta | Correcto | Al empezar había una sola prueba de ejemplo. Es justo el orden que sigue la guía (Partes E y G). |

Resultado: 12 correctos, 6 discutibles y 0 alucinaciones. No encontré ninguna línea ni API inventada:
comprobé cada número de línea contra `git show lab2-inicio:src/citas_api/servicio_citas.py`.

## 3. Comparación de las dos revisiones

¿Qué encontré yo que la IA no vio?

La IA vio casi todo lo que vi yo. Lo único que destaqué y ella no trató aparte fue la complejidad de
reservar (V(G) 13), que yo tenía medida con Ruff. También relacioné cada problema con lo que significa
para este proyecto: por ejemplo, que el DIP es justo lo que me impidió probar la regla de las 24 horas.

¿Qué vio la IA que yo no?

La condición de carrera al reservar dos citas a la vez, la conexión SMTP sin cifrar, que el SMS se
envía después de guardar la cita (si falla, la cita queda creada) y que datetime.now() se llama dos
veces en cancelar.

¿Detectó la inyección SQL?

Sí, fue su primer comentario y con la gravedad correcta. Le pasé la versión original de la etiqueta
lab2-inicio, la que todavía tenía el fallo.

¿Cuánto tiempo me habría costado comprobar todas sus afirmaciones sin las pruebas de caracterización?

Mucho más. Con las pruebas, para ver si una propuesta rompe algo basta con ejecutar la suite (unos 4
segundos). Por ejemplo, el cambio a Pydantic parecía buena idea, y las pruebas me dicen enseguida
que cambia los mensajes de error. Sin ellas tendría que probar a mano cada caso en /docs y en Mailpit,
y seguramente se me escaparía alguno. Calculo que horas en lugar de minutos.
