"""Personajes humanos realistas a partir de MakeHuman / MPFB (recursos CC0).
Recursos (no se guardan en el repositorio), en la carpeta que indique NADIESMA_MH:
  mpfb/  -> contenido de add-on-mpfb (extensions.blender.org)
  sys/   -> makehuman_system_assets_cc0.zip (files.makehumancommunity.org)"""
import bpy, gzip, json, math, os, random, re
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw
from wardrobe import Sastre, vestir

D = os.path.dirname(os.path.abspath(__file__))
MH = os.environ.get("NADIESMA_MH", os.path.join(D, "mh"))
DATA, SYS = os.path.join(MH, "mpfb", "data"), os.path.join(MH, "sys")

# ---------- lectura ----------
def read_obj(path):
    v, vt, faces, group = [], [], {}, "body"
    for l in open(path):
        p = l.split()
        if not p: continue
        if p[0] == "v": v.append(Vector(map(float, p[1:4])))
        elif p[0] == "vt": vt.append((float(p[1]), float(p[2])))
        elif p[0] == "g": group = p[1]
        elif p[0] == "f":
            c = [x.split("/") for x in p[1:]]
            faces.setdefault(group, []).append(([int(x[0])-1 for x in c], [int(x[1])-1 if len(x) > 1 and x[1] else 0 for x in c]))
    return v, vt, faces

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]
base = lambda: cached("base", lambda: read_obj(os.path.join(DATA, "3dobjs", "base.obj")))
weights = lambda: cached("w", lambda: json.load(open(os.path.join(DATA, "rigs", "standard", "weights.default.json")))["weights"])

def target(v, name, w):
    path = os.path.join(DATA, "targets", name + ".target.gz")
    if w == 0 or not os.path.exists(path): return
    for l in gzip.open(path, "rt"):
        p = l.split()
        if len(p) == 4 and p[0].isdigit(): v[int(p[0])] += Vector(map(float, p[1:])) * w

def morph(c):
    v = [p.copy() for p in base()[0]]
    g = c["sex"]
    for age, wa in c["age"].items():
        for eth, we in c["eth"].items(): target(v, f"macrodetails/{eth}-{g}-{age}", wa*we)
        fat, mus = c.get("fat", 0.0), c.get("muscle", 0.0)
        for wn, ww in (("averageweight", 1-abs(fat)), ("maxweight", max(fat, 0)), ("minweight", max(-fat, 0))):
            for mn, mw in (("averagemuscle", 1-mus), ("maxmuscle", mus)):
                target(v, f"macrodetails/universal-{g}-{age}-{mn}-{wn}", wa*ww*mw)
    for name, w in c.get("face", {}).items():
        folder, key = name.split("/")
        sign = "incr" if w > 0 else "decr"
        pre = ["l-", "r-"] if folder in ("eyes", "ears", "cheek") else [""]
        for s_ in pre: target(v, f"{folder}/{s_}{key}-{sign}", abs(w))
    return v

def centroid(v, group):
    idx = {i for f, _ in base()[2][group] for i in f}
    return sum((v[i] for i in idx), Vector()) / len(idx)

def chain(pattern):
    out = {}
    for bone, lst in weights().items():
        if re.match(pattern, bone):
            for i, w in lst: out[i] = min(1.0, out.get(i, 0) + w)
    return out

