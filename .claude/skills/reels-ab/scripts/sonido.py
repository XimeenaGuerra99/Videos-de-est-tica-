"""Paso 9 · Sonido y máster: voz limpia + tus efectos en su momento + tu música bajando bajo la voz → −14 LUFS.

  python sonido.py --trabajo ".../trabajo" --efectos efectos.json --musica "Música/cancion.mp3" --salida "FINAL - tema.mp4"

efectos.json:  [{"archivo": "Música/whoosh.mp3", "t": "@zoom+0.0", "db": -14, "max": 1.0}, …]
  t   → segundos o palabra (@palabra, @palabra#2, @palabra-0.05)
  db  → volumen del efecto (cada efecto se normaliza antes, así −14 es igual de fuerte en todos)
        orientativo: −12 se nota mucho · −15 acompaña · −20 sutil
  max → corta el efecto a esos segundos (para archivos con varias variaciones)
Usa trabajo/video_final.mp4 como imagen y el audio de corte.mp4 como voz. Crea también portada.png.
"""
import argparse, json, os, re, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun
from tiempos import resolver, palabras_de, comprobar, tiempos_del_plan

ap = argparse.ArgumentParser()
ap.add_argument("--trabajo", required=True)
ap.add_argument("--efectos", default="")
ap.add_argument("--musica", default="")
ap.add_argument("--musica-bajo", type=float, default=18, help="dB por debajo de la voz")
ap.add_argument("--ducking", type=float, default=7, help="dB extra que baja la música mientras se habla")
ap.add_argument("--salida", required=True)
ap.add_argument("--portada", default="", help="segundo o @palabra para la portada")
ap.add_argument("--base", default="", help="carpeta para rutas relativas de efectos y música (por defecto, la de efectos.json)")
a = ap.parse_args()
J = lambda *p: os.path.join(a.trabajo, *p)
SR = 48000
palabras = palabras_de(a.trabajo)
video = J("video_final.mp4") if os.path.exists(J("video_final.mp4")) else J("corte.mp4")
DUR = comun.sonda(video)["duracion"]
n = int(DUR * SR)
base = a.base or (os.path.dirname(os.path.abspath(a.efectos)) if a.efectos else os.getcwd())
R = lambda p: p if os.path.isabs(p) else os.path.join(base, p)


def lufs(ruta):
    r = subprocess.run([comun.FFMPEG, "-hide_banner", "-i", ruta, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])


# 1 · voz limpia
comun.ff(["-i", J("corte.mp4"), "-vn", "-af", "highpass=f=80,afftdn=nf=-30:nr=8,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=140:makeup=2",
          "-ac", "2", "-ar", str(SR), J("voz_limpia.wav")])
voz = comun.leer_audio(J("voz_limpia.wav"), SR, 2)
mezcla = np.zeros((n + SR, 2), np.float32)
mezcla[:min(len(voz), n)] = voz[:n]

# 2 · efectos (normalizados a −1 dBFS de pico y colocados en su momento)
lista_efectos = [e for e in comun.leer(a.efectos) if e.get("archivo")] if a.efectos else []
_errores = comprobar([e["t"] for e in lista_efectos], palabras)
_faltan = [e["archivo"] for e in lista_efectos if not os.path.exists(R(e["archivo"]))]
if _errores or _faltan:
    sys.exit("Revisa efectos.json:\n" + "\n".join(_errores + [f"   no existe: {f}" for f in _faltan]))
if lista_efectos:
    for e in lista_efectos:
        s = comun.leer_audio(R(e["archivo"]), SR, 2)
        if e.get("max"):
            s = s[: int(float(e["max"]) * SR)]
            m = min(len(s), int(0.04 * SR)); s[-m:] *= np.linspace(1, 0, m)[:, None]
        # quita el silencio inicial para que suene justo en su momento
        arranque = np.argmax(np.abs(s).max(1) > 10 ** (-50 / 20))
        s = s[arranque:]
        s = s / (np.abs(s).max() + 1e-9) * 10 ** (-1 / 20) * 10 ** (float(e.get("db", -15)) / 20)
        i = int(round(resolver(e["t"], palabras) * SR)); j = min(len(mezcla), i + len(s))
        if 0 <= i < len(mezcla):
            mezcla[i:j] += s[: j - i]
    print(f"Efectos: {len(lista_efectos)}")

