"""Narra el tráiler con ElevenLabs y mezcla la voz con la música (sin volver a codificar el video).
Uso: python narrar.py musica.wav video.mp4 salida.mp4 [id_de_voz]
La llave de ElevenLabs la añade el entorno; aquí no se guarda ninguna."""
import os, sys, json, subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, butter, sosfilt
from scipy import ndimage as nd

D = os.path.dirname(os.path.abspath(__file__)); VOZ = os.path.join(D, "voz"); SR = 44100
ID = sys.argv[4] if len(sys.argv) > 4 else "1DAOn6elOdo4ApDio7SL"      # "Mateo - Nadiesma", voz diseñada para el libro
# (inicio, hueco máximo en segundos, texto)
LINEAS = [(0.5, 3.4, "¿Qué harías si el mundo... olvidara a quien amas?"),
          (4.3, 4.9, "El día que cumplí trece años... mi mamá puso tres platos en la mesa."),
          (9.9, 2.6, "Soplé las velas... y mi hermana desapareció."),
          (12.7, 1.9, "Y nadie la recuerda."), (14.9, 2.8, "Solo queda una puerta."),
          (18.8, 3.6, "La ciudad de todo lo que fue olvidado."), (23.2, 3.5, "Donde cada paso se paga con un recuerdo."),
          (27.2, 3.4, "Y lo que nadie reclama... alguien lo barre."), (31.0, 1.6, "Tres amaneceres."),
          (32.8, 1.8, "Una sola oportunidad."), (35.4, 2.8, "Nadiesma. El Tercer Plato."),
          (38.6, 2.0, "Próximamente.")]

GESTOS = ["intrigued", "softly", "surprised", "sad", "whispers", "amazed", "serious", "whispers", "serious", "determined", "excited", "mysterious"]

def decodifica(ruta, tempo=1.0):
    f = f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,atempo={tempo}"
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-af", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).astype(np.float64)

sr, mus = wavfile.read(sys.argv[1]); mus = mus.astype(np.float64)/32767
voz = np.zeros(len(mus))
for i, (t0, hueco, texto) in enumerate(LINEAS):
    ruta = os.path.join(VOZ, f"{ID[:6]}_v3_{i:02d}.mp3")
    if not os.path.exists(ruta):
        cuerpo = {"model_id": "eleven_v3", "language_code": "es", "text": f"[{GESTOS[i]}] {texto}",
                  "voice_settings": {"stability": .5, "similarity_boost": .8}}
        subprocess.run(["curl", "-sS", "--fail-with-body", "-o", ruta, "-X", "POST", f"https://api.elevenlabs.io/v1/text-to-speech/{ID}?output_format=mp3_44100_128",
                        "-H", "Content-Type: application/json", "-d", json.dumps(cuerpo)], check=True)
    x = decodifica(ruta)
    if len(x)/SR > hueco: x = decodifica(ruta, min(1.3, len(x)/SR/hueco))
    print(f"{t0:5.1f}  {len(x)/SR:4.1f}s de {hueco}  {texto}")
    x *= .16/max(np.sqrt(np.mean(x[np.abs(x) > .02]**2)), 1e-4)       # mismo volumen en cada frase
    i0 = int(t0*SR); x = x[:len(voz)-i0]; voz[i0:i0+len(x)] += x

voz = sosfilt(butter(2, 70, "high", fs=SR, output="sos"), voz)
t = np.arange(int(1.6*SR))/SR
ir = np.random.default_rng(3).standard_normal(len(t))*np.exp(-t*3.6); ir /= np.sqrt((ir**2).sum())
voz = voz + .11*fftconvolve(voz, ir)[:len(voz)]                        # un poco de sala de cine
hay = nd.uniform_filter1d(nd.maximum_filter1d((np.abs(voz) > .02).astype(float), int(.35*SR)), int(.3*SR))
mezcla = mus*(1-.62*hay)[:, None] + voz[:, None]*1.25                  # la música baja cuando habla
mezcla = np.tanh(mezcla)*.95
wav = os.path.join(VOZ, "mezcla.wav"); wavfile.write(wav, SR, (mezcla*32767).astype(np.int16))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", sys.argv[2], "-i", wav, "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", sys.argv[3]], check=True)
os.remove(wav)