def pose(v, sit):
    """Devuelve una función que posa un punto según sus pesos por extremidad."""
    steps = []
    for side, tag, sx in (("l", "L", 1), ("r", "R", -1)):
        sh, hand = centroid(v, f"joint-{side}-shoulder"), centroid(v, f"joint-{side}-hand")
        d = hand - sh
        delta = math.atan2(abs(d.x), -d.y) - math.radians(11)
        steps.append((chain(rf"(upperarm|lowerarm|wrist|metacarpal|finger).*\.{tag}$"), sh, (-sx*delta, "Z")))
        if sit:
            hip = centroid(v, f"joint-{side}-upper-leg"); knee = centroid(v, f"joint-{side}-knee")
            R1 = Matrix.Rotation(math.radians(-86), 3, "X"); a1 = (math.radians(-86), "X")
            steps.append((chain(rf"(upperleg|lowerleg|foot|toe).*\.{tag}$"), hip, a1))
            steps.append((chain(rf"(lowerleg|foot|toe).*\.{tag}$"), hip + R1 @ (knee - hip), (math.radians(82), "X")))
    def apply(p, ws):
        for (table, piv, R), w in zip(steps, ws):
            if w > 1e-4: p = piv + Matrix.Rotation(R[0]*w, 3, R[1]) @ (p - piv)
        # estrecha los hombros: la pose original los deja muy anchos
        k = max(0.0, min(1.0, (p.y - low)/(high - low))); k = k*k*(3-2*k)
        if abs(p.x) > lim: p = Vector((math.copysign(lim + (abs(p.x)-lim)*(1 - .42*k), p.x), p.y - (abs(p.x)-lim)*.22*k, p.z))
        return p
    neck_y, hip_y = centroid(v, "joint-neck").y, centroid(v, "joint-l-upper-leg").y
    low, high = hip_y + .42*(neck_y-hip_y), hip_y + .85*(neck_y-hip_y)
    lim = .58*abs(centroid(v, "joint-l-shoulder").x)
    return apply, [t for t, _, _ in steps]

# ---------- materiales ----------
def texmat(name, img, tint=(1,1,1), rough=.6, alpha=False, strands=False):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    b.inputs["Base Color"].default_value = (*tint, 1)
    if img:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(img, check_existing=True)
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1; mix.inputs["B"].default_value = (*tint, 1)
        src = t.outputs["Color"]
        if strands:                       # conserva las hebras de la textura y permite pelo claro
            bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(src, bw.inputs["Color"])
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Max"].default_value = .25
            mr.inputs["To Min"].default_value = .45; mr.inputs["To Max"].default_value = 1.7
            nt.links.new(bw.outputs["Val"], mr.inputs["Value"]); src = mr.outputs["Result"]
        nt.links.new(src, mix.inputs["A"]); nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
        if alpha: nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    return m

def mhmat_tex(path):
    for l in open(path, errors="ignore"):
        if l.startswith("diffuseTexture"):
            return os.path.join(os.path.dirname(path), l.split(None, 1)[1].strip())

def make(name, verts, faces, uvs, m):
    used = sorted({i for f, _ in faces for i in f}); remap = {o: n for n, o in enumerate(used)}
    me = bpy.data.meshes.new(name); me.from_pydata([verts[i] for i in used], [], [[remap[i] for i in f] for f, _ in faces])
    if uvs:
        lay = me.uv_layers.new()
        k = 0
        for _, t in faces:
            for ti in t: lay.data[k].uv = uvs[ti]; k += 1
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o

# ---------- ropa, pelo, ojos (.mhclo) ----------
def read_mhclo(path):
    scales, rows, delete, mode, meta = {}, [], set(), None, {}
    for l in open(path, errors="ignore"):
        p = l.split()
        if not p or p[0].startswith("#"): continue
        if p[0] in ("x_scale", "y_scale", "z_scale"): scales["xyz".index(p[0][0])] = (int(p[1]), int(p[2]), float(p[3]))
        elif p[0] in ("obj_file", "material"): meta[p[0]] = p[1]
        elif p[0] == "verts": mode = "v"
        elif p[0] == "delete_verts": mode = "d"
        elif mode == "v" and (p[0].isdigit()):
            rows.append(((int(p[0]),), (1.0,), Vector()) if len(p) == 1 else
                        (tuple(map(int, p[:3])), tuple(map(float, p[3:6])), Vector(map(float, p[6:9]))))
        elif mode == "d":
            i = 0
            while i < len(p):
                if i+2 < len(p) and p[i+1] == "-": delete.update(range(int(p[i]), int(p[i+2])+1)); i += 3
                elif p[i].isdigit(): delete.add(int(p[i])); i += 1
                else: mode = None; break
    return scales, rows, delete, meta

