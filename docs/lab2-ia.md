He leído la política de uso de IA de la asignatura.

# Declaración de uso de IA · Lab 2 · E046

## Entrada 1

- **Herramienta:** Claude
- **Prompt (literal, copiado tal cual):** "Porqué me da error en este comando.... corrígemelo (asi con muchos comandos)"
- **Código recibido (el fragmento, o la ruta del archivo donde está):** comandos corregidos para que funcionen
- **Dónde lo usé (parte, archivo o pregunta):** Partes A a J.
- **Propósito (para qué lo necesitaba):** ayudar cuando me atasco.
- **Qué hace (con mis palabras; línea a línea si es corto):**
- **Evidencia de ejecución:** docs/evidencias/lab2/ (E1 a E15) y los checks de los PR #17 a #22.

## Entrada 2

- **Herramienta:** Claude
- **Prompt (literal, copiado tal cual):** "Actúa como revisor senior de código Python. Revisa este archivo como si fuera un Pull Request. Para cada problema indica: línea, principio o regla que incumple, gravedad (alta, media, baja) y una propuesta concreta de cambio. Incluye diseño (SOLID), seguridad, pruebas y estilo."
- **Código recibido (el fragmento, o la ruta del archivo donde está):** docs/evidencias/lab2/E8_revision-ia.md
- **Dónde lo usé (parte, archivo o pregunta):** Parte F, docs/revision-estructural.md.
- **Propósito (para qué lo necesitaba):** comparar una revisión hecha por IA con la revisión estructural y auditarla.
- **Qué hace (con mis palabras; línea a línea si es corto):** revisa servicio_citas.py (versión de lab2-inicio) y da 18 comentarios con su línea, su gravedad y una propuesta.
- **Evidencia de ejecución:** no aplica (es texto). La auditoría de sus 18 comentarios, con la prueba de cada uno, está en docs/revision-estructural.md