# 3 · música con ducking bajo la voz
if a.musica:
    mus = comun.leer_audio(R(a.musica), SR, 2)
    if len(mus) < len(mezcla):
        mus = np.tile(mus, (len(mezcla) // max(len(mus), 1) + 1, 1))
    mus = mus[: len(mezcla)]
    comun.ff(["-i", R(a.musica), "-t", str(DUR), "-ac", "2", "-ar", str(SR), J("_musica.wav")])
    ganancia_base = lufs(J("voz_limpia.wav")) - a.musica_bajo - lufs(J("_musica.wav"))
    v = voz[:, 0] if len(voz) else np.zeros(1)
    ventana = int(0.02 * SR)
    env = np.sqrt(np.convolve(v ** 2, np.ones(ventana) / ventana, mode="same"))
    activo = np.zeros(len(mezcla), np.float32); activo[: len(env)] = env > 10 ** (-38 / 20)
    # suavizado: sube rápido (40 ms) y suelta despacio (450 ms), en bloques para ir rápido
    bloque = 240; nb = len(activo) // bloque
    act_b = activo[: nb * bloque].reshape(nb, bloque).max(1)
    sub, baja, g = np.exp(-bloque / (0.04 * SR)), np.exp(-bloque / (0.45 * SR)), 0.0
    duck_b = np.empty(nb, np.float32)
    for k in range(nb):
        c = sub if act_b[k] > g else baja
        g = c * g + (1 - c) * act_b[k]; duck_b[k] = g
    duck = np.repeat(duck_b, bloque); duck = np.pad(duck, (0, len(mezcla) - len(duck)), mode="edge")
    t = np.arange(len(mezcla)) / SR
    gan = 10 ** (ganancia_base / 20) * 10 ** (-a.ducking * duck / 20) * np.clip(t / 0.4, 0, 1) * np.clip((DUR - t) / 1.4, 0, 1)
    mezcla += mus * gan[:, None]
    print(f"Música: {a.musica_bajo:.0f} dB bajo la voz · ducking {a.ducking:.0f} dB")

# 4 · máster a −14 LUFS (dos pasadas) y unión con la imagen
mezcla[:n].astype(np.float32).tofile(J("_mezcla.f32"))
comun.ff(["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", J("_mezcla.f32"), "-c:a", "pcm_f32le", J("mezcla.wav")])
m = subprocess.run([comun.FFMPEG, "-hide_banner", "-i", J("mezcla.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
d = json.loads(m[m.rindex("{"): m.rindex("}") + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:"
      f"measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true,aresample={SR}")
comun.ff(["-i", J("mezcla.wav"), "-af", af, "-c:a", "pcm_s24le", J("master.wav")])
comun.ff(["-i", video, "-i", J("master.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
          "-shortest", "-movflags", "+faststart", a.salida])
for tmp in ("_mezcla.f32", "_musica.wav"):
    if os.path.exists(J(tmp)):
        os.remove(J(tmp))
medida = subprocess.run([comun.FFMPEG, "-hide_banner", "-i", a.salida, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
li = re.findall(r"I:\s+(-?[\d.]+) LUFS", medida)[-1]; pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", medida)[-1]
print(f"Máster: {li} LUFS · pico {pk} dBTP → {a.salida}")
if a.portada:
    portada = os.path.join(os.path.dirname(os.path.abspath(a.salida)), "portada.png")
    comun.ff(["-ss", str(resolver(a.portada, palabras)), "-i", a.salida, "-frames:v", "1", portada])
    print(f"Portada → {portada}")
