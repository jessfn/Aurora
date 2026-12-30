"""Vestuario propio de cada personaje, confeccionado sobre su cuerpo."""
import bpy, math, random
from mathutils import Vector

def fabric(name, color, kind="liso", second=None, freq=1.0):
    """Tela PBR con estampado. Coordenadas en unidades del modelo (decímetros, Y arriba)."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .88
    tc = nt.nodes.new("ShaderNodeUVMap"); tc.uv_map = "modelo"
    z = nt.nodes.new("ShaderNodeAttribute"); z.attribute_name = "rest"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(z.outputs["Vector"], sep.inputs[0])
    def math_(op, a, b_=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b_)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    X, Y = sep.outputs["X"], sep.outputs["Y"]
    wave = lambda s, f: math_("SINE", math_("MULTIPLY", s, f*freq))
    fac = None
    if kind == "banda":      # freq indica la altura de la franja
        dy = math_("ABSOLUTE", math_("SUBTRACT", Y, freq))
        fac = math_("LESS_THAN", math_("PINGPONG", math_("SUBTRACT", dy, .14), .2), .08)
        fac = math_("MULTIPLY", fac, math_("LESS_THAN", dy, .45))
    if kind == "franjas": fac = math_("GREATER_THAN", wave(Y, 7), .45)
    if kind == "zigzag":
        tri = math_("PINGPONG", math_("MULTIPLY", X, 1.0), .35)
        fac = math_("GREATER_THAN", wave(math_("ADD", Y, tri), 6), .35)
    if kind == "cuadros":
        fac = math_("MULTIPLY", math_("ADD", math_("GREATER_THAN", wave(X, 9), .55), math_("GREATER_THAN", wave(Y, 9), .55)), .5)
    if kind == "lunares":
        fac = math_("GREATER_THAN", math_("MULTIPLY", wave(X, 11), wave(Y, 11)), .6)
    if kind == "rayas": fac = math_("GREATER_THAN", wave(X, 16), .75)
    if fac is not None and second:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*color, 1); mix.inputs["B"].default_value = (*second, 1)
        nt.links.new(fac, mix.inputs["Factor"]); nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*color, 1)
    no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 9; no.inputs["Detail"].default_value = 6
    nt.links.new(z.outputs["Vector"], no.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .5; bp.inputs["Distance"].default_value = .004
    nt.links.new(no.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

class Sastre:
    def __init__(self, v, posed, faces, arm_w, hand_w, head_w, joint, sit):
        self.v, self.posed, self.faces, self.sit = v, posed, faces, sit
        self.arm, self.hand, self.head = arm_w, hand_w, head_w
        sh, hd = joint("joint-l-shoulder"), joint("joint-l-hand"); self.sh, self.hd = sh, hd
        self.neck = joint("joint-neck").y
        self.hip = joint("joint-l-upper-leg").y
        self.knee = joint("joint-l-knee").y
        self.ankle = joint("joint-l-ankle").y
        self.waist = self.hip + .27*(self.neck-self.hip)
        self.chest = self.hip + .68*(self.neck-self.hip)
        nrm = [Vector() for _ in posed]; nb = [set() for _ in posed]
        for f, _ in faces:
            p = [posed[i] for i in f]; n = (p[2]-p[0]).cross(p[-1]-p[1]).normalized()
            for k, i in enumerate(f):
                nrm[i] += n; nb[i].add(f[k-1]); nb[i].add(f[(k+1) % len(f)])
        self.n = [x.normalized() for x in nrm]; self.nb = nb
        self.parts, self.covered = [], set()

    def t_arm(self, i):
        """Posición a lo largo del brazo: 0 en el hombro, 1 en la mano."""
        p = self.v[i]; a = Vector((abs(p.x), p.y, p.z)); d = self.hd - self.sh
        return (a - self.sh).dot(d) / d.length_squared

    def _obj(self, name, verts, faces, rest, m):
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
        at = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
        for k, p in enumerate(rest): at.data[k].vector = p
        for p in me.polygons: p.use_smooth = True
        me.materials.append(m)
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        so = o.modifiers.new("grosor", "SOLIDIFY"); so.thickness = .02; so.offset = 1
        sub = o.modifiers.new("suave", "SUBSURF"); sub.levels = sub.render_levels = 1
        self.parts.append(o); return o

    def shell(self, name, keep, off, m, hide=True, smooth=5):
        """Prenda pegada al cuerpo: caras elegidas por 'keep', separadas 'off' de la piel."""
        fs = [f for f, _ in self.faces if all(keep(i) for i in f)]
        ids = sorted({i for f in fs for i in f})
        pos = {i: self.posed[i] + self.n[i]*off for i in ids}
        for _ in range(smooth):
            new = {}
            for i in ids:
                around = [pos[j] for j in self.nb[i] if j in pos]
                q = pos[i].lerp(sum(around, Vector())/len(around), .5) if around else pos[i]
                gap = (q - self.posed[i]).dot(self.n[i])
                new[i] = q + self.n[i]*max(0, off*.85 - gap)
            pos = new
        rm = {o: k for k, o in enumerate(ids)}
        o = self._obj(name, [pos[i] for i in ids], [[rm[i] for i in f] for f in fs], [self.v[i] for i in ids], m)
        if hide:       # oculta la piel que queda bien tapada (no la del borde)
            inner = {i for i in ids if all(j in pos for j in self.nb[i])}
            self.covered |= inner
        return o

    def top(self, m, off=.13, sleeve=.95, bottom=None, neck=0.0, m_name="torso"):
        lim = self.waist - .35 if bottom is None else bottom
        def keep(i):
            if self.head.get(i, 0) > .35 or self.hand.get(i, 0) > .5: return False
            if self.arm.get(i, 0) > .5: return self.t_arm(i) < sleeve
            return lim < self.v[i].y < self.neck + neck
        return self.shell(m_name, keep, off, m, smooth=16)

    def trousers(self, m, off=.05, low=None):
        lo = self.ankle + .25 if low is None else low
        return self.shell("pantalon", lambda i: self.arm.get(i, 0) < .3 and self.hand.get(i, 0) < .3 and lo < self.v[i].y < self.waist, off, m)

    def radii(self, y, band=.25):
        pts = [self.posed[i] for f, _ in self.faces for i in f if abs(self.v[i].y - y) < band and self.arm.get(i, 0) < .3 and self.hand.get(i, 0) < .3]
        if not pts: return 1.0, .8, 0.0
        zs = [p.z for p in pts]
        return max(abs(p.x) for p in pts), (max(zs)-min(zs))/2, (max(zs)+min(zs))/2

    def skirt(self, m, hem, flare=1.0, pleats=16, depth=.1):
        if self.sit:
            return self.shell("falda", lambda i: self.arm.get(i, 0) < .3 and self.hand.get(i, 0) < .3 and max(hem, self.knee-.1) < self.v[i].y < self.waist+.1, .28, m)
        rows, n = 22, 96
        top = self.waist + .1; rx0, rz0, cz0 = self.radii(top); hx = self.radii(self.hip)[0]
        verts, faces = [], []
        px, pz = rx0, rz0
        for r in range(rows+1):
            t = r/rows; y = top + (hem-top)*t
            bx, bz, cz = self.radii(y)
            rx = max(px, bx + .1, rx0 + (hx-rx0 + flare)*t**.8); rz = max(pz, bz + .1, rz0 + flare*.7*t**.9)
            px, pz = rx, rz
            for k in range(n):
                a = 2*math.pi*k/n; f = 1 + depth*math.sin(a*pleats + 1.3*math.sin(a*3))*min(1, t*1.4)
                verts.append(Vector((math.cos(a)*(rx+.1)*f, y + .06*math.sin(a*pleats*.5)*t, cz0*(1-t)+cz*t + math.sin(a)*(rz+.1)*f)))
        for r in range(rows):
            for k in range(n):
                a, b = r*n+k, r*n+(k+1) % n
                faces.append((a, a+n, b+n, b))
        self.covered |= {i for f, _ in self.faces for i in f if self.knee+.5 < self.v[i].y < self.waist and self.arm.get(i, 0) < .3}
        return self._obj("falda", verts, faces, verts, m)

    def band(self, name, y, m, width=.22, off=.2):
        return self.shell(name, lambda i: self.arm.get(i, 0) < .3 and abs(self.v[i].y - y) < width and self.head.get(i, 0) < .35, off, m, hide=False, smooth=2)

    def cuffs(self, m, t, off=.22, width=.045):
        return self.shell("puno", lambda i: self.arm.get(i, 0) > .5 and self.hand.get(i, 0) < .6 and abs(self.t_arm(i)-t) < width, off, m, hide=False, smooth=1)

    def front(self, x, y, off):
        best = [self.posed[i].z for f, _ in self.faces for i in f if abs(self.posed[i].x-x) < .2 and abs(self.posed[i].y-y) < .2 and self.arm.get(i, 0) < .4]
        return Vector((x, y, (max(best) if best else 1.0) + off))

    def panel(self, name, y0, y1, w0, w1, m, off):
        """Pieza plana que cae por delante (delantal, bolsa)."""
        nx, ny = 12, 20; verts = []; z = 0
        for j in range(ny, -1, -1):          # de arriba hacia abajo, sin meterse en el cuerpo
            t = j/ny; y = y0 + (y1-y0)*t; w = w0 + (w1-w0)*t
            zc = max(self.front(x, y, off).z for x in (-w*.6, -w*.3, 0, w*.3, w*.6))
            z = zc if j == ny else max(zc, z*.5 + zc*.5)
            verts += [Vector((-w + 2*w*i/nx, y, z - .25*abs(2*i/nx-1)**3)) for i in range(nx+1)]
        faces = [(j*(nx+1)+i, (j+1)*(nx+1)+i, (j+1)*(nx+1)+i+1, j*(nx+1)+i+1) for j in range(ny) for i in range(nx)]
        return self._obj(name, verts, faces, verts, m)

    def shawl(self, m, strand, fringe, gold, off=.2):
        """Chal tejido: cae de los hombros, se abre en V, se prende al pecho y termina en pico atrás."""
        n, rows = 120, 28
        pts = [self.posed[i] for f, _ in self.faces for i in f if self.head.get(i, 0) < .35 and self.hand.get(i, 0) < .3]
        for o in self.parts: pts += [v.co for v in o.data.vertices]
        top, pin = self.neck - .12, self.chest - .25
        cz = sum(p.z for p in pts if abs(p.y - self.chest) < .3) / max(1, sum(abs(p.y - self.chest) < .3 for p in pts))
        def bottom(a):                    # a = 0 al frente, pi atrás
            d = abs(math.atan2(math.sin(a), math.cos(a)))
            front = max(0, 1 - abs(d - .25)/.55); back = max(0, 1 - (math.pi - d)/1.3)
            return self.chest - .85 - 1.15*front - 1.5*back
        def radius(y, a):
            best = .0
            for p in pts:
                if abs(p.y - y) < .2:
                    x, z = p.x, p.z - cz; r = math.hypot(x, z)
                    if r > best and math.cos(math.atan2(x, z) - a) > .985: best = r
            return best
        angs = [2*math.pi*k/n for k in range(n)]
        low = [bottom(a) for a in angs]
        grid = []
        for j in range(rows+1):
            t = j/rows
            ys = [top - .1*math.cos(a)*(1-t) + (low[k]-top)*t for k, a in enumerate(angs)]
            rad = [radius(ys[k], a) for k, a in enumerate(angs)]
            for _ in range(5): rad = [max(rad[k], (rad[k-2]+rad[k-1]+rad[k]+rad[(k+1)%n]+rad[(k+2)%n])/5) for k in range(n)]
            if grid: rad = [max(rad[k], grid[-1][1][k]*.965) for k in range(n)]
            grid.append((ys, rad))
        verts = []
        for j, (ys, rad) in enumerate(grid):
            t = j/rows
            for k, a in enumerate(angs):
                r = rad[k] + off + .09*math.sin(a*19 + 2*math.sin(a*4))*t
                verts.append(Vector((math.sin(a)*r, ys[k], cz + math.cos(a)*r)))
        faces = []
        for j in range(rows):
            for k in range(n):
                q = (j*n+k, (j+1)*n+k, (j+1)*n+(k+1)%n, j*n+(k+1)%n)
                c = sum((verts[i] for i in q), Vector())/4
                ang = abs(math.atan2(c.x, c.z - cz))
                gap = .62*max(0, (c.y - pin)/(top - pin)) if c.y > pin else .2*min(1, (pin - c.y)/1.2)
                if c.z > cz and ang < gap: continue
                faces.append(q)
        self._obj("chal", verts, faces, verts, m)
        for k in range(n):                    # flecos en la orilla
            p = verts[rows*n+k]; R = random.Random(k)
            strand([p, p + Vector((R.uniform(-.05,.05), -R.uniform(.4,.65), R.uniform(-.02,.05)))], .032, fringe)
        j = min(range(rows+1), key=lambda j: abs(grid[j][0][0] - pin))
        self.disc(verts[j*n] + Vector((0, 0, .22)), .24, gold, .14)

    def disc(self, at, r, m, depth=.08):
        n = 16
        v = [at + Vector((math.cos(2*math.pi*k/n)*r, math.sin(2*math.pi*k/n)*r, 0)) for k in range(n)]
        v += [p + Vector((0, 0, depth)) for p in v]
        f = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)] + [tuple(range(n, 2*n))]
        me = bpy.data.meshes.new("boton"); me.from_pydata(v, [], f); me.materials.append(m)
        o = bpy.data.objects.new("boton", me); bpy.context.collection.objects.link(o); self.parts.append(o)

def vestir(name, S, strand, flat):
    """Devuelve las prendas del personaje. Cada quien viste como en la historia."""
    R = random.Random(len(name)*13)
    F = lambda key, col, kind="liso", second=None, freq=1.0: fabric(f"{name}_{key}", col, kind, second, freq)
    hem_knee = S.knee - .15
    def collar(m, y=None, w=.12, off=.15): S.band("cuello", (S.neck if y is None else y) - .08, m, min(w, .16), min(off, .23))
    def buttons(m, n, y0, y1, off):
        for k in range(n): S.disc(S.front(0, y0 + (y1-y0)*k/max(1, n-1), off), .09, m)
    if name == "mateo":          # suéter azul tejido con franja, pantalón de mezclilla
        knit = fabric(f"{name}_sueter", (.04,.14,.45), "banda", (.75,.73,.65), S.chest)
        S.trousers(F("jeans", (.025,.04,.09)))
        S.top(knit, .12, .93, bottom=S.waist-.75, neck=-.1)
        collar(F("resorte", (.02,.05,.2)), off=.16)
    elif name == "lia":          # vestido amarillo de lunares con cuello blanco
        d = F("vestido", (.9,.62,.05), "lunares", (.98,.95,.8))
        S.top(d, .08, .3, bottom=S.waist-.5); S.skirt(d, hem_knee, 1.1, 14, .11)
        collar(F("cuello", (.9,.9,.88)), off=.2); S.band("cinto", S.waist+.05, F("cinto", (.4,.02,.03)), .13, .15)
    elif name == "jacinta":      # vestido antiguo, remendado y largo
        d = F("vestido", (.025,.14,.075), "rayas", (.05,.22,.12))
        S.top(d, .08, .93, bottom=S.waist-.5); S.skirt(d, S.knee-1.3, 1.3, 20, .09)
        collar(F("cuello", (.82,.78,.66)), S.neck-.05, .3, .22)
        buttons(F("boton", (.75,.68,.45)), 6, S.waist+.3, S.neck-.7, .2)
        patch = F("parche", (.3,.2,.1), "cuadros", (.08,.05,.02), 1.6)
        S.shell("remiendo", lambda i: S.arm.get(i,0) > .5 and .46 < S.t_arm(i) < .6 and S.v[i].z < 0, .2, patch, hide=False, smooth=1)
        S.band("cinto", S.waist+.05, F("cinto", (.1,.05,.02)), .11, .28)
    elif name == "chema":        # suéter rojo de la abuela, una talla más grande
        knit = F("sueter", (.5,.025,.02), "zigzag", (.82,.62,.4))
        S.trousers(F("pana", (.07,.05,.025), "rayas", (.11,.08,.04)), .08)
        S.top(knit, .19, .95, bottom=S.waist-.9, neck=-.05)
        collar(F("resorte", (.25,.01,.01)), off=.26)
    elif name == "papa":         # camisa ocre de cuadros arremangada y delantal de carpintero
        cam = F("camisa", (.48,.27,.07), "cuadros", (.16,.08,.02))
        S.trousers(F("jeans", (.04,.07,.15)), .06)
        S.top(cam, .1, .58, bottom=S.waist-.3)

        collar(F("cuello", (.55,.33,.1)), off=.25)
        buttons(F("boton", (.1,.06,.03)), 4, S.chest-.5, S.neck-.6, .25)
        apron = F("delantal", (.11,.055,.022))
        S.panel("delantal", S.knee+.2, S.chest, 1.25, .85, apron, .22)
        S.panel("bolsa", S.hip-.5, S.waist-.35, .8, .8, F("bolsa", (.2,.11,.05)), .3)
        S.band("amarre", S.waist, apron, .14, .33)
    elif name == "mama":         # vestido color vino, largo, con cinturón
        d = F("vestido", (.16,.008,.035))
        S.top(d, .08, .55, bottom=S.waist-.5); S.skirt(d, S.knee-1.4, 1.0, 12, .07)
        S.band("cinto", S.waist+.1, F("cinto", (.6,.45,.2)), .14, .27)
        collar(F("cuello", (.55,.12,.16)), off=.18)
    elif name == "remedios":     # blusa, falda larga y chal morado con flecos
        S.top(F("blusa", (.7,.66,.55), "lunares", (.2,.12,.22), 1.4), .08, .85, bottom=S.waist-.6)
        S.skirt(F("falda", (.06,.035,.08), "cuadros", (.12,.06,.15), .8), S.ankle+.9, 1.2, 22, .07)
        S.shawl(F("chal", (.17,.035,.25), "zigzag", (.36,.17,.45), 1.5), strand, flat((.25,.06,.34), .9), flat((.7,.5,.15), .25, 1))
    else:                        # gente de Nadiesma: abrigo y ropa gris de otra época
        coat = F("abrigo", (.16,.16,.18), "rayas", (.24,.24,.26), .7)
        S.trousers(F("pant", (.06,.06,.07)))
        S.top(coat, .15, .95, bottom=S.knee+.6, neck=-.05)
        collar(F("cuello", (.09,.09,.1)), off=.36); buttons(flat((.6,.55,.4), .3, 1), 5, S.waist-.5, S.neck-.7, .36)
    return S.parts
