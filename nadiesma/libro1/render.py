"""Ilustraciones 3D de Nadiesma (Blender/Cycles). Uso: python render.py [escena ...]
Requiere: pip install bpy pillow numpy"""
import bpy, math, random, sys, os
import numpy as np
from mathutils import Vector
from PIL import Image, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
R = random.Random(1)
PI = math.pi

# ---------- materiales PBR ----------
def mat(name, color, rough=0.6, metal=0.0, bump=0.0, scale=8.0, emit=0.0, glass=False, vary=0.35, stretch=(1,1,1)):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = emit
    if glass:
        b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.45
    if bump or vary:
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = stretch
        no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale
        no.inputs["Detail"].default_value = 9; no.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], no.inputs["Vector"])
        if vary and not emit and not glass:
            ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
            e[0].position = 0.35; e[0].color = (*[c*(1-vary) for c in color], 1)
            e[1].position = 0.7; e[1].color = (*[min(1, c*(1+vary)) for c in color], 1)
            nt.links.new(no.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.08
            nt.links.new(no.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

WOOD  = lambda: mat("madera", (.16,.07,.028), .38, bump=.35, scale=3, vary=.6, stretch=(1,14,14))
STONE = lambda: mat("piedra", (.12,.115,.11), .85, bump=.9, scale=5)
WET   = lambda: mat("mojado", (.035,.037,.045), .09, bump=.12, scale=2.5)
PAPER = lambda: mat("papel", (.55,.47,.32), .75, bump=.25, scale=18, vary=.2)
BRASS = lambda: mat("laton", (.55,.34,.09), .28, 1.0, bump=.12, scale=30, vary=.2)
IRON  = lambda: mat("hierro", (.05,.05,.055), .4, 1.0, bump=.3, scale=20)
CERA  = lambda: mat("ceramica", (.72,.70,.64), .08, bump=.04, scale=25, vary=.06)
BLUE  = lambda: mat("azul", (.02,.07,.3), .12)
YELL  = lambda: mat("amarillo", (.85,.5,.04), .1, bump=.04, vary=.08)
GLASS = lambda: mat("vidrio", (.85,.92,.95), .03, glass=True, vary=0)
GLOW  = lambda s=25, c=(1,.55,.16): mat(f"luz{s}{c}", c, .5, emit=s, vary=0)
CLOTH = lambda n, c: mat("tela"+n, c, .92, bump=.55, scale=55, vary=.25)
SKIN  = lambda: mat("piel", (.42,.21,.12), .5, bump=.1, scale=40, vary=.12)
HAIR  = lambda: mat("pelo", (.025,.014,.008), .42, bump=.8, scale=14, stretch=(6,6,1))

# ---------- geometría ----------
def link(o, m=None):
    if o.name not in bpy.context.collection.objects: bpy.context.collection.objects.link(o)
    if m: o.data.materials.append(m)
    return o
def mesh(name, verts, faces, m, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return link(bpy.data.objects.new(name, me), m)
def box(loc, size, m, rot=(0,0,0), bev=0.02):
    x,y,z = [s/2 for s in size]
    v = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o = mesh("caja", v, f, m); o.location = loc; o.rotation_euler = rot
    if bev:
        md = o.modifiers.new("b", "BEVEL"); md.width = min(bev, min(size)*.3); md.segments = 2
    return o
def lathe(profile, loc, m, n=48, rot=(0,0,0)):
    """Sólido de revolución a partir de [(radio, altura)]."""
    v, f = [], []
    for r,z in profile:
        v += [(r*math.cos(2*PI*i/n), r*math.sin(2*PI*i/n), z) for i in range(n)]
    for k in range(len(profile)-1):
        for i in range(n):
            a,b = k*n+i, k*n+(i+1)%n
            f.append((a,b,b+n,a+n))
    o = mesh("torno", v, f, m, True); o.location = loc; o.rotation_euler = rot
    return o
def cyl(loc, r, h, m, rot=(0,0,0), r2=None, n=32):
    r2 = r if r2 is None else r2
    return lathe([(0,0),(r,0),(r2,h),(0,h)], loc, m, n, rot)
def ball(loc, r, m, sc=(1,1,1)):
    o = lathe([(math.sin(PI*i/24)*r, -math.cos(PI*i/24)*r) for i in range(25)], loc, m, 36); o.scale = sc; return o
def rod(a, b, r, m, r2=None):
    a, b = Vector(a), Vector(b); d = b-a
    o = cyl(a, r, d.length, m, r2=r2, n=14); o.rotation_euler = d.to_track_quat("Z","Y").to_euler(); return o
def curve(points, r, m, taper=True):
    cu = bpy.data.curves.new("c","CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    s = cu.splines.new("BEZIER"); s.bezier_points.add(len(points)-1)
    for i,(p,co) in enumerate(zip(s.bezier_points, points)):
        p.co = co; p.handle_left_type = p.handle_right_type = "AUTO"
        p.radius = 1 - (.8*i/(len(points)-1) if taper else 0)
    o = bpy.data.objects.new("c", cu); bpy.context.collection.objects.link(o); cu.materials.append(m); return o

# ---------- objetos ----------
def plate(loc, rim=None, crack=False):
    lathe([(0,.02),(.5,.02),(.62,.035),(.9,.14),(.92,.12),(.64,0),(0,0)], loc, CERA() if not crack else YELL(), 72)
    x,y,z = loc
    if rim: lathe([(.74,.0838),(.86,.1285)], (x,y,z+.004), rim, 72)
    if crack: curve([(x-.05,y-.5,z+.05),(x+.1,y-.25,z+.045),(x-.08,y-.1,z+.045),(x+.07,y+.15,z+.045)], .012, IRON())
def candle(loc, h=.5):
    x,y,z = loc
    cyl(loc, .045, h, CERA())
    ball((x,y,z+h+.09), .045, GLOW(40), (1,1,2.1))
    light((x,y,z+h+.12), 9, (1,.55,.22), .05)
def lantern(loc, s=1.0, power=60):
    x,y,z = loc
    cyl((x,y,z), .2*s, .05*s, BRASS()); cyl((x,y,z+.45*s), .24*s, .04*s, BRASS())
    cyl((x,y,z+.49*s), .22*s, .18*s, BRASS(), r2=.02*s)
    for i in range(4):
        a = PI/4+i*PI/2
        rod((x+.17*s*math.cos(a), y+.17*s*math.sin(a), z), (x+.17*s*math.cos(a), y+.17*s*math.sin(a), z+.47*s), .014*s, BRASS())
    ball((x,y,z+.24*s), .09*s, GLOW(30), (1,1,1.4))
    light((x,y,z+.25*s), power*s, (1,.55,.18), .1*s)
def jar(loc, s=1.0, hue=(1,.6,.2)):
    x,y,z = loc
    lathe([(0,0),(.17*s,0),(.2*s,.05*s),(.2*s,.36*s),(.12*s,.45*s),(.12*s,.5*s)], loc, GLASS(), 24)
    cyl((x,y,z+.49*s), .135*s, .07*s, BRASS(), n=24)
    ball((x,y,z+.22*s), .055*s, GLOW(22, hue))
    box((x,y-.201*s,z+.13*s), (.17*s,.006,.09*s), PAPER(), bev=0)
def envelope(loc, rot, w=.7):
    o = box(loc, (w, w*.62, .02), PAPER(), rot, bev=.004)
    for a,b in (((-.5,.31),(0,-.02)),((.5,.31),(0,-.02))):
        c = curve([(a[0]*w,a[1]*w,.014),(b[0]*w,b[1]*w,.014)], .005, IRON(), False); c.parent = o
    s = cyl((0,0,.012), w*.07, .012, mat("lacre",(.2,.01,.01),.3)); s.parent = o
    return o
def house(x, y, w, h, d=1.6, tilt=0.0, lit=.45):
    base = [box((x,y,h/2), (w,d,h), STONE(), (0,tilt,0), .05)]
    roof = mesh("techo", [(-w*.62,-d*.6,0),(w*.62,-d*.6,0),(w*.62,d*.6,0),(-w*.62,d*.6,0),(0,0,w*R.uniform(.6,1.3))],
                [(0,1,4),(1,2,4),(2,3,4),(3,0,4),(0,3,2,1)], mat("teja",(.055,.03,.035),.55,bump=1,scale=12))
    roof.location = (x + math.sin(tilt)*h/2, y, h)
    z = .5
    while z < h-.4:
        xx = x-w/2+.32
        while xx < x+w/2-.2:
            on = R.random() < lit
            tx = xx + math.sin(tilt)*(z-h/2)
            box((tx, y-d/2-.02, z), (.24,.05,.42), GLOW(R.choice([3,5,9])) if on else IRON(), (0,tilt,0), 0)
            box((tx, y-d/2-.06, z-.24), (.34,.1,.05), WOOD(), (0,tilt,0))
            box((tx, y-d/2-.05, z), (.025,.02,.42), WOOD(), (0,tilt,0), 0)
            xx += .52
        z += .8
def street(depth=18, wide=3.4, seed=4):
    R.seed(seed)
    floor(WET())
    for side in (-1,1):
        y = 1.0
        while y < depth:
            w = R.uniform(1.3,2.1); h = R.uniform(2.6,6.5)
            house(side*(wide+R.uniform(0,.6)), y, w, h, tilt=side*R.uniform(-.07,.07)); y += w+.25
    x = -wide
    while x < wide:
        w = R.uniform(1.2,2); house(x+w/2, depth+2, w, R.uniform(3,8), tilt=R.uniform(-.09,.09)); x += w+.15
    for i in range(int(depth/4)):
        for side in (-1,1):
            y = 2+i*4+(side>0)*2
            rod((side*2,y,0),(side*2,y,2.2), .045, IRON()); lantern((side*2,y,2.15), .75, 50)
def roots(n=40, z=9, area=7, depth=16, seed=8):
    R.seed(seed); m = mat("raiz",(.05,.032,.02),.8,bump=1,scale=10)
    for _ in range(n):
        x,y = R.uniform(-area,area), R.uniform(3,depth); L = R.uniform(1,3.5)
        curve([(x,y,z),(x+R.uniform(-.5,.5),y,z-L*.5),(x+R.uniform(-.8,.8),y+R.uniform(-.3,.3),z-L)], R.uniform(.04,.13), m)
def floor(m, size=60, z=0.0): box((0,size/4,z-.1), (size,size,.2), m, bev=0)
def wall(y, m, w=20, h=10): box((0,y,h/2), (w,.3,h), m, bev=0)
def bricks(y, x0, x1, z1, m):
    z=.0; row=0
    while z < z1:
        x = x0 + (row%2)*.3
        while x < x1:
            box((x, y+R.uniform(-.03,.03), z+.15), (.57,.35,.27), m, bev=.03); x += .6
        z += .3; row += 1

def fuse(parts):
    """Une las piezas de un mismo material en una malla continua y suave."""
    groups, rest = {}, []
    for o in parts:
        m = o.data.materials[0]
        if o.type == "MESH" and (m.name.startswith("tela") or m.name == "piel"): groups.setdefault(m.name, []).append(o)
        else: rest.append(o)
    for objs in groups.values():
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bpy.ops.object.join()
        o = objs[0]
        r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = .014; r.use_smooth_shade = True
        sm = o.modifiers.new("s", "SMOOTH"); sm.iterations = 6; sm.factor = .6
        rest.append(o)
    return rest

def person(loc, s=1.0, rz=0.0, shirt=(.05,.1,.22), pants=(.03,.03,.04), braid=False, skirt=False, sit=False, hat=False, name="a",
           eyes=(.12,.045,.008), hair=(.035,.016,.006), glasses=False, beard=False, freckles=False, bun=False, pigtails=False, chubby=1.0, mood=1):
    """Figura vista de frente hacia -Y; rz la gira (PI = de espaldas)."""
    parts = []
    sh, pa, sk = CLOTH(name+"s", shirt), CLOTH(name+"p", pants), SKIN()
    ha = mat("pelo"+str(hair), hair, .42, bump=.6, scale=14, stretch=(6,6,1))
    hip = .55 if sit else .82
    for d in (-.12,.12):
        if sit:
            parts += [rod((d,0,hip),(d,-.42,hip+.05),.095,pa,.08), rod((d,-.42,hip+.05),(d,-.45,.08),.08,pa,.065)]
            parts.append(ball((d,-.5,.07), .12, IRON(), (.85,1.35,.65)))
        else:
            parts += [rod((d,0,hip),(d*1.15,0,.1),.095,pa,.068), ball((d*1.15,-.06,.07), .12, IRON(), (.85,1.35,.65))]
    torso = lathe([(0,hip-.04),(.2,hip-.02),(.19,hip+.2),(.245,hip+.48),(.22,hip+.58),(.075,hip+.66),(0,hip+.66)], (0,0,0), sh, 36)
    torso.scale = (chubby,.74*chubby,1); parts.append(torso)
    if skirt: parts.append(lathe([(.38,hip-.38),(.19,hip+.12)], (0,0,0), sh, 36))
    for d in (-1,1):
        parts += [rod((d*.21*chubby,0,hip+.55),(d*.34*chubby,0,hip+.26),.075,sh,.058), rod((d*.34*chubby,0,hip+.26),(d*.36*chubby,-.04,hip-.02),.05,sk,.04),
                  ball((d*.362*chubby,-.045,hip-.07), .058, sk)]
    H = hip+.93; k = 1.34   # cabeza grande, proporción de ilustración
    def P(x,y,z): return (x*k, y*k, H+z*k)
    def B(x,y,z,r,m,sc=(1,1,1)): parts.append(ball(P(x,y,z), r*k, m, sc))
    def C(pts, r, m, taper=False): parts.append(curve([P(*q) for q in pts], r*k, m, taper))
    parts.append(rod((0,0,hip+.62),(0,0,H-.14),.065,sk))
    B(0,0,0,.17,sk,(.97,.95,1.03))
    B(0,.03,.04,.181,ha,(1.02,1,1.0))
    R.seed(len(name)+int(s*10))
    for i in range(44):                      # mechones laterales y traseros
        an = R.uniform(-PI*.02, PI*1.02); zz = R.uniform(.02,.15)
        q = (.155*math.cos(an), .07+.11*math.sin(an), zz)
        C([q, (q[0]*1.2, q[1]+.03, zz-.09), (q[0]*1.14, q[1]+.02, -.11-R.uniform(0,.07))], .02, ha, True)
    for i in range(13):                      # flequillo
        x0 = -.12+i*.02
        C([(x0*.6,-.05,.185), (x0,-.15,.145), (x0*1.12+.02,-.168,.075+R.uniform(-.012,.022))], .018, ha, True)
    white = mat("ojoblanco",(.8,.8,.78),.25,vary=0); iris = mat("iris"+str(eyes),eyes,.12,vary=0)
    black = mat("negro",(.003,.002,.002),.1,vary=0); shine = GLOW(3,(1,1,1))
    for d in (-.062,.062):
        B(d,-.148,.005,.038,white,(1,.55,1.12))
        B(d*.97,-.169,.002,.022,iris,(1,.45,1.1))
        B(d*.97,-.178,.002,.011,black,(1,.45,1.1))
        B(d*.97-.007,-.184,.014,.0055,shine)
        C([(d-.036,-.162,.042),(d,-.178,.054),(d+.036,-.162,.04)], .0045, black)                 # párpado
        C([(d-.04,-.155,.072+(mood<0)*(d>0)*.02),(d,-.172,.088),(d+.04,-.155,.072+(mood<0)*(d<0)*.02)], .008, ha)  # ceja
        B(d*1.85,-.128,-.05,.026,mat("mejilla",(.55,.12,.08),.6,vary=0),(1,.28,.7))
        B(d*2.7,0,-.01,.036,sk,(.55,.8,1.1))                                                      # oreja
    B(0,-.172,-.035,.022,sk,(.9,1,1.05))
    C([(-.045,-.158,-.078),(0,-.17,-.078-.018*mood),(.045,-.158,-.078)], .007, mat("labio",(.25,.035,.03),.4,vary=0))
    if freckles:
        R.seed(8)
        for i in range(16):
            x = R.uniform(.04,.11)*(1 if i%2 else -1); B(x,-.156+abs(x)*.12,R.uniform(-.055,-.025),.0045,mat("peca",(.16,.06,.025),.6,vary=0))
    if glasses:
        for d in (-.062,.062):
            C([(d+.052*math.cos(t*PI/8), -.2, .005+.048*math.sin(t*PI/8)) for t in range(17)], .0055, IRON())
        C([(-.012,-.2,.012),(.012,-.2,.012)], .005, IRON())
    if beard:
        R.seed(3)
        for i in range(150):
            an = R.uniform(PI*1.08, PI*1.92); zz = R.uniform(-.15,-.085)
            q = (.158*math.cos(an), .155*math.sin(an)*(1-abs(zz+.085)), zz)
            C([q,(q[0]*1.05,q[1]*1.06,zz-.035)], .011, ha, True)
        C([(-.05,-.168,-.062),(0,-.182,-.055),(.05,-.168,-.062)], .012, ha)
    if braid:
        for i in range(11): B(.155+.012*math.sin(i*2.4)+i*.004, .03-min(i,4)*.045, -.06-i*.062, .056-i*.0028, ha, (1,.85,1.15))
        B(.2,-.15,-.75,.032,mat("liston",(.35,.02,.03),.5))
    if bun:
        B(0,.1,.2,.085,ha); C([(-.12,.14,.23),(.13,.08,.19)], .006, BRASS())
    if pigtails:
        for d in (-1,1):
            B(d*.2,.02,.03,.075,ha,(.85,.9,1.25)); B(d*.165,.02,.085,.03,mat("liston",(.35,.02,.03),.5))
    if hat:
        parts += [cyl((0,0,H+.19), .36, .03, IRON()), cyl((0,0,H+.21), .21, .34, IRON())]
    parts = fuse(parts)
    e = bpy.data.objects.new("persona", None); bpy.context.collection.objects.link(e)
    for p in parts: p.parent = e
    e.location = loc; e.scale = (s,s,s); e.rotation_euler = (0,0,rz); return e

def mateo(loc, s=1.05, rz=0, **k):
    return person(loc,s,rz, **{**dict(shirt=(.02,.12,.42), pants=(.06,.05,.09), hair=(.012,.008,.006), name="mateo"), **k})
def lia(loc, s=.82, rz=0, **k):
    return person(loc,s,rz, **{**dict(shirt=(.85,.45,.02), pants=(.1,.04,.04), skirt=True, pigtails=True, hair=(.07,.028,.008), name="lia"), **k})
def jacinta(loc, s=1.02, rz=0, **k):
    return person(loc,s,rz, **{**dict(shirt=(.04,.24,.13), pants=(.09,.05,.03), skirt=True, braid=True, freckles=True, hair=(.19,.05,.01), eyes=(.02,.16,.08), name="jacinta"), **k})
def chema(loc, s=.98, rz=0, **k):
    return person(loc,s,rz, **{**dict(shirt=(.5,.03,.02), pants=(.05,.09,.06), glasses=True, chubby=1.22, hair=(.09,.04,.012), eyes=(.02,.07,.2), name="chema"), **k})
def papa(loc, s=1.4, rz=0, **k):
    return person(loc,s,rz, **{**dict(shirt=(.5,.34,.16), pants=(.04,.07,.16), beard=True, hair=(.02,.011,.006), name="papa"), **k})
def mama(loc, s=1.3, rz=0, **k):
    return person(loc,s,rz, **{**dict(shirt=(.4,.04,.07), pants=(.05,.03,.04), skirt=True, bun=True, hair=(.03,.012,.005), name="mama"), **k})
def remedios(loc, s=1.25, rz=0, **k):
    return person(loc,s,rz, **{**dict(shirt=(.2,.035,.24), pants=(.05,.02,.06), skirt=True, bun=True, glasses=True, chubby=1.3, hair=(.42,.4,.42), name="remedios"), **k})

def sweeper(loc, s=1.0):
    x,y,z = loc; black = CLOTH("barr", (.008,.008,.011))
    lathe([(0,0),(.55,0),(.3,.9),(.2,1.9),(.34,2.5),(.1,2.7),(0,2.7)], loc, black, 40).scale = (s,s*.7,s)
    ball((x,y,z+2.95*s), .2*s, mat("sinrostro",(.45,.43,.4),.4,bump=.15), (.9,.9,1.2))
    cyl((x,y,z+3.1*s), .42*s, .04*s, IRON()); cyl((x,y,z+3.14*s), .24*s, .45*s, IRON())
    for d in (-1,1): curve([(x+d*.28*s,y,z+2.45*s),(x+d*.55*s,y-.1,z+1.9*s),(x+d*.75*s,y-.25,z+1.55*s)], .08*s, black)
    a = Vector((x+.6*s,y-.3,z+2.2*s)); b = Vector((x+1.15*s,y-.45,z+.55*s)); rod(a,b,.035*s,WOOD())
    R.seed(3)
    for i in range(130):
        e = b+Vector((R.uniform(-.1,.55),R.uniform(-.25,.25),-.55+R.uniform(-.02,.2)))*s
        curve([b, (b+e)/2+Vector((.03,0,.02)), e], .012*s, IRON())

# ---------- luz y cámara ----------
def light(loc, power, color, size=.2, kind="POINT", target=None, spot=40):
    l = bpy.data.lights.new("l", kind); l.energy = power; l.color = color
    if kind=="AREA": l.size = size
    else: l.shadow_soft_size = size
    if kind=="SPOT": l.spot_size = math.radians(spot); l.spot_blend = .6
    o = bpy.data.objects.new("l", l); bpy.context.collection.objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
    return o
def fog(density=.025, color=(.6,.68,.85), center=(0,8,5), size=(30,30,14)):
    m = bpy.data.materials.new("niebla"); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    v = nt.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Color"].default_value = (*color,1)
    v.inputs["Density"].default_value = density; v.inputs["Anisotropy"].default_value = .55
    nt.links.new(v.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    box(center, size, m, bev=0)
def dust(n, center, spread, r=.008, s=6, seed=9):
    R.seed(seed); m = GLOW(s,(1,.7,.35))
    base = ball(center, r, m); me = base.data
    for _ in range(n):
        o = bpy.data.objects.new("mota", me); bpy.context.collection.objects.link(o)
        o.location = [c+R.uniform(-d,d) for c,d in zip(center,spread)]; k = R.uniform(.4,1.6); o.scale=(k,k,k)
def camera(loc, target, lens=40, fstop=None):
    c = bpy.data.cameras.new("cam"); c.lens = lens
    o = bpy.data.objects.new("cam", c); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
    if fstop:
        c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(target)-Vector(loc)).length
    bpy.context.scene.camera = o

# ---------- escenas ----------
def table(z=1.0):
    for i in range(7): box((-2.4+i*.8, 1, z-.08), (.79,3.6,.16), WOOD(), bev=.02)
def kitchen_window(y=4.5):
    wall(y, mat("pared",(.16,.11,.08),.9,bump=.3,scale=6))
    box((0,y-.17,3), (2.6,.05,2.2), GLOW(.9,(.12,.22,.5)), bev=0)
    for x in (-1.3,0,1.3): box((x,y-.25,3), (.11,.12,2.3), WOOD())
    for z in (1.9,3,4.1): box((0,y-.25,z), (2.7,.12,.11), WOOD())
    R.seed(2)
    for _ in range(220):
        x,z = R.uniform(-1.25,1.25), R.uniform(2,4); rod((x,y-.21,z),(x-.03,y-.21,z-R.uniform(.05,.2)), .003, GLOW(1.2,(.5,.65,1)))

def s_platos():
    table(); kitchen_window()
    plate((-1.45,.6,1), None); plate((1.45,.6,1), BLUE()); plate((0,-.05,1), crack=True)
    cyl((0,1.7,1), .62, .38, CERA()); lathe([(0,.38),(.62,.38),(.66,.34)], (0,1.7,1.01), mat("crema",(.85,.78,.62),.35,bump=.5,scale=14))
    for i in range(13): candle((.33*math.cos(i*.483*1.9)*(1 if i%2 else .55), 1.7+.33*math.sin(i*.483*1.9)*(1 if i%2 else .55), 1.38), .24+.05*(i%3))
    light((-3,-1,4), 90, (.45,.6,1), 1.5, "AREA", (0,1,1)); light((2.5,0,3), 70, (1,.7,.4), 1, "AREA", (0,1,1))
    camera((0,-4.1,3.5), (0,.9,1.2), 45, 1.6)
def frame(x,y,z,w,h,rz=0):
    for dx,dz,sx,sz in ((0,h/2,w+.16,.16),(0,-h/2,w+.16,.16),(-w/2,0,.16,h),(w/2,0,.16,h)):
        box((x+dx,y,z+dz), (sx,.14,sz), BRASS())
    box((x,y+.06,z), (w,.03,h), PAPER(), bev=0)
def s_fotos():
    table(); wall(3.4, mat("papeltapiz",(.09,.12,.1),.9,bump=.4,scale=9))
    frame(0,1.3,2.15,3,2.1)
    mama((-.85,1.22,1.25), .85); mateo((.85,1.22,1.25), .72)
    lathe([(0,0),(.27,0)], (0,1.27,1.3), IRON(), 32).scale=(1,.3,1)
    for i in range(26):
        a=2*PI*i/26; ball((.22*math.cos(a), 1.24, 1.85+.5*math.sin(a)), .014, GLOW(5,(.6,.75,1)))
    candle((-2.1,.7,1), .55); candle((2.2,.9,1), .35); envelope((1.3,-.2,1.02), (0,0,.4)); envelope((-1.2,0,1.02),(0,0,-.3))
    dust(120,(0,1,2.3),(2,.5,1), .006, 4)
    light((-3,-2,4), 110, (.5,.65,1), 1.2, "AREA", (0,1,2)); light((2,-1,3.5), 80, (1,.65,.35), .8, "AREA", (0,1,2))
    camera((.5,-3.9,2.9), (0,1.2,2), 45, 2)
def s_cuaderno():
    table()
    for d in (-1,1):
        box((d*.72,.6,1.07), (1.42,1.95,.11), mat("cuero",(.022,.014,.012),.42,bump=.7,scale=35), (0,d*.04,0))
        for k in range(5): box((d*.69,.6,1.13+k*.012), (1.32-k*.01,1.82,.01), PAPER(), (0,d*.035,0), 0)
        R.seed(d+5)
        for r in range(13):
            x = d*.69-.56
            while x < d*.69+.48:
                w = R.uniform(.05,.17); box((x+w/2,1.35-r*.122,1.205), (w,.025,.004), IRON(), bev=0); x += w+.035
    rod((.5,-.5,1.24),(1.75,.2,1.24), .04, WOOD(), .012)
    lantern((-1.85,1.6,1), 1.1, 45); candle((1.9,1.4,1), .6)
    cyl((2,-.2,1), .2, .3, GLASS()); cyl((2,-.2,1.01), .17, .14, mat("tinta",(.004,.006,.03),.05))
    dust(160,(0,.8,1.9),(1.8,1,.8), .006, 7)
    light((-2,-2,4), 60, (.4,.55,1), 1.2, "AREA", (0,.6,1))
    camera((0,-2.9,3.9), (0,.55,1.05), 45, 1.4)
def s_estacion():
    floor(mat("duela",(.05,.028,.015),.3,bump=.5,scale=2,stretch=(10,1,1))); R.seed(11)
    wall(9, STONE())
    for side in (-1,1):
        for y in (2,3.8,5.6,7.4):
            for z in (.7,1.7,2.7,3.7):
                box((side*3,y,z), (1.1,1.75,.08), WOOD())
                for k in range(3):
                    h=R.uniform(.25,.62); c=R.choice([(.2,.06,.03),(.05,.1,.08),(.16,.12,.06),(.04,.05,.1)])
                    box((side*3+R.uniform(-.15,.15), y-.55+k*.55, z+h/2+.04), (.6,.45,h), mat("maleta"+str(c),c,.5,bump=.5,scale=22))
                    box((side*2.6, y-.55+k*.55, z+.18), (.02,.16,.09), PAPER(), (0,0,R.uniform(-.2,.2)), 0)
            box((side*3.55,y-.9,2.2), (.12,.12,4.4), WOOD())
    mateo((-.5,3.2,0), 1.35, PI+.15)
    lantern((-.02,3.05,1.05), .5, 25)
    light((3,6.5,6), 1800, (.55,.68,1), .15, "SPOT", (-1,3,0), 34); fog(.04, center=(0,5,3), size=(9,10,6.5))
    light((0,8,1.5), 60, (1,.6,.3), .5); dust(200,(0,4,2.5),(2,3,2), .006, 3)
    camera((.7,-2.6,1.9), (0,4,1.7), 34)
def door(y=6, open_=True):
    bricks(y, -5.4, -1.35, 6, STONE()); bricks(y, 1.65, 5.6, 6, STONE()); bricks(y, -1.35,1.65,0,STONE())
    R.seed(1)
    for i in range(19):
        a = PI*i/18; box((1.35*math.cos(a), y-.15, 3+1.35*math.sin(a)), (.42,.6,.28), STONE(), (0,PI/2-a,0), .05)
    for x in (-1.45,1.45):
        for k in range(10): box((x, y-.15, .15+k*.31), (.42,.6,.29), STONE(), bev=.05)
    box((0,y+1.2,2.2), (2.9,.05,4.4), GLOW(2.6,(1,.62,.25)), bev=0)
    R.seed(77)
    for k in range(10):
        zz = 3.15+k*.3; half = math.sqrt(max(0, 1.5**2-(zz-3)**2))
        for x0,x1 in ((-1.35,-half),(half,1.65)):
            if x1-x0 > .1: box(((x0+x1)/2, y, zz), (x1-x0,.35,.27), STONE(), bev=.03)
    for i in range(6): box((0,y+.3+i*.16,-.02-i*.07), (2.4,.16,.05), GLOW(1.5,(1,.6,.2)), bev=0)
    ang = 1.0 if open_ else 0
    for i in range(5):
        x = .24+i*.48; box((-1.2+x*math.cos(ang), y-.2-x*math.sin(ang), 1.9), (.47,.14,3.8), WOOD(), (0,0,-ang))
    for z in (.8,2.8): box((-1.2+1.2*math.cos(ang)-.09*math.sin(ang), y-.2-1.2*math.sin(ang)-.09*math.cos(ang), z), (2.3,.06,.16), IRON(), (0,0,-ang))
def s_puerta():
    floor(WET()); door(6)
    mateo((.45,3.4,0), 1.25, PI-.1)
    jacinta((-1.75,4.3,0), 1.2, .35)
    for i,x in enumerate((-3,2.9,3.4)): box((x,4.8-i*.3,.3+i*.05), (.9,.5,.6), mat("m2",(.12,.05,.02),.45,bump=.5,scale=20), (0,0,.2*i))
    fog(.05, (.9,.82,.7), (0,6,3), (12,8,7)); light((0,8.5,3.5), 1500, (1,.65,.3), .5, target=(0,0,0), kind="AREA")
    light((-4,0,5), 120, (.4,.55,1), 2, "AREA", (0,4,1)); dust(220,(0,4.5,2),(1.8,1.6,1.8), .007, 8)
    camera((0,-3.1,1.9), (0,6,2), 35)
def s_ciudad():
    street(); roots()
    mateo((-.45,1.6,0), 1.05, PI); jacinta((.55,1.9,0), 1.02, PI)
    light((4,12,11), 2500, (.45,.62,1), .3, "SPOT", (-1,9,0), 50); fog(.022); dust(240,(0,9,3),(3,7,2.5), .012, 6)
    camera((0,-3.6,2.5), (0,10,2.5), 30)
def s_mercado():
    street(16, 4.2, 12); roots(30, seed=2)
    cols=[(.28,.03,.03),(.03,.14,.12),(.2,.11,.02),(.09,.04,.18)]
    for i,(x,y) in enumerate(((-2.5,3.5),(2.5,4.5),(-2.4,7.5),(2.4,9))):
        box((x,y,.55), (1.7,.9,.12), WOOD())
        for dx in (-.75,.75): rod((x+dx,y+.3,0),(x+dx,y+.3,2.1), .045, WOOD()); rod((x+dx,y-.35,0),(x+dx,y-.35,.55), .045, WOOD())
        for k in range(7): box((x-.78+k*.26, y-.05, 2.12), (.25,1.2,.04), CLOTH("toldo%d%d"%(i,k%2), cols[i] if k%2 else (.5,.42,.28)), (-.25,0,0))
        for k in range(5): jar((x-.62+k*.31,y-.15,.62), .55, [(1,.6,.2),(.3,.8,1),(.9,.3,.6),(.4,1,.5),(1,.85,.4)][(i+k)%5])
        light((x,y-.3,1.8), 35, (1,.6,.3), .1)
    mateo((-.2,2.2,0), 1.05, PI); jacinta((.7,2.7,0), 1.0, PI-.4)
    person((-1.2,6,0), 1.1, .4, shirt=(.2,.2,.22), pants=(.15,.15,.17), name="gente"); person((.9,8,0), 1.15, -.3, shirt=(.25,.24,.22), name="gente2")
    for k in range(34): ball((-3+k*.18, 5.5, 3.3-.35*math.sin(k*PI/33)), .045, GLOW(14))
    fog(.022); light((-3,10,10), 1600, (.45,.62,1), .3, "SPOT", (1,6,0), 55); dust(160,(0,6,2.6),(3,5,1.5), .01, 6)
    camera((0,-2.6,2.5), (0,6,1.5), 30)
def s_barrendero():
    street(16, 3.2, 6); roots(25, seed=5)
    sweeper((-.2,7,0), 1.35)
    mateo((1.1,2.6,0), 1.05, PI+.35); jacinta((1.9,3,0), 1.0, PI+.5)
    R.seed(4)
    for i in range(90):
        t=R.random(); envelope((R.uniform(-2.5,2.5), 4+t*5, R.uniform(.05,2.6)*R.random()+.03), (R.uniform(-1,1),R.uniform(-1,1),R.uniform(-3,3)), .16)
    light((1.5,13,8), 3500, (.55,.7,1), .4, "SPOT", (-.3,6,0), 38); fog(.045); light((-1,4,.4), 25, (1,.5,.2), .2)
    camera((.3,-2.8,1.2), (0,7,2.5), 32)
def s_frascos():
    floor(WOOD()); wall(5.2, mat("tabla",(.07,.035,.018),.6,bump=.6,scale=3,stretch=(14,14,1)))
    hues=[(1,.6,.2),(.3,.75,1),(.9,.3,.6),(.4,1,.5),(1,.85,.4)]; R.seed(6)
    for z in (1.15,2.05,2.95,3.85):
        box((0,4.7,z), (8.4,.75,.09), WOOD())
        x=-3.9
        while x<3.9:
            s=R.uniform(.8,1.3); jar((x,4.65,z+.05), s, R.choice(hues)); x+=.42*s+.08
    box((0,2,1.0), (4.2,1.1,.14), WOOD()); box((0,2.1,.45), (4,.9,.95), WOOD())
    jar((-.5,1.75,1.08), 1.25); lantern((1.45,2,1.07), .8, 20)
    remedios((0,3.3,.25), 1.25)
    mateo((-1.25,.5,0), 1.0, PI-.35)
    fog(.03, (.9,.8,.65), (0,2.5,2.5), (9,6,5)); light((-3,0,4), 90, (.5,.65,1), 1, "AREA", (0,3,1.5))
    camera((.3,-3.1,2.35), (0,3.5,1.9), 36, 2.8)
def s_biblioteca():
    floor(WET()); R.seed(13)
    for side in (-1,1):
        for y in (2,5,8,11,14):
            box((side*3.2,y,3.5), (.6,.14,7), WOOD())
            for z in [.2+i*.75 for i in range(9)]:
                box((side*3.2,y+1.5,z), (.8,3,.07), WOOD()); yy=y+.15
                while yy<y+2.85:
                    w=R.uniform(.09,.2); h=R.uniform(.45,.65); c=R.choice([(.2,.03,.02),(.02,.09,.06),(.02,.03,.12),(.15,.09,.03),(.05,.02,.06)])
                    box((side*3.1,yy+w/2,z+h/2+.04), (.55,w*.93,h), mat("libro"+str(c),c,.45,bump=.5,scale=30), bev=.012)
                    box((side*2.82,yy+w/2,z+h*.7), (.008,w*.7,.035), BRASS(), bev=0); yy+=w
    for i in range(30):
        b=(R.uniform(-2,2), R.uniform(3,13), R.uniform(1.6,5.5)); rz=R.uniform(-3,3); tl=R.uniform(.25,.6)
        for d in (-1,1): box((b[0]+d*.17*math.cos(rz), b[1]+d*.17*math.sin(rz), b[2]+.06), (.34,.45,.02), PAPER(), (0,-d*tl,rz), 0)
    mateo((0,3,0), 1.2, PI); lantern((.5,2.9,.9), .5, 40)
    light((0,14,7), 2500, (.6,.72,1), .5, "SPOT", (0,7,0), 50); light((0,8,6), 120, (1,.65,.3), .3); fog(.03); dust(260,(0,8,3),(2.5,6,2.5), .01, 7)
    camera((0,-2.8,1.9), (0,9,2.6), 30)
def s_puente():
    floor(mat("agua",(.004,.012,.022),.04,bump=.18,scale=1.2,vary=0)); roots(45, 10, 9, 24)
    R.seed(21)
    for i in range(520):
        y = R.uniform(0,18); z = .6+1.2*math.sin(PI*y/20)
        envelope((R.uniform(-1.3,1.3), y, z+R.uniform(-.07,.02)), (R.uniform(-.09,.09),R.uniform(-.09,.09),R.uniform(-3,3)), R.uniform(.38,.6))
    for side in (-1.35,1.35):
        pts=[(side,y,1.6+1.2*math.sin(PI*y/20)) for y in range(0,20,2)]
        curve(pts, .04, IRON(), False)
        for x,y,z in pts: rod((x,y,z-1),(x,y,z),.06,WOOD())
    for i in range(70): envelope((R.uniform(-3,3),R.uniform(3,14),R.uniform(1.5,5)), (R.uniform(-1.3,1.3),R.uniform(-1,1),R.uniform(-3,3)), .28)
    mateo((-.3,5,1.45), 1.05, PI); jacinta((.45,5.3,1.46), 1.0, PI)
    lantern((-.75,5,2.0), .6, 90)
    R.seed(31)
    for side in (-1,1):
        for i in range(9): house(side*R.uniform(5,11), 14+i*1.8, R.uniform(1.2,2), R.uniform(2,7), tilt=R.uniform(-.1,.1))
    light((5,20,12), 5000, (.45,.62,1), .5, "SPOT", (0,8,0), 45); fog(.022, center=(0,10,5))
    camera((.2,-2.4,3), (0,9,2), 32)
def drawers_tower(y=10):
    R.seed(17); m=mat("cajon",(.11,.052,.022),.42,bump=.5,scale=4,stretch=(1,8,8))
    z=0; n=11
    while n>0:
        for j in range(n):
            x=(j-(n-1)/2)*.62; out=R.uniform(-.12,.12)
            box((x,y+out,z+.22), (.59,1.4,.42), m, bev=.035)
            box((x,y+out-.72,z+.26), (.22,.02,.11), PAPER(), bev=0); ball((x,y+out-.76,z+.12), .045, BRASS())
            if R.random()<.07: box((x,y+out-.69,z+.405), (.5,.03,.025), GLOW(18), bev=0)
        z+=.44; n-=1 if int(z/.44)%2 else 0
    return z
def s_torre():
    floor(WET()); h=drawers_tower(); roots(50, 11, 8, 18)
    lia((-.15,10,h), 1.1, sit=True)
    light((-.6,9,h+1), 45, (.8,.88,1), .15)
    mateo((-1.7,6.5,0), 1.2, PI-.2); jacinta((1.7,6.8,0), 1.15, PI+.2)
    lantern((-1.2,6.4,.9), .55, 50)
    light((0,15,13), 6000, (.5,.68,1), .3, "SPOT", (0,9,3), 36); fog(.03); dust(300,(0,9,4),(4,3,3.5), .012, 6)
    camera((0,-3,2), (0,10,3.6), 34)
def s_recuerdo():
    floor(mat("tierra",(.3,.17,.07),.9,bump=1,scale=3)); R.seed(5)
    for i in range(900):
        x,y=R.uniform(-9,9),R.uniform(.5,22)
        if abs(x)<1: continue
        curve([(x,y,0),(x+R.uniform(-.1,.1),y,R.uniform(.15,.35))], .012, mat("pasto",(.2,.2,.03),.7,vary=0))
    for x,y in ((-4.5,11),(5,14),(-7,18),(3.8,20)):
        rod((x,y,0),(x,y,3), .25, WOOD(), .12)
        for i in range(90): ball((x+R.gauss(0,.7), y+R.gauss(0,.5), 3.4+R.gauss(0,.5)), R.uniform(.15,.34), mat("hoja",(.11,.13,.02),.6,bump=1,scale=9))
    def bike(x,y):
        for dx in (-.55,.55):
            curve([(x+dx+.38*math.cos(a*PI/8),y,.4+.38*math.sin(a*PI/8)) for a in range(17)], .035, IRON(), False)
            for a in range(10): rod((x+dx,y,.4),(x+dx+.37*math.cos(a*PI/5),y,.4+.37*math.sin(a*PI/5)), .005, BRASS())
        red=mat("rojo",(.3,.015,.01),.18,.3)
        for a,b in (((-.55,.4),(-.15,.9)),((-.15,.9),(.45,.85)),((.45,.85),(.55,.4)),((-.55,.4),(0,.4)),((0,.4),(-.2,1.02)),((0,.4),(.45,.85)),((.45,.85),(.4,1.15))):
            rod((x+a[0],y,a[1]),(x+b[0],y,b[1]), .032, red)
    bike(.1,4.5)
    mateo((.0,4.62,.3), .7, -PI/2, sit=True)
    papa((-1.4,4.7,0), 1.45, PI/2)
    ball((-4,30,3.6), 1.6, GLOW(14,(1,.55,.18)))
    light((-6,20,6), 2600, (1,.6,.25), .6); light((3,-3,4), 130, (.55,.65,1), 2, "AREA", (0,4.5,1))
    fog(.018,(1,.8,.55),(0,12,3),(26,24,8)); dust(260,(0,6,1.8),(4,4,1.6), .01, 5)
    camera((.2,-2.6,1.5), (-.2,5,1.25), 40, 2)
def s_farolero():
    street(15,3.6,19); roots(25, seed=3)
    rod((0,5,0),(0,5,4.6), .08, IRON()); lantern((0,5,4.55), 1.4, 220)
    papa((-1.1,4.7,0), 1.45, .55)
    rod((-.62,4.45,.7),(-.05,4.9,4.5), .025, WOOD())
    mateo((.9,3.4,0), 1.0, PI+.45)
    fog(.03); light((-4,9,9), 1400, (.45,.62,1), .3, "SPOT", (0,5,0), 50); dust(200,(0,5,3),(2,2,2), .008, 8)
    camera((.2,-3,1.7), (-.1,6,2.4), 33)
def s_tinta():
    floor(WET()); door(9, False)
    mateo((0,6,0), 1.3, PI); lantern((.6,5.8,1), .6, 50)
    R.seed(41); ink=mat("tintaviva",(.003,.004,.015),.03,vary=0)
    for i in range(46):
        a=R.uniform(-4,4); y=R.uniform(3,8.5)
        curve([(a,y,0),(a*.8,y+R.uniform(-.5,.5),R.uniform(.5,1.6)),(a*.55,y+R.uniform(-.7,.7),R.uniform(1,3.6)),(a*.3,6+R.uniform(-.7,.7),R.uniform(.5,3))], R.uniform(.03,.11), ink)
    for i in range(70): ball((R.uniform(-3,3),R.uniform(3,8),R.uniform(.2,4)), R.uniform(.02,.09), ink)
    light((-5,2,6), 400, (.35,.55,1), 1, "AREA", (0,6,2)); light((4,8,4), 250, (.9,.4,1), 1, "AREA", (0,6,1)); fog(.03)
    camera((0,-2.4,2.2), (0,6,1.8), 34)
def s_cajon():
    floor(WET()); R.seed(23)
    m=mat("cajon",(.11,.052,.022),.42,bump=.5,scale=4,stretch=(1,8,8))
    for i in range(120):
        o=box((R.uniform(-7,7),R.uniform(5,18),R.uniform(0,10)), (.6,.9,.4), m, (R.uniform(-1,1),R.uniform(-1,1),R.uniform(-1,1)))
    for i in range(140): envelope((R.uniform(-5,5),R.uniform(2,14),R.uniform(.5,8)), (R.uniform(-2,2),R.uniform(-2,2),R.uniform(-3,3)), .25)
    box((0,4,2.4), (1.9,1.3,.1), m, (.15,.1,0))
    for dx,dy,w,d in ((-.95,0,.1,1.3),(.95,0,.1,1.3),(0,-.65,1.9,.1),(0,.65,1.9,.1)): box((dx,4+dy,2.65),(w,d,.45), m, (.15,.1,0))
    mateo((-.35,4,1.95), .9, -.15, sit=True); lia((.4,4.1,1.95), .8, .2, sit=True)
    light((0,9,11), 3000, (.55,.7,1), .3, "SPOT", (0,5,2), 45); lantern((0,7,9), 2, 500); light((-2,1,3), 70, (1,.6,.3), 1); fog(.02)
    camera((.3,-2,3.6), (0,4.5,3), 34, 2.5)
def s_amanecer():
    floor(WET()); R.seed(2)
    wall(12, mat("ladrillo",(.18,.06,.035),.8,bump=.8,scale=8))
    box((0,11.8,1.7), (1.8,.2,3.4), WOOD()); box((0,11.7,3.9), (3,.1,.7), PAPER())
    for x in (-4.5,4.5): box((x,11.75,2.8), (1.4,.1,1.8), GLOW(2,(1,.6,.3)))
    for x in (-.75,.75): rod((x,-2,.05),(x,11,.05), .06, IRON())
    for y in range(0,11): box((0,y,.0), (2.2,.3,.08), WOOD())
    mateo((-.5,4.5,0), 1.1, PI); lia((.35,4.6,0), .85, PI)
    mama((.0,9.6,0), 1.3)
    light((-12,6,3.5), 9000, (1,.52,.2), .8, target=(0,7,1), kind="SPOT", spot=55); light((3,0,6), 160, (.45,.6,1), 3, "AREA", (0,6,1))
    fog(.022,(1,.75,.55),(0,6,3),(22,16,7)); dust(150,(0,6,2),(3,4,2), .008, 4)
    camera((1.2,-2.6,2.1), (0,9,1.7), 35)
def s_cuatro():
    table(); kitchen_window()
    plate((-1.6,.7,1)); plate((1.6,.7,1), BLUE()); plate((0,-.1,1), crack=True)
    plate((0,2.15,1), mat("verde",(.015,.18,.07),.1))
    lantern((0,2.15,1.14), .8, 45); candle((-.9,1.3,1), .45); candle((.9,1.3,1), .45)
    for i in range(3): envelope((.15*i-1.9,-.4+.1*i,1.02+.022*i), (0,0,.5*i), .6)
    dust(150,(0,1.8,2),(1.6,.8,1), .006, 6)
    light((-3,-2,4), 70, (.45,.6,1), 1.5, "AREA", (0,1,1))
    camera((0,-4.3,3.9), (0,1,1.15), 43, 1.8)
def s_portada():
    floor(WET()); door(9)
    R.seed(7)
    for side in (-1,1):
        for i,(y,h) in enumerate(((3,5.5),(5.2,7),(7.4,9),(11,12),(13,9))):
            house(side*(3.6+R.uniform(0,.7)+(i>2)), y, R.uniform(1.6,2.2), h, tilt=side*R.uniform(.02,.09))
    for x,h in ((-2.6,8),(2.7,9.5)): house(x, 12, 2, h, tilt=R.uniform(-.06,.06))
    roots(50, 12.5, 7, 13)
    mateo((-.35,5,0), 1.25, PI+.1); lantern((.12,4.85,.92), .5, 60)
    for i in range(46):
        t=i/46; envelope((2.3*math.sin(t*9), 4+t*4, .5+t*6), (R.uniform(-1,1),R.uniform(-1,1),t*9), .3)
    sweeper((2.5,10.5,0), 1.5)
    light((0,11,5), 1800, (1,.62,.28), 1, "AREA", (0,0,1)); light((-7,6,13), 4500, (.3,.55,1), .4, "SPOT", (0,7,0), 45)
    fog(.022); dust(380,(0,6,4),(3,4,4), .012, 9)
    camera((0,-4.6,1.7), (0,8,4.1), 35)

def retrato(fn, fondo, **k):
    floor(WOOD()); wall(2.2, mat("fondo",fondo,.85,bump=.5,scale=7))
    fn((0,0,0), 1.0, **k)
    light((-2,-2.5,3.2), 110, (1,.82,.62), 1.5, "AREA", (0,0,1.6)); light((2.2,-1,2.2), 55, (.5,.66,1), 1, "AREA", (0,0,1.6))
    light((.8,1.2,2.9), 70, (1,.6,.3), .4); dust(40,(0,1.2,1.9),(1.1,.5,.8), .007, 5)
    camera((.25,-2.35,1.85), (0,0,1.62), 60, 2.2)
def s_ret_mateo(): retrato(mateo, (.09,.05,.02))
def s_ret_lia(): retrato(lia, (.02,.07,.11))
def s_ret_jacinta(): retrato(jacinta, (.1,.02,.02))
def s_ret_chema(): retrato(chema, (.02,.08,.04))
def s_ret_remedios(): retrato(remedios, (.11,.07,.02))
def s_ret_papa(): retrato(papa, (.02,.03,.09))

def post(path, seed=0):
    """Acabado de ilustración: pintura suave, tinta, color, brillo y papel."""
    src = Image.open(path).convert("RGB")
    L = src.convert("L")
    g1 = np.asarray(L.filter(ImageFilter.GaussianBlur(.8))).astype(np.float32)/255
    g2 = np.asarray(L.filter(ImageFilter.GaussianBlur(2.0))).astype(np.float32)/255
    ink = np.clip(((g2-g1)/(g2+.06) - .045)*7, 0, 1)                 # líneas de tinta
    ink = np.asarray(Image.fromarray((ink*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6))).astype(np.float32)/255
    im = np.asarray(src.filter(ImageFilter.MedianFilter(5))).astype(np.float32)/255
    im = im**.82                                                      # abre sombras
    l = im @ np.array([.2126,.7152,.0722], np.float32)
    n = 7; t = l*n; q = (np.floor(t) + np.clip((t-np.floor(t)-.5)*4+.5,0,1))/n   # bandas de acuarela
    im = im * ((l*.45 + q*.55 + .01)/(l+.01))[...,None]
    l = im @ np.array([.2126,.7152,.0722], np.float32)
    im = np.clip(l[...,None] + (im-l[...,None])*1.3, 0, 1)
    sh = (1-l[...,None])**2; hi = l[...,None]**2
    im = np.clip(im + sh*np.array([-.01,.015,.055]) + hi*np.array([.05,.02,-.03]), 0, 1)
    bright = Image.fromarray((np.clip((im-.74)/.26,0,1)*255).astype(np.uint8))
    for rad,k in ((6,.35),(22,.3),(60,.2)):
        g = np.asarray(bright.filter(ImageFilter.GaussianBlur(rad))).astype(np.float32)/255
        im = 1-(1-im)*(1-np.clip(g*k*1.4,0,1))
    inkc = np.array([.09,.055,.09], np.float32)
    w_ = (ink*.9)[...,None]; im = im*(1-w_) + inkc*w_
    h,w = l.shape; yy,xx = np.mgrid[0:h,0:w]
    v = 1-.3*np.clip((((xx-w/2)/(w/2))**2+((yy-h/2)/(h/2))**2)-.45,0,1)
    rng = np.random.default_rng(seed)
    paper = Image.fromarray((rng.random((h//3,w//3))*255).astype(np.uint8)).resize((w,h), Image.BICUBIC)
    paper = (np.asarray(paper).astype(np.float32)/255-.5)*.07
    im = np.clip(im*v[...,None]*(1+paper[...,None]), 0, 1)
    Image.fromarray((im*255).astype(np.uint8)).save(path.replace(".png",".jpg"), quality=88)
    os.remove(path)

def render(name, w=1080, h=864, samples=40):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
    bg = wd.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (.02,.035,.085,1)
    R.seed(1); globals()["s_"+name]()
    if name == "portada": w,h,samples = 1240,1760,96
    if name.startswith("ret_"): w,h = 700,840
    light((-5,-6,8), 650, (.72,.8,1), 5, "AREA", (0,5,1))   # relleno para que se vea el color
    sc.render.engine = "CYCLES"; c = sc.cycles; c.volume_step_rate = 2.0; c.device = "CPU"; c.samples = samples
    c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.max_bounces = 7
    c.volume_bounces = 1; c.sample_clamp_indirect = 8
    sc.render.resolution_x, sc.render.resolution_y = w,h
    sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = .55
    sc.view_settings.look = "AgX - Medium High Contrast"
    p = os.path.join(OUT, name+".png"); sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    post(p)

ALL = [k[2:] for k in list(globals()) if k.startswith("s_")]
if __name__ == "__main__":
    import time
    for n in (sys.argv[1:] or ALL):
        t=time.time(); render(n); print("LISTO", n, int(time.time()-t), flush=True)
