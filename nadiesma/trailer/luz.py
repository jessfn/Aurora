"""Luz de cine: une el dibujo a tinta con la iluminación de la escena original."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
W, H = 1080, 1920
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIN = np.clip(1.12 - (((xx-W/2)/(W*.78))**2 + ((yy-H/2)/(H*.66))**2)*.85, .12, 1)

def luz(dibujo, raw):
    d = np.asarray(Image.open(dibujo).convert("L"), np.float32)/255
    r = np.asarray(Image.open(raw).convert("L").resize((W, H)), np.float32)/255
    lo, hi = np.percentile(r, 1), np.percentile(r, 99.3)
    r = np.clip((r-lo)/(hi-lo+1e-5), 0, 1)
    out = d**1.5 * (.10 + .98*nd.gaussian_filter(r, 2.5)**.9)
    glow = nd.gaussian_filter(np.clip(r-.72, 0, 1)[::4, ::4], 9).repeat(4, 0).repeat(4, 1)
    out = 1-(1-out)*(1-np.clip(glow*2.2, 0, .8))           # resplandor de velas y faroles
    out = np.clip(out*VIN, 0, 1)
    return out + .55*(out*out*(3-2*out) - out)             # contraste
