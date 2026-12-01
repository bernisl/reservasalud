# ADR-0002: Convertir la arquitectura en una prueba con import-linter

- **Estado:** aceptada
- **Fecha:** 2026-12-01
- **Decisores:** responsable de calidad de citas-api; Tech Lead (profesor)

## Contexto

La ADR-0001 decidió una arquitectura de puertos y adaptadores con cuatro capas (api, adaptadores,
aplicacion y dominio) en la que las dependencias apuntan hacia el dominio. Esa regla solo vale si se
cumple siempre. Hoy nada impide que alguien añada `from sqlalchemy import text` en
`dominio/modelos.py`: Ruff no lo marca, las pruebas siguen pasando y el revisor tendría que darse
cuenta leyendo el diff. Además, la regla se puede romper de forma indirecta: si el dominio importa
algo prohibido, los casos de uso que importan el dominio también dependen de ello.

No tengo revisor asignado (plan, §3), así que la revisión humana no es una garantía. Y el requisito
RC-2 del plan exige 0 contratos de arquitectura rotos en main.

## Opciones consideradas

1. **import-linter con contratos declarativos en `pyproject.toml`**: un contrato `layers` (orden de
   las capas) y dos `forbidden` (el dominio y los casos de uso no pueden importar frameworks ni
   infraestructura, ni directa ni indirectamente). Se ejecuta en G0 (pre-commit) y en G1 (pipeline).
2. **Revisión manual en cada PR** con una lista de comprobación. No cuesta nada configurarla, pero
   depende de que alguien se fije y no ve las dependencias transitivas.
3. **Una prueba propia con el módulo `ast`** que recorra los archivos y busque imports. Es posible,
   pero hay que programar y mantener el grafo de dependencias, las cadenas indirectas y los mensajes
   de error, que es justo lo que import-linter ya hace.
4. **No hacer nada** y confiar en la estructura de carpetas.

## Decisión

Elegimos la opción 1. Es declarativa (tres contratos en unas 25 líneas), detecta también las
dependencias transitivas y muestra la cadena completa de imports que rompe el contrato, tarda menos
de un segundo y se integra en G0 y G1. Lo hemos visto fallar a propósito: con dos imports prohibidos
en `dominio/modelos.py` se rompen dos contratos (evidencia E11a), y sin ellos se cumplen los tres (E11b).

## Consecuencias

- **Positivas:** la arquitectura deja de depender de la memoria del equipo; un error se detecta en
  segundos y en la máquina del autor; el contrato documenta la arquitectura en el propio repositorio.
- **Negativas (lo que aceptamos pagar):** una dependencia más de desarrollo (import-linter 2.17); hay
  que mantener la lista de módulos prohibidos cuando entre una tecnología nueva (por ejemplo, un
  cliente HTTP para pagos en el Lab 3); el contrato `layers` impide atajos que a veces serían cómodos.
- **Riesgo aceptado:** que alguien añada excepciones con `ignore_imports` o quite un módulo de la
  lista para que el contrato pase, sin justificarlo. Mitigación: `pyproject.toml` tiene propietario en
  CODEOWNERS, y cualquier excepción necesita su propia ADR.
- **Cómo sabremos si nos equivocamos (indicador y umbral):** si aparece cualquier `ignore_imports`
  sin ADR, o si en los Labs 3 a 5 un cambio legítimo obliga a romper un contrato más de una vez, hay
  que revisar las capas en lugar de añadir excepciones.
