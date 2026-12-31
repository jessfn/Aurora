"""Anima escenas del libro en 3D (cámara lenta): se mueven la cámara, los objetos y la luz.
Uso: python animar.py CARPETA escena [segundos] [fps_de_render] [ancho]"""
import os, sys, math, random, time, subprocess
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(D, "..", "libro1")); sys.path.insert(0, D)
import bpy, numpy as np
from mathutils import Vector, Matrix
from PIL import Image
import render as r, sketch as sk
import luz as L

OUT, ESC = sys.argv[1], sys.argv[2]
# duración de cada plano en el tráiler
PLANOS = {"platos": 5.2, "fotos": 4.6, "puerta": 4.0, "ciudad": 4.7, "biblioteca": 4.0, "barrendero": 3.8, "torre": 1.9, "farolero": 2.0}
SEG = float(sys.argv[3]) if len(sys.argv) > 3 else PLANOS[ESC]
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
for n in ("mateo", "lia", "jacinta", "mama", "papa", "lantern", "dust", "sweeper", "candle", "door", "envelope", "roots"): anotar(n)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes["Background"].inputs["Color"].default_value = (.02, .035, .085, 1)
r.R.seed(1); getattr(r, "s_"+ESC)()
if ESC == "fotos": r.lia((0, 1.2, 1.25), .66)               # la hermana que va a desaparecer
r.light((-5, -6, 8), 650, (.72, .8, 1), 5, "AREA", (0, 5, 1))
sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = 14; c.volume_step_rate = 3.0
c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.use_denoising = True; c.max_bounces = 5
c.volume_bounces = 1; c.sample_clamp_indirect = 8
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = ANCHO, ANCHO*16//9
sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = .55; sc.view_settings.look = "AgX - Medium High Contrast"
bpy.context.view_layer.update()

def todos(n): return [o for g in GRUPOS.get(n, []) for o in g]
def mover(objs, d):
    for o in objs:
        if "p0" not in o: o["p0"] = list(o.location)
        o.location = Vector(o["p0"]) + Vector(d)
BASE = {}
def girar(objs, pivote, ang, eje="Z", mas=(0, 0, 0)):
    """Gira objetos alrededor de un punto, a partir de su posición original."""
    for o in objs:
        if o.name not in BASE: BASE[o.name] = o.matrix_basis.copy()
        o.matrix_basis = Matrix.Translation(Vector(mas)+Vector(pivote)) @ Matrix.Rotation(ang, 4, eje) @ Matrix.Translation(-Vector(pivote)) @ BASE[o.name]
def suave(x): x = min(1, max(0, x)); return x*x*(3-2*x)

luces = [(o, o.data.energy) for o in bpy.data.objects if o.type == "LIGHT" and o.data.color[2] < .6]
rnd = random.Random(5)
AVANCE = {"platos": 1.1, "fotos": .9, "puerta": 1.2, "ciudad": 3.2, "biblioteca": 1.5, "barrendero": 1.3, "torre": .8, "farolero": 1.0}[ESC]

LIBROS = []
if ESC == "biblioteca":                                     # tapas de .34 x .45, por pares
    tapas = [o for o in bpy.data.objects if o.type == "MESH" and abs(o.dimensions.y-.45) < .03 and o.dimensions.z < .12 and o.location.z > 1.4 and abs(o.location.x) < 2.6]
    for i in range(0, len(tapas)-1, 2):
        a, b = tapas[i], tapas[i+1]
        LIBROS.append((a, b, (a.location+b.location)/2, a.rotation_euler.z, rnd.uniform(0, 6.3), rnd.uniform(.9, 1.6), rnd.uniform(-.3, .3)))

LLUVIA, MOTAS, ANILLO, ESCOBA = [], [], [], []
if ESC == "platos":
    LLUVIA = [o for o in bpy.data.objects if o.type == "MESH" and abs(o.location.y-4.29) < .03 and o.dimensions.x < .08 and 1.9 < o.location.z < 4.1 and max(o.dimensions) < .25]
if ESC == "fotos":
    ANILLO = [o for o in bpy.data.objects if o.type == "MESH" and abs(o.location.y-1.24) < .005 and max(o.dimensions) < .04]
    polvo = r.GLOW(9, (1, .75, .4)); base = r.ball((0, 1.1, 1.3), .011, polvo)
    for i in range(170):
        o = base if i == 0 else bpy.data.objects.new("chispa", base.data)
        if i: bpy.context.collection.objects.link(o)
        p = Vector((rnd.gauss(0, .1), 1.12+rnd.uniform(-.05, .05), 1.3+rnd.random()*1.1))
        MOTAS.append((o, p, rnd.uniform(0, 1.1), Vector((rnd.uniform(-.25, .25), rnd.uniform(-.25, .05), rnd.uniform(.25, .8))), rnd.uniform(0, 6.3)))
if ESC == "barrendero":                                      # la escoba: lo que queda a la derecha del cuerpo
    pivote = Vector((-.2+.7*1.35, 7-.3*1.35, 1.9*1.35))
    for o in todos("sweeper"):
        cajas = [o.matrix_world @ Vector(v) for v in o.bound_box]
        if sum((v.x for v in cajas))/8 > -.2+.62*1.35: ESCOBA.append(o)

