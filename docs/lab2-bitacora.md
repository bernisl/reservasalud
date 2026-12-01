# Bitácora del Lab 2 · ReservaSalud

Una entrada por sesión: qué hice, qué medí, qué me bloqueó y cómo lo resolví.
Las cifras que pide la guía se copian aquí; el anexo de evidencias las referencia.

## Sesión 1 (Partes 0 a C)

### Qué hice

- Comprobé el equipo, subí el repositorio a GitHub con su historial y la etiqueta lab2-inicio.
- Activé la plantilla de PR (PR #2), protegí main con el ruleset "main protegida" y activé Dependabot (PR #4).
- Preparé la declaración de IA y la carpeta de evidencias (PR #6, evidencias E1, E2 y E2b).
- Arranqué la aplicación, reservé una cita y vi el SMS en Mailpit (E3).
- Hice el diagnóstico: SonarQube Cloud (E4), complejidad con Ruff, hotspots y bus factor (E5) y la inyección SQL del historial.

### Qué me bloqueó y cómo lo resolví

- Docker no respondía en Ubuntu: Docker Desktop estaba cerrado. Lo abrí y ya funcionó.
- Ubuntu trae Python 3.14 y la guía pide 3.12. Instalé Python 3.12 aparte y creé el entorno .venv con esa versión, igual que en CI.
- Los puertos de este repositorio no son los de la guía: la API está en el 18000 y Mailpit en el 18025 (compose.yaml suma 10000 a cada puerto). Cambié las órdenes de la E3.
- No tengo compañero revisor asignado: hago el trabajo solo. No invité a nadie en el paso A.4. Lo tengo en cuenta en la Parte I (G3).

### Parte 0. Versiones del equipo

```
Python 3.12.16 (entorno .venv)
Docker version 29.8.0, build 88096ef
Docker Compose version v5.5.1
GNU Make 4.4.1
NAMES         STATUS
oralab-26ai   Exited (255)
```

¿Qué versión de Docker Compose tengo y por qué la guía pide la 2.x o posterior?

Tengo la 5.5.1. La guía pide la 2 o una posterior porque desde la 2 Compose va dentro de Docker como "docker compose" (con espacio) y entiende el formato actual de compose.yaml, por ejemplo el depends_on con la condición service_healthy y la opción --wait. Con la versión 1 antigua esas órdenes no funcionarían.

### Paso A.7. Política de uso de IA

¿Qué diferencia hay en la nota entre copiar una función de una IA y declararlo bien, y dejar que un agente haga mis commits?

Si copio algo de una IA y lo declaro bien en lab2-ia.md, con el prompt, lo que me dio y para qué lo usé, no pasa nada: es un uso permitido y solo tengo que poder explicarlo. En cambio, si dejo que un agente haga los commits, el historial dice que el trabajo lo ha hecho otro, y eso tiene descuento aunque lo declare.

¿Por qué creo que la política distingue así los dos casos?

Porque lo que importa es que se sepa quién ha hecho cada cosa y que yo entienda lo que entrego. Usar la IA como ayuda y decirlo es honesto. Que un agente firme los commits hace que el historial de Git, que es la prueba de quién trabajó, deje de ser fiable.

### Paso B.3. Reglas de negocio de reservar y cancelar

¿Qué reglas de negocio he encontrado en reservar y cancelar?

Reservar (POST /citas), en este orden:

1. La especialidad no existe: 422 "Especialidad desconocida".
2. Falta el paciente o el teléfono: 422 "Faltan datos del paciente".
3. El teléfono, quitando espacios y el +, no son solo números o tiene menos de 9 cifras: 422 "Teléfono no válido".
4. La fecha no se puede leer: 422 "Fecha no válida".
5. La fecha ya ha pasado: 422 "No se puede reservar en el pasado".
6. Es sábado o domingo: 422 "La consulta no abre en fin de semana".
7. Los minutos no son 00, 15, 30 o 45 (o hay segundos): 422 "Las citas empiezan cada 15 minutos".
8. Empieza antes de las 08:00 o después de las 19:30: 422 "Fuera del horario de consulta".
9. Cardiología dura 45 minutos y el resto 30.
10. Se da la cita al primer profesional de esa especialidad (por orden de id) que no tenga otra cita que empiece a la misma hora. Si no queda ninguno: 409 "No hay profesionales libres".
11. Si todo va bien: 201 con la cita, y se envía el SMS "Cita confirmada".

Cancelar (DELETE /citas/{id}), en este orden:

1. La cita no existe: 404 "La cita no existe".
2. Ya estaba cancelada: 409 "La cita ya estaba cancelada".
3. La cita ya ha pasado: 409 "La cita ya ha pasado".
4. Faltan menos de 24 horas: 409 "Solo se puede cancelar con 24 horas de antelación".
5. Si todo va bien: 204, la cita pasa a "cancelada" y se envía el SMS "Cita cancelada".

Probé en la API varias solicitudes rechazadas por motivos distintos: especialidad desconocida, teléfono con guiones, fecha en sábado, hora a las 20:00 (422 "Fuera del horario de consulta") y cancelar una cita que no existe (404 "La cita no existe").

### Paso B.4. Mapa de componentes

```
navegador o curl --HTTP--> main.py --> ServicioCitas
                                         |-- (rojo) --> PostgreSQL (create_engine)
                                         |-- (rojo) --> Mailpit, servidor SMTP (smtplib.SMTP)
                                         |-- (rojo) --> reloj del sistema (datetime.now)
```

¿Cuántas flechas rojas me han salido?

Tres: la base de datos, el servidor de correo (SMS) y el reloj del sistema.

¿Qué significa eso para probar reservar sin arrancar Docker?

Que no se puede. ServicioCitas crea él mismo la conexión a PostgreSQL y al correo, y mira la hora real, así que para probar reservar necesito la base de datos y Mailpit encendidos, y el resultado depende del día y la hora en que lo pruebe.

### Paso C.1. Línea base de SonarQube Cloud (rama main)

Proyecto bernisl_reservasalud, análisis automático, rama main (evidencia E4).

| Medida | Valor | Qué me dice |
|---|---|---|
| Lines of Code | 622 | Es un servicio pequeño. Incluye también scripts, YAML y el Dockerfile, no solo Python |
| Maintainability rating y número de issues | A, 37 issues (28 code smells y 9 vulnerabilidades) | La nota de mantenibilidad es la mejor posible, aunque nadie se atreve a tocar el código |
| Technical Debt | 89 min (1 h 29 min) | Arreglar todos los code smells costaría menos de dos horas |
| Technical Debt Ratio | 0,5 % | La deuda es muy poca comparada con lo que costaría escribir el código |
| Security issues y Security Hotspots | 9 vulnerabilidades (nota de seguridad E), 0 hotspots | La seguridad es lo peor: hay dos de nivel blocker, la inyección SQL y la contraseña de PostgreSQL escrita en el código |
| Duplications | 0,0 % | No hay código copiado y pegado |

### Paso C.2. Complejidad ciclomática

Resultado de Ruff con umbral 1: crear_tablas 3, reservar 13, cancelar 5, historial 2. Las funciones de main.py y el constructor no tienen decisiones (V(G) = 1). La primera orden de Ruff solo encuentra un problema (B904 en reservar, un raise dentro de un except sin "from").

¿Cuánto vale V(G) de cancelar, calculado a mano?

cancelar tiene 4 if (cita no existe, ya cancelada, ya pasada y menos de 24 horas) y ningún for, while ni except. V(G) = P + 1 = 4 + 1 = 5. Coincide con Ruff. Necesita al menos 5 pruebas. Sin controlar el reloj solo puedo escribir 3 de ellas de forma fiable (no existe, ya cancelada y cancelación correcta con mucha antelación). Las de "ya ha pasado" y "menos de 24 horas" dependen de datetime.now().

¿Qué valor da Ruff para reservar?

13.

¿Qué umbral de V(G) propongo para el código nuevo y por qué?

10, que es el valor por defecto de Ruff y el que se suele usar. Con 10 una función todavía se puede probar con un número razonable de casos. reservar, con 13, ya lo pasa, y es justo la función que más miedo da tocar.

### Paso C.3. Hotspots y bus factor

| Archivo | Cambios (commits) | Suma de V(G) de sus funciones | Cambios x V(G) |
|---|---|---|---|
| src/citas_api/servicio_citas.py | 10 | 1 + 3 + 13 + 5 + 2 = 24 | 240 |
| src/citas_api/main.py | 3 | 5 funciones de 1 = 5 | 15 |

¿Qué archivo es el hotspot y por cuánto?

servicio_citas.py, con 240 frente a 15 de main.py: 16 veces más. Cambia mucho y además es el más complejo.

¿Qué porcentaje de sus cambios hizo una sola persona y qué riesgo supone?

Marta Ruiz hizo 8 de los 10 cambios, el 80 %. El bus factor es 1: si Marta se va, que es justo lo que va a pasar, nadie más conoce bien ese archivo. Cualquier cambio sería a ciegas.

¿Cuántos de los 15 mensajes de commit siguen Conventional Commits?

4 de 15: "fix: cardiología dura 45 minutos", "docs: README", "feat(dominio): módulo agenda para la refactorización" y "chore: punto de partida del Lab 2". Los otros 11 son mensajes libres como "wip justificantes" o "hotfix horario hasta 19:30".

### Paso C.4. Ratio de deuda técnica

¿Qué parte del coste de escribir citas-api habría que invertir para quitar su deuda técnica, y qué nota le corresponde?

- Datos: L = 622 líneas, D = 89 minutos, c = 30 minutos por línea.
- Fórmula: Ratio = D / (c x L).
- Cálculo: Ratio = 89 min / (30 min/línea x 622 líneas) = 89 / 18 660 = 0,00477 = 0,48 %.
- Comprobación: SonarQube muestra 0,5 % y un coste de desarrollo de 18 660 minutos, así que coincide redondeado.
- Nota: está por debajo del 5 %, así que es una A.

¿Refleja la nota el miedo del equipo a tocar este código?

No. Sale una A, pero en C.2 y C.3 vi que reservar tiene complejidad 13, que el archivo es un hotspot 16 veces peor que main.py y que el 80 % de sus cambios los hizo una sola persona que se va. Además no tiene ni una prueba. El ratio solo cuenta code smells pequeños y no ve que una clase hable con la base de datos, el correo y el reloj a la vez. Por eso no hay que fiarse de una sola cifra.

### Paso C.5. Inyección SQL en el historial

La consulta del historial mete el teléfono dentro del texto SQL con un f-string. Con mi API local:

- `curl -s "localhost:18000/pacientes/600111333/citas"` devuelve `[]`.
- `curl -s "localhost:18000/pacientes/x'%20OR%20'1'='1/citas"` devuelve la cita de otro paciente (la de 600111444).

Abrí un borrador privado de aviso de seguridad en GitHub: GHSA-vxxg-9jq9-4938, "Inyección SQL en el historial de pacientes", paquete citas-api, versión afectada 0.9, severidad alta, CWE-89.

¿Qué severidad le he asignado y por qué?

Alta. Cualquiera puede leer sin contraseña las citas de todos los pacientes, que son datos de salud. No la puse crítica porque solo permite leer: el ataque no puede cambiar ni borrar datos ni tomar el control del servidor.

¿De cuánto tiempo dispongo para corregirla según el plan?

Al ser alta, 7 días (si fuera crítica serían 48 horas).

¿La detectó SonarQube en C.1 y cómo la clasificó?

Sí. La detectó como vulnerabilidad de nivel blocker, con la regla pythonsecurity:S3649 "SQL Injection via HTTP request in ServicioCitas.historial()", en la línea 179 de servicio_citas.py. Pero en la portada solo se ve como una más de las 9 vulnerabilidades. La nota de mantenibilidad sigue siendo A, así que si no se entra en la lista de issues no salta a la vista.

## Sesión 2 (Partes D a F)

### Qué hice

- Escribí el plan de ACS v0.1 y la ADR-0001 (PR #9, Issue #8). Sin revisor asignado, no hay comentarios de revisión con Conventional Comments en ese PR.
- Escribí la suite de caracterización: test_reservar.py, test_horario.py y test_cancelar_historial.py. Son 31 casos más el de ejemplo, 32 en total, todos en verde con la versión 0.9.
- Abrí el Issue #10 por las citas solapadas de cardiología.

### Paso E.2. La cita de las 10:15

¿Qué profesional recibe la cita de las 10:15 cuando la de las 10:00 de cardiología ya está reservada?

La misma, la Dra. Lucía Ferrer, aunque su cita de las 10:00 dura hasta las 10:45.

¿Es lo que esperaría en una clínica?

No. Tendría a dos pacientes a la vez. El sistema solo mira si otra cita empieza a la misma hora, no si se pisan. Lo dejé fijado en la prueba con un comentario y abrí el Issue #10. No lo arreglo ahora porque estoy refactorizando, no corrigiendo.

### Paso E.3. Partición de equivalencia y valores límite del horario

| Clase de equivalencia de la hora de inicio | ¿Válida o no válida? | Representante elegido |
|---|---|---|
| Antes de la apertura | No válida (422 "Fuera del horario de consulta") | 07:00 |
| Dentro del horario, en múltiplos de 15 minutos | Válida (201) | 10:00 |
| Después del último inicio permitido | No válida (422 "Fuera del horario de consulta") | 20:00 |
| Minuto que no es múltiplo de 15 | No válida (422 "Las citas empiezan cada 15 minutos") | 10:10 |
| Sábado o domingo | No válida (422 "La consulta no abre en fin de semana") | Sábado a las 10:00 |

| Límite | Valor justo debajo | Valor en el límite | Valor justo encima |
|---|---|---|---|
| Apertura (08:00), con paso de 15 min | 07:45 (no válida) | 08:00 (válida) | 08:15 (válida) |
| Último inicio (19:30), con paso de 15 min | 19:15 (válida) | 19:30 (válida) | 19:45 (no válida) |

La condición del código es "inicio < 08:00 o inicio > 19:30", así que los dos límites, 08:00 y 19:30, son válidos.

¿Una cita de cardiología a las 19:30 a qué hora termina? ¿La acepta la API?

Termina a las 20:15 y la API la acepta. El horario solo se comprueba con la hora de inicio, así que la cardióloga acaba después del cierre. Lo anoto en el Issue #10.

### Paso E.4. La regla de las 24 horas

¿Puedo escribir una prueba de la regla de las 24 horas?

No de forma fiable. Para que la cita esté a menos de 24 horas tiene que ser mañana, pero mañana puede ser sábado o pueden ser ya las 20:00, y entonces la reserva ni siquiera se crea. La prueba pasaría o fallaría según el día y la hora a la que la ejecute: no sería determinista. El servicio usa datetime.now() por dentro y no lo puedo cambiar desde la prueba. Lo resuelvo en la Parte G, convirtiendo el reloj en un puerto.

### Paso E.5. Corrección de la inyección SQL

- Escribí test_seguridad.py y la ejecuté antes de corregir: falló porque la API devolvía la cita de otro paciente (E7a, código de salida 1).
- Cambié la consulta de historial por un texto fijo con el parámetro :t, y el teléfono viaja aparte.
- La E7b y la E6 aparecen dos veces en el índice. La primera vez las lancé antes de que el cambio se hubiera guardado en el archivo, y salieron en rojo (E7b_20261201T154558Z y E6_20261201T154600Z). No las borré ni las retoqué: repetí las órdenes con la corrección ya guardada y salieron en verde (E7b_20261201T154616Z, 1 passed, y E6_20261201T154617Z, 33 passed). Las válidas son las segundas.
- Cerré el aviso de seguridad GHSA-vxxg-9jq9-4938 indicando la versión corregida, 1.0.0 (PR #12).

### Parte F. Revisión estructural y revisión con IA

- Mi revisión y la auditoría de la IA están en docs/revision-estructural.md. La revisión de la IA, tal cual, está en docs/evidencias/lab2/E8_revision-ia.md (E8).
- La IA hizo 18 comentarios: 12 correctos, 6 discutibles y ninguna alucinación. Comprobé cada número de línea con la versión de lab2-inicio.
- Paso F.4: no tengo compañero asignado, así que no he podido revisar los PR de otro repositorio.

## Sesión 3 (Partes G y H)

### Qué hice

- Refactoricé citas-api a puertos y adaptadores en cinco pasos, con un commit por paso y la caracterización en verde después de cada uno: dominio, casos de uso, adaptadores, raíz de composición y retirada de servicio_citas.py (E9: 33 pruebas en verde sin el heredado).
- Un detalle que tuve que cuidar: el historial heredado solo quita los espacios del teléfono, sin validarlo. Si en ConsultarHistorial hubiera usado normalizar_telefono, que sí valida, el ataque de inyección habría devuelto 422 en lugar de una lista vacía, y eso es un cambio de comportamiento. Lo dejé igual que el heredado.

### Paso G.2. Puertos

¿Qué tres flechas rojas de mi mapa de la Parte B se han convertido en puertos?

La de PostgreSQL es ahora el puerto RepositorioCitas, la del servidor de correo (SMS) es Notificador y la del reloj del sistema es Reloj.

¿Por qué el reloj es un puerto y no una simple llamada a datetime.now()?

Porque la hora también es algo de fuera que cambia sola. Si el código llama a datetime.now(), cada prueba da un resultado distinto según cuándo la ejecute, y la regla de las 24 horas no se puede probar. Con un puerto, en las pruebas le paso un reloj fijo que siempre dice la misma hora, y en producción el reloj real.

### Paso G.7. Pruebas unitarias con dobles

- tests/unit/dobles.py: RepositorioEnMemoria (fake), NotificadorEspia (spy) y RelojFijo (stub).
- test_casos_de_uso.py: primer profesional libre, siguiente profesional, sin disponibilidad sin SMS, solicitud no válida que no guarda ni avisa, cancelar inexistente, cancelar pasada, cancelar dos veces, hueco liberado, historial, y la regla de las 24 horas con valores límite.
- test_modelos.py: las reglas de validar_solicitud una a una.
- test_api.py: la aplicación montada con crear_app y los dobles, que traduce los errores a 404, 409 y 422.
- En total, 33 pruebas unitarias (contando cada caso parametrizado) y 33 de caracterización. Cobertura total del 99 %.

¿Con exactamente 24 horas de antelación se permite cancelar?

Sí. La regla rechaza cuando "inicio - ahora < 24 horas", con menor estricto. Por eso con 24 h y 1 min se permite, con 24 h justas también, y con 23 h y 59 min se rechaza. Ahora lo puedo probar porque fijo la hora con RelojFijo.

### Paso G.8. Tiempo y determinismo de las suites (E10a y E10b)

Valores medidos (cinco ejecuciones de cada suite, E10a):

- Caracterización: 33 pruebas, media 3,083 s, tc = 93,4 ms por prueba.
- Unitarias: 33 pruebas, media 0,155 s, tu = 4,7 ms por prueba.
- Las cinco ejecuciones de cada suite dieron el mismo resultado (33 passed).

Cuando citas-api tenga 400 pruebas, ¿cuánto tardará la suite si todas son como las de caracterización y cuánto si el 90 % son unitarias?

- Datos: N = 400, f = 0,9, tc = 93,4 ms, tu = 4,7 ms.
- Todas de caracterización: T = N x tc = 400 x 93,4 ms = 37 360 ms = 37,4 s.
- Pirámide: T = f x N x tu + (1 - f) x N x tc = 0,9 x 400 x 4,7 + 0,1 x 400 x 93,4 = 1 692 + 3 736 = 5 428 ms = 5,4 s.
- Cociente: 37,4 / 5,4 = 6,9 veces más rápida.
- Comprobación: el cociente está entre 1 y tc / tu = 93,4 / 4,7 = 19,9. Si f fuera 0 las dos fórmulas darían lo mismo, y si fuera 1 tardaría 400 x 4,7 ms = 1,9 s.

¿Cumple mi suite unitaria el requisito de capacidad para ser probado del plan (RC-3)?

Sí: se ejecuta sin Docker (en la E10b la lista de contenedores sale vacía y pasan las 33), da el mismo resultado en las cinco ejecuciones y tarda 4,7 ms por prueba, por debajo de los 5 ms del requisito. Va justo, porque las de test_api.py montan la aplicación entera, así que hay que vigilarlo cuando crezca.

¿Y la prueba de las 24 horas, es determinista ahora?

Sí. Antes dependía del día y de la hora a la que la ejecutara. Ahora el reloj es un RelojFijo con una fecha concreta (lunes 23/11/2026 a las 09:00), así que da siempre el mismo resultado, la ejecute cuando la ejecute.

### Parte H. La arquitectura como prueba

- Añadí a pyproject.toml tres contratos de import-linter. lint-imports da "Contracts: 3 kept, 0 broken" (E11b).
- Prueba de fuego: metí "import smtplib" y "from sqlalchemy import text" en dominio/modelos.py. Salieron dos contratos rotos, "1 kept, 2 broken", con código de salida 1 (E11a). Después lo deshice con git restore.
- Escribí la ADR-0002.

¿Por qué se rompe también el contrato de los casos de uso si no he tocado aplicacion/?

Porque aplicacion/citas.py importa dominio.modelos, y ahora dominio.modelos importa smtplib y sqlalchemy. Así que los casos de uso dependen de esas librerías de forma indirecta. import-linter enseña la cadena completa: "citas_api.aplicacion.citas -> citas_api.dominio.modelos (l.5)" y después "citas_api.dominio.modelos -> sqlalchemy (l.4)".

¿Qué me dice eso sobre las dependencias transitivas?

Que una dependencia se hereda: si A usa B y B usa C, A también depende de C aunque no lo importe. Por eso un import prohibido en el dominio contamina todas las capas que lo usan, y por eso no basta con mirar los imports de un archivo: hay que mirar el grafo entero, que es lo que hace import-linter.

## Sesión 4 (Partes I y J)

### Qué hice

- G0: activé pre-commit (Ruff, Gitleaks, import-linter y los hooks básicos). En la primera ejecución con --all-files todo dio Passed.
- G2: desactivé el análisis automático de SonarQube Cloud, creé el token reservasalud-ci y lo guardé como secreto SONAR_TOKEN. sonar-project.properties apunta a la organización bernisl y al proyecto bernisl_reservasalud.
- G1: añadí el workflow calidad.yml y la regla propia de Semgrep sql-construida-con-cadenas. La probé en local con el contenedor semgrep/semgrep:1.186.0: detecta el f-string del historial en la versión de lab2-inicio (1 hallazgo) y no encuentra nada en el código actual.
- En el PR #17, tres jobs salieron en verde y «G1 · SCA (Trivy)» en rojo, con 4 CVE altas en python-multipart 0.0.17 (E13a).
- Comprobé que nadie la usa (el grep no encuentra nada, entró con "wip justificantes" y no la necesita ningún paquete). La eliminé, regeneré el lockfile con pip-compile y escribí la ADR-0003.
- Dependabot había encontrado las mismas vulnerabilidades (8 alertas, incluidas algunas medias) y abrió el PR #5 para subirla a la 0.0.31. Lo cierro sin fusionar, enlazando la ADR-0003.

¿Qué ventaja tiene Trivy en el pipeline frente a Dependabot?

Trivy bloquea. Está en G1 y es un check obligatorio, así que un PR que mete una dependencia con una CVE alta no puede entrar en main. Además avisa en el momento del cambio, dentro del PR, antes de que el problema llegue a main.

¿Qué ventaja tiene Dependabot frente a Trivy?

Dependabot vigila aunque nadie toque el código. Si mañana se publica una CVE nueva de una dependencia que hoy está limpia, Trivy no lo verá hasta que alguien abra otro PR o haga push a main. Dependabot, en cambio, revisa la base de datos de vulnerabilidades, me avisa en la pestaña Security y hasta me propone el PR que lo arregla. Uno es una barrera en la puerta y el otro, una alarma que está siempre encendida. Por eso tiene sentido tener los dos.

### Paso I.5. G3, CODEOWNERS y la regla definitiva de main

- CODEOWNERS con @bernisl como único propietario, porque no tengo revisor asignado.
- Endurecí el ruleset «main protegida»: 1 aprobación, descartar aprobaciones antiguas, aprobación de code owner, aprobación del último push, conversaciones resueltas y los cuatro checks obligatorios con la rama al día.
- Fusioné el PR #17 con los cuatro checks en verde y cerré el PR #5 de Dependabot enlazando la ADR-0003. Después, las 8 alertas de Dependabot pasaron a "fixed" solas.

### Paso I.6. Pruebas de fuego de los gates

| Gate | Prueba | Resultado | Evidencia |
|---|---|---|---|
| G0 | Token falso ghp_ generado en el momento | Gitleaks: "leaks found: 1", commit no creado | E12a (código 1) |
| G0 | from sqlalchemy import text en dominio/modelos.py | import-linter: dos contratos rotos, commit no creado | E12b (código 1) |
| G1 | Consulta del historial con un f-string (PR #18) | «G1 · SAST (Semgrep)» falla con sql-construida-con-cadenas. También falla el job de pruebas, porque test_historial_no_es_vulnerable_a_inyeccion_sql lo detecta | E14a (código 1) |
| G3 | PR inocuo sin aprobación (PR #19) | "the base branch policy prohibits the merge"; reviewDecision REVIEW_REQUIRED | E14b (código 1) y E14c |

Los PR #18 y #19 se cerraron sin fusionar y se borraron sus ramas.

¿Y G2? ¿Qué condición de Sonar way falla si añado una función nueva sin ninguna prueba?

La de cobertura del código nuevo: Sonar way pide al menos un 80 % en lo que cambia el PR, y una función sin pruebas tiene un 0 %. No hizo falta forzarlo, porque G2 falló de verdad. Al fusionar el PR #17, el análisis de main dio "QUALITY GATE STATUS: FAILED" por la condición de seguridad del código nuevo (nota E): la URL por defecto de la base de datos en api/app.py llevaba la contraseña escrita (secrets:S6698, blocker). La había copiado tal cual del heredado. La corregí en el PR #20 (sin valor por defecto y con una prueba nueva que cubre el error) y main volvió a OK. Esto enseña lo que es "Clean as You Code": el código nuevo no puede arrastrar los problemas del viejo.

### Excepción (break-glass) por no tener revisor

Con G3 activo, ningún PR mío se puede fusionar, porque el único code owner soy yo y GitHub no deja que el autor se apruebe a sí mismo. Seguí el procedimiento de excepción del plan (§7): abrí el Issue #21, añadí el rol de administrador a la bypass list del ruleset solo para PR (queda auditado en GitHub), y fusiono con --admin únicamente cuando los cuatro checks están en verde, dejando un comentario que enlaza el Issue. Así lo usé en el PR #20 y lo usaré en el cierre del plan y en la evidencia E15.

### Parte J. Cierre

- Plan v0.1 cerrado: en §7, G0 a G3 están "Implantado" con su evidencia, y en §12 está rellena la columna v1.0.0.
- Cifras de la v1.0.0: V(G) máxima 8 (antes 13), 67 pruebas (antes 1), cobertura del 99,7 %, 0 vulnerabilidades en SonarQube (antes 9, nota E, ahora A), 0 CVE altas en Trivy, ratio de deuda del 0,0 % y 3 de 3 contratos de arquitectura.
- Versión de pyproject.toml: 1.0.0.