def asset(rel):
    path = os.path.join(SYS, rel, os.path.basename(rel) + ".mhclo")
    return cached(path, lambda: (path, read_mhclo(path), read_obj(os.path.join(os.path.dirname(path), read_mhclo(path)[3]["obj_file"]))))

def fit(rel, v, posef, tables):
    path, (scales, rows, _, _), (_, vt, faces) = asset(rel)
    sc = Vector((1, 1, 1))
    for ax, (a, b, dist) in scales.items(): sc[ax] = abs(v[a][ax] - v[b][ax]) / dist
    out = []
    for idx, ws, off in rows:
        p = sum((v[i]*w for i, w in zip(idx, ws)), Vector()) + Vector((off.x*sc.x, off.y*sc.y, off.z*sc.z))
        lw = [max(0, min(1, sum(t.get(i, 0)*w for i, w in zip(idx, ws)))) for t in tables]
        out.append(posef(p, lw))
    return out, [f for g in faces.values() for f in g], vt

# ---------- personajes ----------
MIX = {"caucasian": .55, "asian": .3, "african": .15}
CAST = {
 "mateo": dict(sex="male", age={"child": .65, "young": .35}, eth=MIX, fat=-.35, skin="young_caucasian_male", eyes="brown", hair=("short02", (.05,.035,.03)), brows="eyebrow001",
               suit="male_casualsuit06", cloth=(.25,.45,.85), shoes="shoes01",
               face={"ears/ear-scale": .35, "nose/nose-scale-horiz": -.2, "chin/chin-prominent": .2, "eyes/eye-scale": .2, "head/head-scale-horiz": -.15}),
 "lia": dict(sex="female", age={"child": .82, "baby": .18}, eth={"caucasian": .55, "asian": .35, "african": .1}, skin="young_caucasian_female", eyes="brownlight",
             hair=("short04", (.3,.16,.09)), brows="eyebrow002", suit="female_casualsuit01", cloth=(1,.75,.15), skirt=True, shoes="shoes02", pigtails=(.28,.13,.055),
             face={"head/head-fat": .45, "eyes/eye-scale": .5, "nose/nose-scale-vert": -.3, "mouth/mouth-scale-horiz": .15, "cheek/cheek-volume": .5}),
 "jacinta": dict(sex="female", age={"child": .6, "young": .4}, eth={"caucasian": .9, "asian": .05, "african": .05}, fat=-.5, skin="young_caucasian_female", eyes="green",
                 hair=("ponytail01", (.3,.1,.035)), braid=(.33,.11,.035), brows="eyebrow003", suit="female_casualsuit02", cloth=(.3,.6,.4), skirt=True, shoes="shoes05", boots=1.3, freckles=True,
                 face={"head/head-scale-vert": .25, "nose/nose-scale-vert": .3, "chin/chin-width": -.4, "mouth/mouth-scale-horiz": -.2, "eyes/eye-height2": .2}),
 "chema": dict(sex="male", age={"child": .75, "young": .25}, eth={"caucasian": .45, "asian": .15, "african": .4}, fat=.95, skin="young_african_male", eyes="blue",
               hair=("afro01", (.16,.09,.05)), brows="eyebrow004", suit="male_casualsuit02", cloth=(.85,.12,.1), shoes="shoes04", glasses=True,
               face={"head/head-fat": .7, "nose/nose-scale-horiz": .35, "cheek/cheek-volume": .6, "mouth/mouth-scale-horiz": .25, "chin/chin-height": -.3}),
 "papa": dict(sex="male", age={"young": .55, "old": .45}, eth=MIX, muscle=.6, fat=-.1, skin="middleage_caucasian_male", eyes="brown", hair=("short04", (.07,.045,.035)),
              brows="eyebrow009", suit="male_worksuit01", cloth=(.9,.65,.35), shoes="shoes03", beard=(.045,.028,.018),
              face={"nose/nose-scale-vert": .4, "chin/chin-width": .5, "chin/chin-prominent": .3, "head/head-scale-vert": .2, "eyes/eye-bag": .4}),
 "mama": dict(sex="female", age={"young": .7, "old": .3}, eth={"caucasian": .5, "asian": .4, "african": .1}, skin="middleage_caucasian_female", eyes="brown",
              hair=("long01", (.11,.065,.045)), brows="eyebrow006", suit="female_elegantsuit01", cloth=(.6,.1,.2), skirt=True, shoes="shoes06",
              face={"cheek/cheek-volume": -.2, "nose/nose-scale-horiz": -.3, "mouth/mouth-upperlip-height": .3, "eyes/eye-bag": .3}),
 "remedios": dict(sex="female", age={"old": 1.0}, eth={"caucasian": .5, "african": .35, "asian": .15}, fat=.8, skin="old_caucasian_female", eyes="grey",
                  hair=("short01", (.85,.83,.82)), brows="eyebrow008", suit="female_elegantsuit01", cloth=(.45,.2,.55), skirt=True, shoes="shoes02", glasses=True, bun=(.55,.53,.52),
                  face={"head/head-fat": .7, "nose/nose-scale-horiz": .4, "mouth/mouth-scale-horiz": -.2, "chin/chin-height": -.4, "eyes/eye-bag": .8}),
 "gente": dict(sex="male", age={"old": 1.0}, eth={"asian": .6, "caucasian": .4}, fat=-.3, skin="old_asian_male", eyes="grey", hair=("short04", (.7,.7,.7)), brows="eyebrow010",
               suit="male_elegantsuit01", cloth=(.6,.6,.65), shoes="shoes03", face={"nose/nose-scale-vert": .5, "ears/ear-scale": .5}),
 "gente2": dict(sex="female", age={"young": 1.0}, eth={"african": .8, "caucasian": .2}, skin="young_african_female", eyes="brown", hair=("bob02", (.05,.035,.03)), brows="eyebrow005",
                suit="female_elegantsuit01", cloth=(.7,.68,.6), shoes="shoes06", face={"mouth/mouth-scale-horiz": .4}),
}

