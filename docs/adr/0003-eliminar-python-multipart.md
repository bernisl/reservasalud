# ADR-0003: Eliminar python-multipart, sin uso y con 4 CVE altas

- **Estado:** aceptada
- **Fecha:** 2026-12-01
- **Decisores:** responsable de calidad de citas-api; Tech Lead (profesor)

## Contexto

En el primer PR con el pipeline (PR #17), el job «G1 · SCA (Trivy)» falló (evidencia E13a). Trivy
encontró 4 vulnerabilidades altas con corrección disponible en `python-multipart==0.0.17`:
CVE-2024-53981 (corregida en 0.0.18), CVE-2026-24486 (0.0.22), CVE-2026-42561 (0.0.27) y
CVE-2026-53539 (0.0.30). Es la primera vez que G1 bloquea un cambio.

Antes de decidir comprobé si el código la usa:

- `grep -rn "multipart\|Form(\|UploadFile" src/` no encuentra nada: ninguna ruta recibe formularios ni archivos.
- `git log -- requirements.in` muestra que entró en el commit «wip justificantes», para subir
  justificantes médicos, una funcionalidad que se aplazó y nunca se escribió (el comentario de
  `requirements.in` lo decía).
- `pip show python-multipart` no muestra ningún paquete que dependa de ella (`Required-by:` vacío).
  FastAPI solo la necesita si se usan `Form` o `UploadFile`.

## Opciones consideradas

1. **Actualizarla** a 0.0.30 o posterior. Corrige las CVE, pero mantiene una dependencia que no se
   usa y que seguirá recibiendo CVE en el futuro.
2. **Eliminarla** de `requirements.in` y regenerar el lockfile con `pip-compile`.
3. **Aceptar el riesgo** y documentarlo (VEX con «not affected» porque el código no la usa), con una
   excepción en Trivy. Es cierto que hoy no es explotable, pero el paquete seguiría instalado en la
   imagen y la excepción habría que revisarla cada vez que aparezca una CVE nueva.

## Decisión

Elegimos la opción 2. Una dependencia que no se usa solo aporta superficie de ataque y trabajo de
mantenimiento. Se borraron sus dos líneas de `requirements.in` y se regeneró `requirements.txt` con
`pip-compile --strip-extras` (el diff solo quita `python-multipart==0.0.17`). Las 66 pruebas siguen
pasando sin ella.

El PR que propone Dependabot (subirla a una versión corregida) se cierra sin fusionar, enlazando esta
ADR: la herramienta propone y el ingeniero decide.

## Consecuencias

- **Positivas:** las 4 CVE desaparecen y G1 vuelve a verde; una dependencia menos en el lockfile y en
  la imagen; las alertas de Dependabot se cierran solas al no estar ya en el lockfile.
- **Negativas (lo que aceptamos pagar):** cuando se retome la subida de justificantes habrá que
  volver a añadirla, en una versión sin vulnerabilidades y en su propio PR justificado.
- **Cómo sabremos si nos equivocamos (indicador y umbral):** si alguna prueba o ruta falla por
  faltar el paquete (por ejemplo, FastAPI avisando de que falta python-multipart al arrancar), o si
  hay que volver a añadirla antes del Lab 3 sin que exista la funcionalidad de justificantes.
