"""Versión de 15 segundos para historias.
Uso: python corto.py CARPETA_ESCENAS salida.mp4   (usa la música del tráiler largo y las frases ya grabadas en voz/)"""
import os, sys, subprocess
import numpy as np
from scipy.io import wavfile
from scipy import ndimage as nd
import montar as m

m.DUR, m.FIN, m.SOPLO = 15.0, 10.0, 2.15
m.PLANOS = [(0.0, 2.3, "platos", 1.06, 1.24, .50, .50), (2.3, 6.2, "fotos", 1.04, 1.30, .52, .46),
            (6.2, 8.0, "barrendero", 1.04, 1.24, .50, .42), (8.0, 10.0, "torre", 1.20, 1.04, .50, .40)]
m.TEXTOS = [(0.15, 2.3, m.frase("Soplé las velas.", y=1480, s=80)),
            (2.6, 6.0, m.frase("Y mi hermana", "desapareció.", y=1400)),
            (6.35, 7.95, m.capa([("TRES AMANECERES", "almendra", 84, 1400, 6)])),
            (8.15, 9.9, m.capa([("UNA SOLA OPORTUNIDAD", "almendra", 70, 1400, 4)]))]
m.CRED = [(t, c) for t, (_, c) in zip((10.7, 11.0, 11.4, 12.4), m.CRED)]

# audio: el tramo de la música cuyos golpes caen en estos mismos cortes (24.6 s -> 39.6 s)
SR = m.SR; n = int(SR*m.DUR); T = np.arange(n)/SR
_, mus = wavfile.read(os.path.join(m.IN, "musica.wav"))
mus = mus[int(24.6*SR):int(24.6*SR)+n].astype(np.float64)/32767
mus *= (np.minimum(1, T/.15)*np.minimum(1, (m.DUR-T)/1.2))[:, None]
voz = np.zeros(n)
for t0, i in ((0.2, 2), (3.9, 3), (6.4, 8), (8.15, 9), (10.3, 10), (13.1, 11)):
    f = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(m.D, "voz", f"QmPfzE_{i:02d}.mp3"), "-af", f, "-ac", "1", "-ar", str(SR),
                        "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(b, np.float32).astype(np.float64)
    x = x*.16/max(np.sqrt(np.mean(x[np.abs(x) > .02]**2)), 1e-4)
    i0 = int(t0*SR); x = x[:n-i0]; voz[i0:i0+len(x)] += x
    print(f"voz {t0:5.2f} - {t0+len(x)/SR:5.2f}")
hay = nd.uniform_filter1d(nd.maximum_filter1d((np.abs(voz) > .02).astype(float), int(.35*SR)), int(.3*SR))
mezcla = np.tanh(mus*(1-.6*hay)[:, None] + voz[:, None]*1.3)*.95
wav = os.path.join(m.IN, "corto.wav"); wavfile.write(wav, SR, (mezcla*32767).astype(np.int16))

p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{m.W}x{m.H}", "-r", str(m.FPS), "-i", "-",
                      "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p",
                      "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", m.SAL], stdin=subprocess.PIPE)
for i in range(int(m.DUR*m.FPS)):
    p.stdin.write(m.cuadro(i/m.FPS, i).tobytes())
p.stdin.close(); sys.exit(p.wait())
