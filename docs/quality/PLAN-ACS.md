# Plan de ACS · ReservaSalud · citas-api · v0.1

<!--
Estructura de las diapositivas 3.8.3 (contenido mínimo de cada sección) y 3.8.4
(extracto del plan v3.2 de ReservaSalud) del Tema 3.
Este documento explica el QUÉ y el PORQUÉ. El CÓMO ejecutable vive en el repositorio:
.github/workflows/, .pre-commit-config.yaml, pyproject.toml, sonar-project.properties...
Cada cambio de este plan se hace por Pull Request, como el código.
-->

| Versión | Fecha | Autor | Cambios |
|---|---|---|---|
| 0.0 | — | — | Plantilla vacía |
| 0.1 | 2026-12-01 | Responsable de calidad de citas-api (E046) | Primera versión: alcance con la línea base del Lab 2, requisitos RC-1 a RC-5, normativa, roles, DoD, inicio de la estrategia de pruebas, gates G0 a G6, seguridad, métricas, riesgos y revisión |
| 0.1 (cierre del Lab 2) | 2026-12-01 | Responsable de calidad de citas-api (E046) | G0 a G3 implantados con su evidencia; columna v1.0.0 de §12; break-glass aplicado (Issue #21) |

## 1. Propósito, alcance y contexto  ·  Lab 2

**Qué es.** `citas-api` es la API de citas de ReservaSalud, una plataforma SaaS de citas médicas para
clínicas privadas en España. Permite consultar especialidades, reservar y cancelar citas y ver el
historial de un paciente, y avisa al paciente por SMS (una pasarela convierte correos en SMS). Está
escrita en Python con FastAPI y guarda los datos en PostgreSQL.

**Quién la usa.** La web y la app de reservas de las clínicas (pacientes) y el personal de recepción.
Trata datos de salud (especialidad y fecha de la cita asociadas a un teléfono y un nombre).

**Alcance de este plan.** Solo el servicio `citas-api` de este repositorio. Las demás piezas de
ReservaSalud (portal web, pagos, asistente de IA) entran en los Labs 3 a 5.

**Línea base medida (Lab 2, Parte C, versión 0.9).** Evidencias E4 y E5 y la bitácora.

| Medida | Valor en v0.9 | Fuente |
|---|---|---|
| Líneas de código (SonarQube) | 622 | E4 |
| Mantenibilidad (SonarQube) | A, deuda 89 min, ratio 0,5 % | E4 |
| Seguridad (SonarQube) | E, 9 vulnerabilidades (2 blocker: inyección SQL y contraseña en el código) | E4 |
| Duplicación | 0,0 % | E4 |
| V(G) máxima (Ruff C901) | 13 (`ServicioCitas.reservar`) | E5 |
| Hotspot | `servicio_citas.py`: 10 cambios x V(G) 24 = 240, 16 veces más que `main.py` (15) | E5 |
| Bus factor de `servicio_citas.py` | 1 (una persona hizo el 80 % de los cambios) | E5 |
| Pruebas automáticas | 1 (la de ejemplo), cobertura sin medir | Repositorio |
| Commits con Conventional Commits | 4 de 15 | Bitácora |

**Características críticas (ISO/IEC 25010:2023).** Seguridad, fiabilidad e interacción, como dice el
plan de ReservaSalud, y además la mantenibilidad, porque el diagnóstico muestra que es lo que impide
cambiar el servicio sin miedo.

**Requisitos de calidad medibles (GQM).**

| ID | Característica · subcaracterística | Objetivo y pregunta (GQM) | Requisito medible | Cómo se mide (evidencia) |
|---|---|---|---|---|
| RC-1 | Seguridad · Confidencialidad | Que nadie lea datos de salud ajenos. ¿Hay vulnerabilidades graves abiertas? | 0 vulnerabilidades altas o críticas abiertas más allá del plazo de §8 | Semgrep y Trivy en G1, SonarQube Cloud en G2 |
| RC-2 | Mantenibilidad · Modularidad | Que el dominio no dependa de la tecnología. ¿Se rompe la arquitectura? | 0 contratos de arquitectura rotos en main | import-linter en G0 y G1 |
| RC-3 | Mantenibilidad · Capacidad para ser probado | Poder probar las reglas sin infraestructura. ¿Se prueban rápido y sin Docker? | Las pruebas unitarias se ejecutan sin Docker, son deterministas (5 ejecuciones seguidas con el mismo resultado) y tardan de media menos de 5 ms por prueba; cobertura del código nuevo de al menos el 80 % | `scripts/medir_suites.sh` (E10a y E10b) y la condición de cobertura de «Sonar way» en G2 |
| RC-4 | Mantenibilidad · Modificabilidad | Que el código nuevo no se complique. ¿Hay funciones demasiado complejas? | Ninguna función nueva con V(G) mayor que 10 y ratio de deuda del código nuevo de como mucho un 5 % (nota A) | Ruff C901 y SonarQube Cloud en G2 |
| RC-5 | Fiabilidad · Disponibilidad | Que reservar funcione cuando el paciente lo necesita. ¿Cuántas reservas fallan y cuánto tardan? | Borrador del SLO de «Reservar cita»: 99,5 % de reservas correctas en 30 días y p95 de latencia por debajo de 800 ms. **No medible todavía**: se mide en el Lab 5 con observabilidad | Panel de SLI (Lab 5) |

## 2. Marco normativo  ·  Lab 2

- **RGPD.** Las citas médicas son datos de salud, una categoría especial (art. 9). Consecuencias para
  este servicio:
  - las pruebas, las evidencias y las capturas usan solo datos ficticios (nombres como «Paciente
    Prueba Uno» y teléfonos inventados);
  - los registros (logs) no deben guardar nombres ni teléfonos completos;
  - nunca se pegan datos reales en un asistente de IA externo; solo código y datos inventados;
  - una brecha como la inyección SQL del historial obliga a valorar la notificación a la AEPD en 72 horas.
- **CRA (Reglamento de Ciberresiliencia).** Como en la Práctica 2, ReservaSalud se trata como
  producto con elementos digitales: gestión de vulnerabilidades durante todo su ciclo de vida,
  actualizaciones de seguridad y lista de dependencias (SBOM). Este plan aplica esa idea con los
  plazos de §8, Dependabot y Trivy.
- **NIS2.** Un proveedor SaaS del sector sanitario puede entrar en su ámbito según el tamaño de la
  empresa. Se aplica ya lo que NIS2 pide en la cadena de suministro: dependencias controladas y
  gestión de incidentes (Lab 5).
- **AI Act.** La IA de sugerencia de huecos está clasificada en el plan de ReservaSalud como de
  riesgo mínimo. En el Lab 3 se comprobará si esa clasificación es correcta. Mientras tanto se
  aplica la transparencia del artículo 50: el paciente debe saber que una sugerencia la hace una IA.

## 3. Organización y roles  ·  Lab 2

| Actividad | Autor (responsable de calidad, E046) | Revisor asignado | Profesor (Tech Lead) |
|---|---|---|---|
| Escribir código, pruebas y documentos | R, A | C | I |
| Revisar y aprobar un PR (G3) | — (no puede aprobar el suyo) | R | A |
| Cambiar el plan de ACS o un gate | R | C | A |
| Aceptar un riesgo o una excepción (break-glass) | R | C | A |
| Corregir una vulnerabilidad en plazo (§8) | R, A | C | I |

R: lo hace. A: responde de ello. C: se le consulta. I: se le informa.

**Situación actual.** En este laboratorio no tengo revisor asignado. El propietario del código en
`.github/CODEOWNERS` es el autor. Por eso G3 se demuestra bloqueando una fusión sin aprobación
(E14), y las fusiones que no se pueden aprobar se hacen con el procedimiento de excepción de §7,
que queda registrado.

## 4. Objetivos de calidad (SLI, SLO y presupuesto de error)  ·  Lab 5
<!-- Se completa en el Lab 5. -->

## 5. Estándares y Definition of Done  ·  Lab 2

Un PR está terminado cuando:

1. Su título y sus commits siguen Conventional Commits (`feat`, `fix`, `refactor`, `test`, `docs`, `ci`, `build`, `chore`).
2. Enlaza un Issue (`Closes #N` o `Refs #N`), o explica por qué no lo tiene.
3. La plantilla del PR está rellena, incluida la tabla de hallazgos si corrige alguno.
4. G0 (pre-commit), G1 (pipeline) y G2 (SonarQube) están en verde, y G3 (aprobación de un code owner) se cumple.
5. Las pruebas de caracterización siguen en verde, o el cambio de comportamiento es intencionado y está explicado.
6. Un PR, un motivo: se refactoriza o se corrige, nunca las dos cosas a la vez.
7. Si se ha usado IA, está declarada en `docs/lab2-ia.md`, el autor entiende cada línea y no se han pegado datos reales.
8. Las decisiones de arquitectura llevan su ADR en `docs/adr/`.

Estilo: Ruff con la configuración de `pyproject.toml` (longitud de línea 100) y `ruff format`.

## 6. Estrategia de pruebas  ·  Lab 2 (inicio) y Lab 3

- **Forma: pirámide.** Muchas pruebas unitarias rápidas de dominio y casos de uso con dobles (fake,
  spy y stub), unas pocas de integración que usan PostgreSQL y Mailpit de verdad (las de
  caracterización) y casi ninguna de extremo a extremo. Objetivo orientativo: al menos el 80 % de
  las pruebas, unitarias.
- **Caracterización primero.** Antes de refactorizar el código heredado se fija su comportamiento
  actual con pruebas de caracterización (Lab 2, Parte E), usando partición de equivalencia y valores límite.
- **Reloj controlado.** Ninguna prueba unitaria depende de la hora real: el reloj es un puerto.
- **Cobertura.** Se mide con pytest-cov y la evalúa G2 en el código nuevo (al menos el 80 %).
- Se completa en el Lab 3 (caja blanca, propiedades, extremo a extremo, mutación y evaluación de la IA).

## 7. Quality Gates  ·  Lab 2 (G0–G3), Lab 3 (G5), Lab 4 (G4), Lab 5 (G6)

| Gate | Criterio | Umbral | Acción | Responsable | Evidencia | Estado |
|---|---|---|---|---|---|---|
| G0 · pre-commit | Estilo, secretos y arquitectura antes de cada commit | 0 errores de Ruff, 0 secretos de Gitleaks, 0 contratos de import-linter rotos | Hard: el commit no se crea | Autor del cambio | `.pre-commit-config.yaml`; E12a (Gitleaks) y E12b (import-linter) | **Implantado** (Lab 2) |
| G1 · pipeline del PR | Build, estilo, arquitectura, pruebas, SAST y SCA | Todas las pruebas en verde; 0 hallazgos de Semgrep (p/python y reglas propias); 0 CVE altas o críticas con corrección (Trivy) | Hard: check obligatorio en el ruleset | Autor; el pipeline | `.github/workflows/calidad.yml`; checks «G1 · Build, estilo, arquitectura y pruebas», «G1 · SAST (Semgrep)» y «G1 · SCA (Trivy)»; E13a, E13b y E14a | **Implantado** (Lab 2) |
| G2 · SonarQube Cloud | Calidad del código nuevo («Clean as You Code») | «Sonar way»: 0 issues nuevos, hotspots nuevos revisados, cobertura nueva de al menos el 80 %, duplicación nueva de como mucho el 3 % | Hard: check obligatorio en el ruleset | Autor; responsable de calidad | `sonar-project.properties`; check «G2 · SonarQube Cloud (Sonar way)»; E13b | **Implantado** (Lab 2) |
| G3 · revisión | Aprobación de un propietario del código | 1 aprobación de un code owner distinto del autor, conversaciones resueltas | Hard: el ruleset bloquea la fusión | Revisor asignado (code owner) | `.github/CODEOWNERS` y ruleset «main protegida» (1 aprobación de code owner, aprobaciones antiguas descartadas, último push aprobado, conversaciones resueltas y los cuatro checks con la rama al día); E2, E14b y E14c | **Implantado** (Lab 2), con break-glass activo (Issue #21) |
| G4 · imagen y despliegue | Imagen firmada, SBOM y escaneo de la imagen | Firma válida y 0 CVE críticas en la imagen | Hard | Responsable de plataforma | — | Planificado (Lab 4) |
| G5 · pruebas avanzadas | Mutación, extremo a extremo y evaluación de la IA | Puntuación de mutación por definir en el Lab 3 | Soft al principio, después hard | Responsable de calidad | — | Planificado (Lab 3) |
| G6 · producción | SLO y canary | Presupuesto de error disponible y canary sano | Hard: se detiene el despliegue | Responsable de operaciones | — | Planificado (Lab 5) |

**Excepción (break-glass).** Un gate solo se salta en una emergencia o cuando no hay revisor
disponible. Se abre un Issue que explica el motivo, el administrador fusiona usando el bypass del
ruleset (queda registrado en GitHub) y se anota en la bitácora. Nunca se usa `git commit --no-verify`.

Aplicado en el Lab 2 (Issue #21): al no haber revisor asignado, el rol Repository admin está en la
bypass list del ruleset en modo «pull request». Solo se fusiona con `--admin` cuando los cuatro checks
de G1 y G2 están en verde, y cada PR enlaza el Issue. Se retirará en cuanto haya un revisor.

## 8. Seguridad y cadena de suministro  ·  Lab 2 y Lab 4

**Plazos de corrección por severidad** (plan de ReservaSalud, Tema 3):

| Severidad | Plazo |
|---|---|
| Crítica | 48 horas |
| Alta | 7 días |
| Media | 30 días |
| Baja | Siguiente versión planificada |

**Controles al terminar el Lab 2:**

- Secretos: Gitleaks en G0.
- SAST: Semgrep (p/python y la regla propia `sql-construida-con-cadenas`, CWE-89) en G1, y SonarQube Cloud en G2.
- SCA: Trivy en G1 (bloquea CVE altas y críticas con corrección) y Dependabot (alertas y PR de seguridad agrupados).
- Acciones de GitHub y hooks de pre-commit fijados por SHA.
- Dependencias fijadas en `requirements.txt` y `requirements-dev.txt`.
- Vulnerabilidades en un aviso de seguridad privado de GitHub antes de corregirlas (GHSA-vxxg-9jq9-4938,
  inyección SQL en el historial, alta).

## 9. Despliegue y gestión de cambios  ·  Lab 4

## 10. Observabilidad e incidentes  ·  Lab 5

## 11. Fiabilidad y resiliencia  ·  Lab 5

## 12. Métricas e informes  ·  Lab 2 (línea base) y Lab 5

| Métrica | Herramienta | Línea base v0.9 (Parte C) | v1.0.0 (Parte J) |
|---|---|---|---|
| V(G) máxima | Ruff C901 | 13 | 8 (`validar_solicitud`, función pura del dominio) |
| Número de pruebas automáticas | pytest | 1 | 67 (33 de caracterización y 34 unitarias) |
| Cobertura | pytest-cov y SonarQube | Sin medir | 99,7 % (SonarQube, main) |
| Vulnerabilidades (SonarQube) | SonarQube Cloud | 9 (nota E) | 0 (nota A) |
| CVE altas en dependencias | Trivy | 4 en python-multipart (E13a) | 0 (E13b; dependencia eliminada, ADR-0003) |
| Ratio de deuda técnica | SonarQube Cloud | 0,5 % (A) | 0,0 % (A), 5 min de deuda |
| Contratos de arquitectura cumplidos | import-linter | No hay contratos | 3 de 3 (E11b) |
| Hotspot (cambios x V(G)) | Git y Ruff | 240 (`servicio_citas.py`) | `servicio_citas.py` eliminado; la lógica está repartida en módulos con V(G) de 8 como máximo |

## 13. Riesgos  ·  Lab 2

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| R1. Bus factor 1: la única persona que conoce `servicio_citas.py` (80 % de sus cambios) se va | Alta (ya está anunciado) | Alto: nadie podría cambiar el servicio con seguridad | Pruebas de caracterización que documentan el comportamiento, refactorización a puertos y adaptadores, ADR y CODEOWNERS con más de una persona cuando haya revisor |
| R2. Fuga de datos de salud por la inyección SQL del historial | Alta (se reproduce con una sola petición) | Muy alto: brecha del RGPD | Aviso de seguridad privado, corrección con prueba en rojo y en verde en 7 días y regla propia de Semgrep en G1 |
| R3. Romper el comportamiento al refactorizar código sin pruebas | Media | Alto: citas mal asignadas o SMS incorrectos | Suite de caracterización antes de tocar nada, pasos pequeños con un commit por paso |
| R4. Dependencias con CVE conocidas | Media | Alto | Trivy en G1 y Dependabot; eliminar dependencias sin uso |
| R5. Sin revisor asignado, G3 no se puede cumplir con normalidad | Se ha materializado | Medio: los cambios entran sin una segunda mirada | Break-glass documentado (§7, Issue #21): solo con los cuatro checks en verde; revisión propia con la plantilla del PR |

## 14. Mejora continua y revisión  ·  Lab 2

- **Cuándo se revisa:** al final de cada laboratorio (cada versión: v0.1 en el Lab 2, hasta v1.0 en
  el Lab 5) y siempre que cambie un gate, un umbral o aparezca una vulnerabilidad alta o crítica.
- **Quién lo aprueba:** el profesor como Tech Lead, a propuesta del responsable de calidad, en un PR
  con la aprobación de un code owner.
- **Dónde queda el historial:** en la tabla de versiones de este archivo y en el historial de Git y
  de los PR de `docs/quality/PLAN-ACS.md`. Las decisiones de arquitectura, en `docs/adr/`.
