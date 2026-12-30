"""Convierte las escenas base (raw/*.png) en dibujos a lápiz y tinta (img/*.jpg).
Uso: python sketch.py [escena ...]"""
import os, sys, glob, zlib
import numpy as np
from PIL import Image, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))

def blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255

def noise(rng, h, w, cell):
    small = Image.fromarray((rng.random((h//cell+2, w//cell+2))*255).astype(np.uint8))
    return np.asarray(small.resize((w, h), Image.BICUBIC)).astype(np.float32)/255

def hatch(xx, yy, angle, period, amount, jitter):
    """Trazos paralelos; 'amount' (0-1) controla su grosor."""
    a = np.radians(angle)
    pos = (xx*np.cos(a) + yy*np.sin(a) + jitter) / period
    dist = np.abs(pos - np.floor(pos) - .5) * period
    return np.clip(amount*period*.34 - dist + .5, 0, 1) * (amount > .02)

def sketch(src, dst):
    rng = np.random.default_rng(zlib.crc32(os.path.basename(dst).encode()))
    size = 3 if os.path.basename(dst).startswith("ret_") else 7
    L = np.asarray(Image.open(src).convert("L").filter(ImageFilter.MedianFilter(size))).astype(np.float32)/255
    h, w = L.shape
    fine = .55 if os.path.basename(dst).startswith("ret_") else 1.0     # retratos: trazo más fino
    k = w/1080*fine
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # temblor de la mano
    dx = (noise(rng,h,w,28)-.5)*5*k*fine; dy = (noise(rng,h,w,28)-.5)*5*k*fine
    ix = np.clip((xx+dx).astype(int), 0, w-1); iy = np.clip((yy+dy).astype(int), 0, h-1)
    L = L[iy, ix]
    lo, hi = np.percentile(L, .6), np.percentile(L, 99)
    t = np.clip((L-lo)/(hi-lo+1e-5), 0, 1)
    scene = fine == 1.0
    if scene:            # las escenas nocturnas se aclaran: el papel debe respirar
        med = float(np.clip(np.median(t), .03, .9))
        t = t ** float(np.clip(np.log(.51)/np.log(med), .4, 1.05))
    # tono: mitad global, mitad local, para que se lean los detalles en las sombras
    local = np.clip((.55) + (t-blur(t, 30*k))*1.2, 0, 1)
    tone = np.clip((.7*t + .3*local) if scene else (.65*t**.8 + .35*local), 0, 1)
    if scene:            # curva de contraste: negros firmes y luces limpias
        tone = np.clip(tone - .03, 0, 1)
        tone = tone + .8*(tone*tone*(3-2*tone) - tone)
    soft = blur(tone, 2.2*k)
    # contornos
    clean = blur(t, 1.1*k) if scene else t          # quita el grano de la niebla
    g1, g2 = blur(clean**.7, .7*k), blur(clean**.7, 2.0*k)
    edge = np.abs(g1-g2)/(g2+(.17 if scene else .14))
    ink = blur(np.clip((edge-.03)*10, 0, 1), .4)
    ink *= .8 + .4*noise(rng,h,w,3)
    # rasgos: lo que es más oscuro que su alrededor (ojos, cejas, boca, pliegues)
    rasgo = np.clip((blur(clean, 7*k) - clean - (.04 if scene else .035))*4.5, 0, 1)
    ink = np.maximum(ink, rasgo*.95)
    # sombreado a rayitas
    j = (noise(rng,h,w,45)-.5)*14*k + (noise(rng,h,w,6)-.5)*2*k
    broke = np.clip(noise(rng,h,w,11)*1.7, .35, 1)
    s1 = hatch(xx,yy, 45, 7.5*k, np.clip((.74-soft)*1.7,0,1), j) * broke
    s2 = hatch(xx,yy,-48, 7.0*k, np.clip((.50-soft)*2.2,0,1), j*.8) * broke
    s3 = hatch(xx,yy,  8, 5.5*k, np.clip((.30-soft)*3.0,0,1), j*.6)
    wash = np.clip(.85-soft, 0, 1)*(.3 if scene else .34)                      # aguada de grafito
    grain = noise(rng,h,w,2)
    if scene:                 # trazo más abierto para que no se empaste
        s1, s2 = s1*.8, s2*.8
    dark = 1-(1-wash)*(1-s1*(.62*(.6+.4*fine)))*(1-s2*.66)*(1-s3*.75)*(1-np.clip(ink,0,1)*.95)
    dark *= .82 + .36*grain
    # bordes del dibujo que se desvanecen en el papel
    edge_d = np.minimum(np.minimum(xx, w-1-xx), np.minimum(yy, h-1-yy))
    fade = np.clip((edge_d - 6*k - noise(rng,h,w,22)*34*k + j*1.4)/(22*k), 0, 1)
    if os.path.basename(dst).startswith("portada"):          # portada a sangre, con más contraste
        fade = 1.0
        dark = np.clip((dark - .06)*1.18, 0, 1)
    out = 1 - np.clip(dark,0,1)*fade*.93
    out *= .985 + (noise(rng,h,w,3)-.5)*.03                 # fibra del papel
    Image.fromarray((np.clip(out,0,1)*255).astype(np.uint8)).save(dst, quality=86)

if __name__ == "__main__":
    os.makedirs(os.path.join(D,"img"), exist_ok=True)
    names = sys.argv[1:] or [os.path.basename(p)[:-4] for p in glob.glob(os.path.join(D,"raw","*.png"))]
    for n in names:
        sketch(os.path.join(D,"raw",n+".png"), os.path.join(D,"img",n+".jpg")); print("dibujo", n)
