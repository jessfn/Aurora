"""Monta el tráiler vertical de Nadiesma (1080x1920, 30 fps) con música original.
Uso: python montar.py CARPETA_ESCENAS salida.mp4   (CARPETA_ESCENAS = salida de vertical.py + fuentes .ttf)"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as nd
from scipy.io import wavfile
from scipy.signal import fftconvolve, butter, sosfilt
from luz import luz, W, H

D = os.path.dirname(os.path.abspath(__file__)); IN = sys.argv[1]; SAL = sys.argv[2]
FPS = 30; DUR = 45.0
FIN, SOPLO = 34.6, 8.55                   # entrada de la tarjeta final y soplido de velas
rng = np.random.default_rng(7)

def fuente(n, s): return ImageFont.truetype(os.path.join(IN, n+".ttf"), s)
def escena(n): return Image.fromarray((luz(f"{IN}/img/portada_{n}.jpg", f"{IN}/raw/{n}.png")*255).astype(np.uint8))
def suave(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)

# ---------- textos (con halo suave, sin recuadros) ----------
def capa(lineas):
    """lineas: (texto, fuente, tamaño, centro_y, espaciado)"""
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    for t, f, s, y, esp in lineas:
        ft = fuente(f, s)
        while sum(ft.getlength(c) for c in t) + esp*(len(t)-1) > W-90: s -= 2; ft = fuente(f, s)
        ancho = ft.getlength(t) if not esp else sum(ft.getlength(c) for c in t) + esp*(len(t)-1)
        x = (W-ancho)/2
        if not esp: d.text((x, y), t, font=ft, fill=255, anchor="lm")
        else:
            for c in t: d.text((x, y), c, font=ft, fill=255, anchor="lm"); x += ft.getlength(c)+esp
    halo = np.asarray(im.filter(ImageFilter.GaussianBlur(16)), np.float32)/255
    return np.asarray(im, np.float32)/255, np.clip(halo*2.2, 0, .85)

def frase(a, b=None, y=1390, s=68):
    l = [(a, "almendra400", s, y, 0)]
    if b: l.append((b, "almendra", s+6, y+100, 0))
    return capa(l)

# (inicio, fin, capa)
TEXTOS = [
    (0.5, 3.6, capa([("¿Qué harías si el mundo", "almendra400", 70, 880, 0), ("olvidara a quien amas?", "almendra", 82, 990, 0)])),
    (4.3, 6.4, frase("El día que cumplí trece años,", y=1480)),
    (6.5, 8.7, frase("mi mamá puso", "tres platos en la mesa.", y=1480)),
    (10.0, 12.0, frase("Soplé las velas.", "Mi hermana desapareció.")),
    (12.2, 14.0, frase("Y nadie la recuerda.", y=1440, s=76)),
    (14.7, 17.8, frase("Solo queda", "una puerta.")),
    (18.7, 22.6, frase("La ciudad de todo", "lo que fue olvidado.")),
    (23.2, 26.6, frase("Donde cada paso", "se paga con un recuerdo.")),
    (27.2, 30.5, frase("Y lo que nadie reclama…", "alguien lo barre.")),
    (30.9, 32.5, capa([("TRES AMANECERES", "almendra", 84, 1400, 6)])),
    (32.7, 34.3, capa([("UNA SOLA OPORTUNIDAD", "almendra", 70, 1400, 4)])),
]
# (inicio, fin, escena, zoom inicial, zoom final, foco x, foco y)
PLANOS = [
    (3.6, 8.8, "platos", 1.00, 1.22, .50, .50),
    (9.6, 14.2, "fotos", 1.04, 1.30, .52, .46),
    (14.2, 18.2, "puerta", 1.00, 1.24, .50, .52),
    (18.2, 22.9, "ciudad", 1.22, 1.00, .50, .45),
    (22.9, 26.9, "biblioteca", 1.00, 1.20, .50, .45),
    (26.9, 30.7, "barrendero", 1.02, 1.26, .50, .42),
    (30.7, 32.6, "torre", 1.20, 1.06, .50, .40),
    (32.6, 34.6, "farolero", 1.02, 1.18, .50, .45),
]
def clip(n):
    """Cuadros de la toma animada (animar.py), si existe."""
    ruta = os.path.join(IN, f"anim_{n}.mp4")
    if not os.path.exists(ruta): return None
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, H, W)

ANIM = {p[2]: clip(p[2]) for p in PLANOS}
ESC = {p[2]: escena(p[2]) for p in PLANOS if ANIM[p[2]] is None}

def mover(im, z, fx, fy):
    cw, ch = W/z, H/z
    x0, y0 = (W-cw)*fx, (H-ch)*fy
    return np.asarray(im.transform((W, H), Image.AFFINE, (1/z, 0, x0, 0, 1/z, y0), Image.BICUBIC), np.float32)/255

# ---------- tarjeta final, como la portada del libro ----------
def final():
    base = np.asarray(Image.open(f"{IN}/img/portada_cubierta.jpg").convert("L"), np.float32)/255
    base = np.clip(base*1.04-.04, 0, 1)
    y = np.linspace(0, 1, H)[:, None]
    a = np.interp(y, [0, .36, .52, 1], [.97, .92, 0, 0]); base = base*(1-a) + (157/255)*a
    b = np.interp(y, [0, .60, .76, 1], [0, 0, .80, .96]); base = base*(1-b) + (17/255)*b
    logo = Image.open(os.path.join(D, "..", "libro1", "img", "logo.png")).convert("RGBA")
    lw = 930; logo = logo.resize((lw, int(logo.height*lw/logo.width)), Image.LANCZOS)
    im = Image.fromarray((base*255).astype(np.uint8)).convert("RGBA")
    im.alpha_composite(logo, ((W-lw)//2, 250))
    return im.convert("L")
FINAL = final()
CRED = [(35.8, capa([("ESCRITO POR", "almendra400", 34, 1360, 12)])),
        (36.2, capa([("JESS", "almendra", 130, 1470, 24)])),
        (36.8, capa([("Jesus Rios Gomez", "firma", 82, 1590, 0)])),
        (38.6, capa([("PRÓXIMAMENTE", "almendra", 56, 1735, 16)]))]

# ---------- polvo dorado ----------
def chispa(r):
    g = np.arange(-3*r, 3*r+1); X, Y = np.meshgrid(g, g); return np.exp(-(X*X+Y*Y)/(r*r*.9)).astype(np.float32)
SPR = [chispa(r) for r in (2, 3, 5, 9)]
P = [(rng.uniform(0, W), rng.uniform(0, H), rng.integers(0, 4), rng.uniform(-9, 9), rng.uniform(-38, -8), rng.uniform(0, 6.3)) for _ in range(130)]
def polvo(t, fuerza):
    c = np.zeros((H, W), np.float32)
    for x, y, k, vx, vy, f in P:
        s = SPR[k]; n = s.shape[0]
        px = int((x+vx*t+14*np.sin(t*.7+f)) % (W-n)); py = int((y+vy*t) % (H-n))
        c[py:py+n, px:px+n] += s*(.28 if k == 3 else .7)*(.55+.45*np.sin(t*2.3+f))
    return c*fuerza
ORO = np.array([1.0, .70, .32], np.float32)
TINTE = np.array([1.015, .99, .95], np.float32)          # virado cálido muy ligero
GRANO = [nd.gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), .7)*.035 for _ in range(6)]
Y = np.arange(H, dtype=np.float32)[:, None]
BAJO = 1 - .62*np.exp(-((Y-1440)/230)**2)                # penumbra suave donde va el texto

def cuadro(t, i):
    img = np.zeros((H, W), np.float32)
    for a, b, n, z0, z1, fx, fy in PLANOS:
        if a <= t < b:
            u = (t-a)/(b-a)
            f = suave((t-a)/.45)*suave((b-t)/.35)
            c = ANIM[n]
            if c is None:
                img = mover(ESC[n], z0+(z1-z0)*(u*.7+.3*suave(u)), fx, fy)*f
                img *= 1 + .05*np.sin(t*13)*np.sin(t*7.3) # parpadeo de vela
            else:                                          # ya trae movimiento de cámara en 3D
                img = c[min(int((t-a)*FPS), len(c)-1)].astype(np.float32)/255*f
            if any(x <= t <= y for x, y, _ in TEXTOS): img = img*BAJO
    if SOPLO <= t < SOPLO+.75:                                    # las velas se apagan: destello y oscuridad
        img += np.exp(-(t-SOPLO)*9)*.9
    if t >= FIN:
        u = (t-FIN)/(DUR-FIN)
        img = mover(FINAL, 1.05-.05*suave(min(1, u*1.6)), .5, .35)*suave((t-FIN)/1.1)*suave((DUR-t)/1.0)
        if t < FIN+1: img += np.exp(-(t-FIN)*4)*.55*suave((t-FIN)/.08)
    capas = [(x, y, c) for x, y, c in TEXTOS if x <= t <= y]
    capas += [(x, DUR-.4, c) for x, c in CRED if x <= t]
    rgb = np.clip(img, 0, 1)[..., None]*TINTE
    p = polvo(t, .75 if t < FIN else .45)*suave((DUR-t)/1.0)
    rgb = 1-(1-rgb)*(1-np.clip(p, 0, 1)[..., None]*ORO)
    for x, y, (m, h) in capas:
        al = suave((t-x)/.5)*suave((y-t)/.4)
        sube = int(round(18*(1-suave((t-x)/1.0))))
        m2, h2 = np.roll(m, sube, 0), np.roll(h, sube, 0)
        rgb = rgb*(1-h2[..., None]*al)
        rgb = rgb*(1-m2[..., None]*al) + np.array([.97, .95, .90], np.float32)*m2[..., None]*al
    rgb = rgb + GRANO[i % 6][..., None]*suave((DUR-t)/1.0)*suave(t/.3)
    return (np.clip(rgb, 0, 1)*255).astype(np.uint8)

# ---------- música y efectos originales ----------
SR = 44100
def musica():
    n = int(SR*DUR); T = np.arange(n)/SR
    L = np.zeros(n); R = np.zeros(n)
    def pon(x, t0, g=1.0, pan=0.0):
        i = int(t0*SR); x = x[:n-i]*g
        L[i:i+len(x)] += x*min(1, 1-pan); R[i:i+len(x)] += x*min(1, 1+pan)
    def env(d, atk, rel):
        t = np.arange(int(d*SR))/SR; return t, np.minimum(1, t/atk)*np.minimum(1, (d-t)/rel)
    def filtro(x, fc, tipo="low"): return sosfilt(butter(2, fc, tipo, fs=SR, output="sos"), x)
    hz = lambda m: 440*2**((m-69)/12)
    # cuerdas de fondo: acordes que cambian con la historia
    for t0, d, notas, g in ((0, 9.2, (38, 45, 50), .5), (9.4, 9, (34, 41, 50), .6), (18.2, 8.8, (38, 45, 53, 57), .75),
                            (26.8, 4.2, (31, 43, 50, 55), .85), (30.7, 4.0, (33, 45, 52, 57, 61), 1.0), (34.6, 10.4, (38, 50, 57, 62, 65), 1.0)):
        t, e = env(d, 1.6 if t0 != 34.6 else .05, 1.8 if t0 != 34.6 else 4)
        for k, m in enumerate(notas):
            x = sum(2*((t*hz(m)*det + rng.random()) % 1)-1 for det in (.996, 1.0, 1.0045))/3
            pon(filtro(x, 520 if m < 50 else 1100)*e, t0, g*.11, (-1)**k*.35)
    # cajita de música (melodía propia en re menor)
    def nota(m, d=2.2):
        t = np.arange(int(d*SR))/SR; f = hz(m)
        return (np.sin(2*np.pi*f*t)+.45*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*5)+.2*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*9))*np.exp(-t*2.3)*np.minimum(1, t/.004)
    motivo = (74, 81, 77, 76, 74, 69, 72, 74)
    for t0, paso, g in ((0.6, .62, .16), (5.8, .55, .12), (10.0, .9, .13), (18.6, .52, .12), (23.0, .52, .12), (36.0, .66, .17)):
        for k, m in enumerate(motivo[:6 if t0 == 5.8 else 8]):
            if t0+k*paso < DUR-1.5: pon(nota(m), t0+k*paso, g, .3 if k % 2 else -.3)
    # golpes de cine en cada corte
    def golpe(d=2.6):
        t = np.arange(int(d*SR))/SR; f = 38+60*np.exp(-t*14)
        return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*2.0) + filtro(rng.standard_normal(len(t)), 300)*np.exp(-t*9)*1.6
    for t0, g in ((3.6, .45), (9.6, .5), (14.2, .5), (18.2, .75), (22.9, .55), (26.9, .7), (30.8, .8), (32.6, .85), (34.6, 1.0)):
        pon(golpe(), t0, g*.55)
    for t0 in (10.4, 11.4, 12.4, 13.4, 27.4, 28.4, 29.4, 31.3, 31.8, 33.1, 33.6, 34.05):   # latidos
        pon(golpe(.5), t0, .16); pon(golpe(.4), t0+.22, .10)
    # soplido de las velas y subidas de tensión
    t = np.arange(int(1.1*SR))/SR
    pon(filtro(rng.standard_normal(len(t)), [300, 2600], "band")*np.exp(-((t-.28)/.2)**2), 8.25, .55)
    for t0, d in ((16.4, 1.8), (32.2, 2.4)):
        t = np.arange(int(d*SR))/SR
        pon((filtro(rng.standard_normal(len(t)), 1800, "high")*.5 + .4*np.sin(2*np.pi*np.cumsum(180+500*(t/d)**2)/SR))*(t/d)**3, t0, .22)
    # reverberación
    ir_t = np.arange(int(2.4*SR))/SR
    out = []
    for c in (L, R):
        ir = filtro(rng.standard_normal(len(ir_t)), 4500)*np.exp(-ir_t*2.3); ir /= np.sqrt((ir**2).sum())
        out.append(c + .32*fftconvolve(c, ir)[:n])
    s = np.stack(out, 1)
    s *= (np.minimum(1, T/.6)*np.minimum(1, (DUR-T)/1.6))[:, None]
    s = np.tanh(s/np.percentile(np.abs(s), 99.6)*1.1)*.89
    wavfile.write(os.path.join(IN, "musica.wav"), SR, (s*32767).astype(np.int16))

if __name__ == "__main__":
    if len(sys.argv) > 3:                                   # vista de cuadros sueltos
        for s in sys.argv[3:]:
            Image.fromarray(cuadro(float(s), 0)).save(os.path.join(IN, f"q_{s}.jpg"))
        sys.exit()
    musica()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", os.path.join(IN, "musica.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-maxrate", "5M", "-bufsize", "10M",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", SAL], stdin=subprocess.PIPE)
    for i in range(int(DUR*FPS)):
        p.stdin.write(cuadro(i/FPS, i).tobytes())
    p.stdin.close(); sys.exit(p.wait())