def animar(t, u):
    e = suave(u)
    cam = bpy.context.scene.camera
    hacia = (MIRA["target"]-MIRA["loc"]).normalized()
    cam.location = MIRA["loc"] + hacia*(AVANCE*(.6*u+.4*e)) + Vector((.22*(e-.5), 0, .08*(e-.5)))
    if ESC == "torre":                                       # la cámara sube hasta la cima
        cam.location.z = 1.0+2.4*u
        mira = MIRA["target"] + Vector((0, 0, -1.3+2.4*u))
        cam.rotation_euler = (mira-cam.location).to_track_quat("-Z", "Y").to_euler()
    for k, (o, en) in enumerate(luces):                      # parpadeo de las llamas
        o.data.energy = en*(1+.16*math.sin(t*11+k*2.1)*math.sin(t*6.7+k))
    for k, o in enumerate(todos("dust")): mover([o], (.05*math.sin(t*1.3+k), -.03*t, .09*t+.04*math.sin(t+k*.7)))
    for k, o in enumerate(todos("roots")): mover([o], (.07*math.sin(t*1.1+k), 0, .03*math.sin(t*.8+k*2)))
    for a, b, centro, rz, fase, vel, deriva in LIBROS:       # aletean como pájaros
        ala = .65*math.sin(2*math.pi*vel*t+fase)
        p = centro + Vector((deriva*t, -.28*t, .14*math.sin(2*math.pi*vel*t*.5+fase)))
        for o, d in ((a, -1), (b, 1)):
            o.location = p + Vector((d*.165*math.cos(rz)*math.cos(ala), d*.165*math.sin(rz)*math.cos(ala), .165*math.sin(ala)+.04))
            o.rotation_euler = (0, -d*ala, rz)

    paso = {"biblioteca": .16, "puerta": .17, "ciudad": .42, "barrendero": .05, "farolero": .08, "torre": .06}.get(ESC, 0)
    if paso:                                                 # avanzan hacia adentro de la escena
        for n in ("mateo", "jacinta") + (("lantern",) if ESC == "biblioteca" else ()):
            mover(todos(n), (0, paso*t, .014*abs(math.sin(t*4.2))))

    if ESC == "platos":
        apagadas = t >= 4.95                                 # soplido
        for k, g in enumerate(GRUPOS.get("candle", [])):
            llama = [o for o in g if o.type == "MESH" and .12 < o.dimensions.z < .23 and o.dimensions.x < .11]
            f = 1+.22*math.sin(t*13+k*1.7)*math.sin(t*7.9+k)
            for o in llama: o.scale = (f**-.5, f**-.5, 2.1*f); o.hide_render = apagadas
            for o in g:
                if o.type == "LIGHT": o.data.energy = 0 if apagadas else 2.5*f
        for o in LLUVIA:
            if "z0" not in o: o["z0"] = o.location.z
            o.location.z = 2.0 + (o["z0"]-2.0-1.6*t) % 2.0

    if ESC == "fotos":
        for g in ("lia",):
            for o in todos(g):
                for h in [o]+list(o.children_recursive): h.hide_render = t >= 1.35
        for o, p, sale, v, fase in MOTAS:                    # ella se deshace en luz
            vida = t-(.75+sale*.75)
            o.hide_render = not (0 <= vida < 2.2)
            if not o.hide_render:
                o.location = p + v*vida + Vector((.07*math.sin(vida*5+fase), 0, 0))
                k = max(.05, 1-vida/2.2); o.scale = (k, k, k)
        for o in ANILLO: o.hide_render = t < 1.9             # queda el hueco
        for k, o in enumerate(todos("envelope")):
            sube = max(0, t-2.0)
            girar([o], o.matrix_basis.translation if o.name not in BASE else BASE[o.name].translation, (.25 if k else -.25)*sube, "Z", (0, 0, .09*sube**1.5))

    if ESC == "puerta":                                      # la puerta se abre poco a poco
        hojas = GRUPOS["door"][0][-7:]
        ang = .05 + 1.3*suave((t-.25)/3.3)
        girar(hojas, (-1.2, 6-.2, 0), -(ang-1.0))

    if ESC == "barrendero":
        cuerpo = todos("sweeper")
        d = (.06*math.sin(t*1.9), -.42*t, 0)                 # se acerca barriendo
        girar([o for o in cuerpo if o not in ESCOBA], (0, 0, 0), 0, "Z", d)
        girar(ESCOBA, (-.2+.7*1.35, 7-.3*1.35, 1.9*1.35), .3*math.sin(t*3.6), "Y", d)
        for k, o in enumerate(todos("envelope")):
            if o.name not in BASE: BASE[o.name] = o.matrix_basis.copy()
            c = BASE[o.name].translation
            empuje = suave((t-.3*(k % 5))/2.5)
            girar([o], c, empuje*((k % 7)-3)*.6, "Z", (empuje*.45*math.sin(k), -.25*empuje, empuje*(.2+.5*((k*37) % 10)/10)*abs(math.sin(t*1.4+k))))

    if ESC == "farolero":
        for n in ("papa",): mover(todos(n), (.03*math.sin(t*2), 0, .01*math.sin(t*3)))

n = int(SEG*FPS)
for i in range(n):
    t0 = time.time()
    if os.path.exists(os.path.join(DIR, f"f{i:04d}.jpg")): continue      # permite reanudar
    animar(i/FPS, i/max(1, n-1))
    raw = os.path.join(DIR, f"r{i:04d}.png"); sc.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    tinta = os.path.join(DIR, "portada_tinta.jpg")               # mismo nombre = mismo trazo en cada cuadro
    sk.sketch(raw, tinta)
    a = Image.open(tinta).resize((L.W, L.H), Image.LANCZOS); a.save(tinta, quality=92)
    Image.fromarray((L.luz(tinta, raw)*255).astype(np.uint8)).save(os.path.join(DIR, f"f{i:04d}.jpg"), quality=92)
    print(f"CUADRO {i+1}/{n} {time.time()-t0:.1f}s", flush=True)

sal = os.path.join(OUT, f"anim_{ESC}.mp4")                       # interpola a 30 cuadros por segundo
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(DIR, "f%04d.jpg"),
                "-vf", "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", sal], check=True)
print("LISTO", sal)
