# Nadiesma, de Jess (Jesus Rios Gomez)

Libro uno: **El tercer plato** → [`libro1/Nadiesma-Libro1.pdf`](libro1/Nadiesma-Libro1.pdf)

## Volver a generar el libro
- Texto: `libro1/cap*.md`
- PDF: `node libro1/build.js`
- Ilustraciones: `python libro1/render.py [escena]` (requiere `bpy` y `pillow`, y en `NADIESMA_MH`
  las carpetas `mpfb/` y `sys/` descritas en `libro1/humans.py`).
  Solo el acabado de dibujo: `python libro1/sketch.py`.

## Tráiler (9:16)
`trailer/Nadiesma-Trailer-9x16.mp4`. Para rehacerlo: `python trailer/vertical.py CARPETA platos fotos puerta ciudad barrendero biblioteca torre farolero cubierta`,
copiar a CARPETA las fuentes `almendra.ttf`, `almendra400.ttf` y `firma.ttf` (convertidas desde `libro1/fonts`) y correr `python trailer/montar.py CARPETA salida.mp4`.
