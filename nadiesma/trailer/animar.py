"""Anima escenas del libro en 3D (cámara lenta): se mueven la cámara, los objetos y la luz.
Uso: python animar.py CARPETA escena [segundos] [fps_de_render] [ancho]"""
import os, sys, math, random, time, subprocess
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(D, "..", "libro1")); sys.path.insert(0, D)
import bpy, numpy as np
from mathutils import Vector
from PIL import Image
import render as r, sketch as sk
import luz as L

OUT, ESC = sys.argv[1], sys.argv[2]
SEG = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
FPS = int(sys.argv[4]) if len(sys.argv) > 4 else 12
ANCHO = int(sys.argv[5]) if len(sys.argv) > 5 else 540
DIR = os.path.join(OUT, "anim_"+ESC); os.makedirs(DIR, exist_ok=True)

_camara = r.camera; MIRA = {}
def camara(loc, target, lens=40, fstop=None):
    _camara(loc, target, lens*1.08, fstop); bpy.context.scene.camera.data.sensor_fit = "HORIZONTAL"
    MIRA.update(loc=Vector(loc), target=Vector(target))
r.camera = camara

# anotar qué objetos crea cada pieza, para poder moverla después
GRUPOS = {}
def anotar(nombre):
    f = getattr(r, nombre)
    def g(*a, **k):
        antes = set(bpy.data.objects); x = f(*a, **k)
        GRUPOS.setdefault(nombre, []).append([o for o in bpy.data.objects if o not in antes and o.parent is None])
        return x
    setattr(r, nombre, g)
for n in ("mateo", "lia", "jacinta", "lantern", "dust", "sweeper", "candle"): anotar(n)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes["Background"].inputs["Color"].default_value = (.02, .035, .085, 1)
r.R.seed(1); getattr(r, "s_"+ESC)()
r.light((-5, -6, 8), 650, (.72, .8, 1), 5, "AREA", (0, 5, 1))
sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = 14; c.volume_step_rate = 3.0
c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.use_denoising = True; c.max_bounces = 5
c.volume_bounces = 1; c.sample_clamp_indirect = 8
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = ANCHO, ANCHO*16//9
sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = .55; sc.view_settings.look = "AgX - Medium High Contrast"

def mover(objs, d):
    for o in objs:
        if "p0" not in o: o["p0"] = list(o.location)
        o.location = Vector(o["p0"]) + Vector(d)

luces = [(o, o.data.energy) for o in bpy.data.objects if o.type == "LIGHT" and o.data.color[2] < .6]
rnd = random.Random(5)

# hojas de los libros que vuelan: van por pares (dos tapas de .34 x .45)
tapas = [o for o in bpy.data.objects if o.type == "MESH" and abs(o.dimensions.y-.45) < .03 and o.dimensions.z < .12 and o.location.z > 1.4 and abs(o.location.x) < 2.6]
LIBROS = []
for i in range(0, len(tapas)-1, 2):
    a, b = tapas[i], tapas[i+1]
    LIBROS.append((a, b, (a.location+b.location)/2, a.rotation_euler.z, rnd.uniform(0, 6.3), rnd.uniform(.9, 1.6), rnd.uniform(-.3, .3)))

def animar(t, u):
    e = u*u*(3-2*u)
    cam = bpy.context.scene.camera
    cam.location = MIRA["loc"] + (MIRA["target"]-MIRA["loc"]).normalized()*(1.5*(.6*u+.4*e)) + Vector((.22*(e-.5), 0, .08*(e-.5)))
    for a, b, centro, rz, fase, vel, deriva in LIBROS:           # aletean como pájaros
        ala = .65*math.sin(2*math.pi*vel*t+fase)
        p = centro + Vector((deriva*t, -.28*t, .14*math.sin(2*math.pi*vel*t*.5+fase)))
        for o, d in ((a, -1), (b, 1)):
            o.location = p + Vector((d*.165*math.cos(rz)*math.cos(ala), d*.165*math.sin(rz)*math.cos(ala), .165*math.sin(ala)+.04))
            o.rotation_euler = (0, -d*ala, rz)
    paso = .16*t
    for n in ("mateo", "lantern"):                               # Mateo avanza con su farol
        for g in GRUPOS.get(n, []): mover(g, (0, paso, .012*abs(math.sin(t*4.2))))
    for g in GRUPOS.get("dust", []):
        for k, o in enumerate(g): mover([o], (.05*math.sin(t*1.3+k), -.03*t, .09*t+.04*math.sin(t+k*.7)))
    for k, (o, en) in enumerate(luces):                          # parpadeo de las llamas
        o.data.energy = en*(1+.14*math.sin(t*11+k*2.1)*math.sin(t*6.7+k))

n = int(SEG*FPS)
for i in range(n):
    t0 = time.time()
    animar(i/FPS, i/max(1, n-1))
    raw = os.path.join(DIR, f"r{i:04d}.png"); sc.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    tinta = os.path.join(DIR, "portada_tinta.jpg")               # mismo nombre = mismo trazo en cada cuadro
    sk.sketch(raw, tinta)
    a = Image.open(tinta).resize((L.W, L.H), Image.LANCZOS); a.save(tinta, quality=92)
    Image.fromarray((L.luz(tinta, raw)*255).astype(np.uint8)).save(os.path.join(DIR, f"f{i:04d}.jpg"), quality=92)
    print(f"CUADRO {i+1}/{n} {time.time()-t0:.1f}s libros={len(LIBROS)}", flush=True)

sal = os.path.join(OUT, f"anim_{ESC}.mp4")                       # interpola a 30 cuadros por segundo
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(DIR, "f%04d.jpg"),
                "-vf", "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", sal], check=True)
print("LISTO", sal)
