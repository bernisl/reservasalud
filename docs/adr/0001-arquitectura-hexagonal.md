# ADR-0001: Refactorizar citas-api a puertos y adaptadores (arquitectura hexagonal)

- **Estado:** aceptada
- **Fecha:** 2026-12-01
- **Decisores:** responsable de calidad de citas-api; Tech Lead (profesor)

## Contexto

citas-api v0.9 tiene toda la lógica en una sola clase, `ServicioCitas` (`src/citas_api/servicio_citas.py`),
que valida las solicitudes, guarda en PostgreSQL, decide qué profesional recibe la cita, envía el SMS
y devuelve errores HTTP. Los datos del diagnóstico (Parte C, evidencias E4 y E5):

- `reservar` tiene V(G) = 13 y complejidad cognitiva 18 (SonarQube S3776). `cancelar` tiene V(G) = 5.
- `servicio_citas.py` es el hotspot del repositorio: 10 cambios x V(G) 24 = 240, frente a 15 de `main.py`.
- Bus factor 1: una sola persona hizo 8 de sus 10 cambios, y se va de la empresa.
- 0 pruebas automáticas aparte de la de ejemplo.
- La clase crea sus propias dependencias (`create_engine`, `smtplib.SMTP` y `datetime.now()`): no se
  puede probar sin Docker, y la regla de las 24 horas no se puede probar de forma determinista.
- SonarQube da una A de mantenibilidad (ratio de deuda 0,5 %), pero esa cifra no ve ninguno de estos problemas.

## Opciones consideradas

1. **Puertos y adaptadores con inyección de dependencias.** El dominio (reglas puras) declara puertos
   (`RepositorioCitas`, `Notificador`, `Reloj`); los adaptadores (SQL, SMTP, reloj del sistema) los
   cumplen; una raíz de composición en la capa api elige las implementaciones.
2. **Capas clásicas sin inversión de dependencias** (controlador, servicio y repositorio, donde el
   servicio importa el repositorio concreto). Ordena el código, pero el servicio sigue dependiendo
   de SQLAlchemy y de smtplib, y probarlo sigue necesitando la base de datos o parches (`mock.patch`).
3. **No refactorizar y probar solo de extremo a extremo.** Se mantiene el archivo y se añaden pruebas
   contra la API con PostgreSQL y Mailpit. Es lo más barato hoy, pero las pruebas son lentas, la regla
   de las 24 horas sigue sin poderse probar y el hotspot sigue creciendo.
4. **Reescribir desde cero.** Riesgo alto de perder reglas que nadie ha documentado (por ejemplo, el
   orden de las validaciones o el reparto entre profesionales) justo cuando se va quien las conoce.

## Decisión

Elegimos la opción 1. Es la única que permite probar las reglas de negocio sin infraestructura y
controlar el reloj, que es justo lo que falta. Se hace en pasos pequeños (dominio, casos de uso,
adaptadores, raíz de composición y retirada del heredado), con las pruebas de caracterización de la
Parte E en verde después de cada paso, sin cambiar el comportamiento.

## Consecuencias

- **Positivas:** pruebas unitarias sin Docker y deterministas (reloj como puerto); cada pieza tiene un
  solo motivo para cambiar; la duración de las especialidades queda en un único sitio (`DURACIONES`);
  el dominio no conoce HTTP ni la base de datos, y eso se puede comprobar con import-linter (ADR-0002).
- **Negativas (lo que aceptamos pagar):** más archivos y más indirección (unas 4 carpetas y 9 módulos
  en lugar de 2); el equipo tiene que aprender el patrón; el tiempo de la refactorización (una sesión)
  no aporta funcionalidad nueva.
- **Cómo sabremos si nos equivocamos (indicador y umbral):**
  - si después de la refactorización alguna prueba de caracterización tiene que cambiarse para pasar,
    hemos cambiado comportamiento: la refactorización ha fallado;
  - si las pruebas unitarias no bajan de 5 ms por prueba de media o necesitan Docker (RC-3);
  - si en los Labs 3 a 5 añadir una regla o un adaptador obliga a tocar más de dos capas a la vez, o
    los contratos de import-linter necesitan excepciones (`ignore_imports`) para poder cumplirse.
