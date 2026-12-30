"""Vuelve a renderizar escenas del libro en vertical (9:16) para el tráiler.
Uso: python vertical.py CARPETA_SALIDA [escena ...]"""
import os, sys
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(D, "..", "libro1"))
import bpy, render as r, sketch as sk

OUT = sys.argv[1]
os.makedirs(os.path.join(OUT, "raw"), exist_ok=True); os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
r.OUT = os.path.join(OUT, "raw")
_camara = r.camera
def camara(loc, target, lens=40, fstop=None):      # mismo encuadre a lo ancho, más aire arriba y abajo
    _camara(loc, target, lens*1.08, fstop); bpy.context.scene.camera.data.sensor_fit = "HORIZONTAL"
r.camera = camara
# dibujo a sangre (sin bordes de papel), igual que la portada
r.sketch = lambda src, dst: sk.sketch(src, os.path.join(os.path.dirname(dst), "portada_"+os.path.basename(dst)))
r.s_cubierta = r.s_portada
for n in sys.argv[2:]:
    r.render(n, 1080, 1920, 36); print("LISTO", n, flush=True)