def freckled(tex, v, faces, vt):
    """Copia la piel y le pinta pecas en mejillas y nariz usando las UV."""
    eye = (centroid(v, "joint-l-eye") + centroid(v, "joint-r-eye"))/2
    d = abs(centroid(v, "joint-l-eye").x - centroid(v, "joint-r-eye").x)
    im = Image.open(tex).convert("RGB"); dr = ImageDraw.Draw(im); R = random.Random(4); W, H = im.size
    cand = [(f, t) for f, t in faces if (p := v[f[0]]).z > eye.z-.1 and eye.y-.75*d < p.y < eye.y-.3*d and abs(p.x) < .85*d]
    for _ in range(110):
        f, t = R.choice(cand); a, b = R.random(), R.random()
        if a+b > 1: a, b = 1-a, 1-b
        u = [Vector(vt[i]) for i in t]; q = u[0] + (u[1]-u[0])*a + (u[2]-u[0])*b
        x, y = q.x*W, (1-q.y)*H; r = R.uniform(.0004, .0009)*W
        dr.ellipse((x-r, y-r, x+r, y+r), fill=(150, 90, 60))
    out = os.path.join(os.environ.get("TMPDIR", MH), "pecas.png"); im.save(out); return out

def build(name, loc=(0,0,0), height=1.9, rz=0.0, sit=False, strand=None):
    """Crea el personaje mirando hacia -Y. Devuelve (vacío contenedor, altura de los ojos)."""
    c = CAST[name]; v = morph(c)
    _, vt, faces = base()
    posef, tables = pose(v, sit)
    posed = [posef(p, [t.get(i, 0) for t in tables]) for i, p in enumerate(v)]
    body = faces["body"]
    hidden = set()
    for rel in (f"clothes/{c['shoes']}",): hidden |= asset(rel)[1][2]
    skin = mhmat_tex(os.path.join(SYS, "skins", c["skin"], c["skin"] + ".mhmat"))
    if c.get("freckles"): skin = freckled(skin, v, body, vt)
    def flat(col, rough=.5, metal=0.0):
        m = texmat(f"liso{col}{rough}{metal}", None, col, rough); m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = metal; return m
    sastre = Sastre(v, posed, body, chain(r"(upperarm|lowerarm|wrist|metacarpal|finger).*"), chain(r"(wrist|metacarpal|finger).*"),
                    chain(r"(head|jaw|eye|oris|levator|orbicularis|temporalis|tongue|risorius|special)"), lambda g: centroid(v, g), sit)
    prendas = []
    def tira(pts, r, m, taper=False):
        if strand: prendas.append(strand(pts, r, m, taper))
    vestir(name, sastre, tira, flat)
    hidden |= sastre.covered
    parts = [make(name, posed, [f for f in body if not all(i in hidden for i in f[0])], vt, texmat("piel_"+name, skin, rough=.55))]
    parts += sastre.parts + prendas
    eyes_tex = os.path.join(SYS, "eyes", "materials", c["eyes"] + "_eye.png")
    pieces = [("eyes/low-poly", eyes_tex, (1,1,1), .08, True),
              (f"eyebrows/{c['brows']}", None, c["hair"][1], .7, True), ("eyelashes/eyelashes01", None, (.03,.02,.015), .6, True),
              (f"clothes/{c['shoes']}", "mat", (.45,.32,.25), .5, False),
              (f"hair/{c['hair'][0]}", "mat", c["hair"][1], .45, True)]
    for rel, tex, tint, rough, alpha in pieces:
        pv, pf, puv = fit(rel, v, posef, tables)
        if tex in ("mat", None):
            folder = os.path.join(SYS, rel)
            mm = [f for f in os.listdir(folder) if f.endswith(".mhmat")]
            tex = mhmat_tex(os.path.join(folder, mm[0])) if mm else None
        if c.get("boots") and rel.startswith("clothes/shoes"):
            mid = sum(pv, Vector())/len(pv)
            pv = [Vector((p.x*1.1 + (p.x-mid.x)*.0, p.y, p.z*c["boots"] - mid.z*(c["boots"]-1))) for p in pv]
        if rel.startswith("clothes/") and not rel.startswith("clothes/female_elegant"): tex = None   # sin logotipos
        parts.append(make(name+"_p", pv, pf, puv, texmat(f"{name}_{rel}", tex, tint, rough, alpha, rel.startswith(("hair/", "eyebrows/")))))

    le, re_ = centroid(posed, "joint-l-eye"), centroid(posed, "joint-r-eye")
    eye = (le+re_)/2; d = abs(le.x-re_.x)
    top = max(posed[i].y for f, _ in body for i in f)
    def fz(x, y):                                   # superficie frontal de la cara en (x, y)
        z = [posed[i].z for f, _ in body for i in f if abs(posed[i].x-x) < .12*d and abs(posed[i].y-y) < .12*d]
        return max(z) if z else eye.z + .2*d
    def tube(pts, r, m, taper=False):
        if strand: parts.append(strand(pts, r, m, taper))
    R = random.Random(len(name)*7)
    if c.get("glasses"):
        zf = max(fz(le.x, eye.y), fz(0, eye.y)) + .16*d
        for e in (le, re_):
            tube([Vector((e.x + .44*d*math.cos(t*math.pi/10), e.y + .36*d*math.sin(t*math.pi/10), zf)) for t in range(21)], .065*d, flat((.006,.005,.004),.3,1))
            sx = 1 if e.x > 0 else -1
            tube([Vector((e.x+sx*.44*d, e.y, zf)), Vector((e.x+sx*.72*d, e.y+.05*d, eye.z)), Vector((e.x+sx*.75*d, e.y-.15*d, eye.z-1.2*d))], .05*d, flat((.006,.005,.004),.3,1))
        tube([Vector((-.06*d, eye.y+.08*d, zf+.03*d)), Vector((.06*d, eye.y+.08*d, zf+.03*d))], .055*d, flat((.006,.005,.004),.3,1))
    if c.get("beard"):
        m = flat(c["beard"], .6)
        ids = sorted({i for f, _ in body for i in f if (p := posed[i]).y > eye.y-2.0*d and p.y < eye.y-.95*d and abs(p.x) < 1.15*d and p.z > eye.z-1.25*d
                      and not (abs(p.x) < .48*d and eye.y-1.38*d < p.y < eye.y-1.1*d)})
        for _ in range(2200):
            p = posed[R.choice(ids)] + Vector((R.uniform(-.05,.05)*d, R.uniform(-.05,.05)*d, 0))
            out = Vector((p.x*.25, -.2*d, .12*d)); tube([p, p + out*R.uniform(.5,1) + Vector((R.uniform(-.06,.06)*d, 0, 0))], .032*d, m, True)
    if c.get("pigtails"):
        hm, rib = flat(c["pigtails"], .4), flat((.5,.02,.03), .5)
        for sx in (-1, 1):
            root = Vector((sx*1.38*d, eye.y+.3*d, eye.z-.95*d))
            tube([root + Vector((-sx*.3*d, .02*d, 0)), root], .13*d, rib)
            for _ in range(130):
                a, b = R.uniform(-.3,.3)*d, R.uniform(-.3,.3)*d
                tube([root, root+Vector((sx*.55*d+a, -.35*d, b)), root+Vector((sx*.5*d+a*1.5, -R.uniform(1.4,1.9)*d, b*1.5))], .024*d, hm, True)
    if c.get("braid"):
        hm = flat(c["braid"], .4)
        way = [Vector((1.0*d, eye.y-.3*d, eye.z-1.5*d)), Vector((1.15*d, eye.y-1.6*d, eye.z-1.0*d))]
        for yk, xk in ((2.6, 1.25), (3.6, 1.05), (4.6, .95)):
            y = eye.y-yk*d; way.append(Vector((xk*d, y, fz(xk*d, y)+.3*d)))
        n = 90
        def at(u):
            i = min(int(u*(len(way)-1)), len(way)-2); return way[i].lerp(way[i+1], u*(len(way)-1)-i)
        for k3 in range(3):
            for j in range(9):
                off = Vector((R.uniform(-.05,.05)*d, 0, R.uniform(-.05,.05)*d))
                tube([at(i/n) + off + Vector((math.sin(i*.42+k3*2.094)*.2*d*(1-.5*i/n), 0, math.cos(i*.84+k3*2.094)*.1*d)) for i in range(n+1)], .045*d, hm)
        tube([at(.95)+Vector((-.2*d,0,.1*d)), at(.95)+Vector((0,0,.18*d)), at(.95)+Vector((.2*d,0,.1*d))], .09*d, flat((.5,.02,.03), .5))
    if c.get("bun"):
        hm = flat(c["bun"], .45); mid = Vector((0, top-.25*d, eye.z-2.0*d))
        for _ in range(170):
            a = [Vector((R.gauss(0,1), R.gauss(0,1), R.gauss(0,1))).normalized()*.55*d + mid for _ in range(3)]
            tube(a, .03*d, hm)

    body_ids = {i for f, _ in body for i in f}
    lo = min(posed[i].y for i in body_ids)
    k = height / ((max(p.y for i, p in enumerate(v) if i in body_ids) - min(p.y for i, p in enumerate(v) if i in body_ids)))
    T = Matrix(((k,0,0,0), (0,0,-k,0), (0,k,0,-lo*k), (0,0,0,1)))          # MakeHuman (Y arriba) -> Blender (Z arriba)
    e = bpy.data.objects.new("persona_"+name, None); bpy.context.collection.objects.link(e)
    for o in parts:
        if o.type == "MESH": o.data.transform(T)
        else:
            o.data.transform(T); o.data.bevel_depth *= k
        o.parent = e
    e.location = loc; e.rotation_euler = (0, 0, rz)
    return e, (eye.y-lo)*k
