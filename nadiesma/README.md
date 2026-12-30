# Nadiesma, de Jess (Jesús Ríos Gómez)

Libro uno: **El tercer plato** → [`libro1/Nadiesma-Libro1.pdf`](libro1/Nadiesma-Libro1.pdf)

## Volver a generar el libro
- Texto: `libro1/cap*.md`
- PDF: `node libro1/build.js`
- Ilustraciones: `python libro1/render.py [escena]` (requiere `bpy` y `pillow`, y en `NADIESMA_MH`
  las carpetas `mpfb/` y `sys/` descritas en `libro1/humans.py`).
  Solo el acabado de dibujo: `python libro1/sketch.py`.
