"""Paso 1 · Une las tomas en orden, las pone en vertical, iguala su color y extrae el audio.

  python preparar.py --tomas "Tomas" --trabajo "Reels/2026-01-01 · tema/trabajo" --res 1080
  python preparar.py --tomas toma1.mov toma2.mov --trabajo ... --calor 0.03
  python preparar.py --tomas ... --encuadre 0.5     (tomas horizontales: 0 = izquierda, 1 = derecha)

Salida en --trabajo: video.mp4 (vertical, 30 fps, color igualado), voz48k.wav, voz16k.wav, tomas.json, fotograma.jpg
Las tomas originales nunca se modifican.
"""
import argparse, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun

ap = argparse.ArgumentParser()
ap.add_argument("--tomas", nargs="+", required=True, help="carpeta con las tomas o lista de archivos, en orden")
ap.add_argument("--trabajo", required=True)
ap.add_argument("--res", default="1080", choices=["1080", "4k"])
ap.add_argument("--calor", type=float, default=0.03, help="0 = neutro · 0.03 = un poco más cálido · 0.06 = cálido")
ap.add_argument("--sin-igualar", action="store_true", help="no igualar el color entre tomas")
ap.add_argument("--encuadre", type=float, default=0.5)
a = ap.parse_args()

EXT = (".mov", ".mp4", ".m4v", ".mkv")
if len(a.tomas) == 1 and os.path.isdir(a.tomas[0]):
    carpeta = a.tomas[0]
    tomas = [os.path.join(carpeta, f) for f in os.listdir(carpeta) if f.lower().endswith(EXT) and not f.startswith(".")]
    tomas.sort(key=lambda p: (comun.sonda(p)["fecha"] or "", os.path.basename(p)))
else:
    tomas = a.tomas
if not tomas:
    sys.exit("No encuentro vídeos en las tomas indicadas.")
W, H = (1080, 1920) if a.res == "1080" else (2160, 3840)
os.makedirs(a.trabajo, exist_ok=True)


def color_medio(ruta, dur):
    muestras = []
    for t in np.linspace(min(0.5, dur / 4), max(dur - 0.5, 0.1), 6):
        r = subprocess.run([comun.FFMPEG, "-v", "error", "-ss", f"{t:.2f}", "-i", ruta, "-frames:v", "1", "-vf", "scale=160:-2",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        if r.stdout:
            muestras.append(np.frombuffer(r.stdout, np.uint8).reshape(-1, 3).astype(float).mean(0))
    return np.mean(muestras, 0) if muestras else np.array([128.0, 128.0, 128.0])


info = [comun.sonda(p) for p in tomas]
for p, i in zip(tomas, info):
    if not i["audio"]:
        sys.exit(f"La toma {os.path.basename(p)} no tiene sonido.")
medias = [color_medio(p, i["duracion"]) for p, i in zip(tomas, info)]
ref = np.mean(medias, 0)
calido = np.array([1 + a.calor, 1 + a.calor * 0.25, 1 - a.calor * 1.3])

entradas, filtros, etiquetas, registro, t = [], [], "", [], 0.0
for k, (p, i, m) in enumerate(zip(tomas, info, medias)):
    entradas += ["-i", p]
    g = (np.ones(3) if a.sin_igualar else ref / m) * calido
    if i["ancho"] > i["alto"]:                       # toma horizontal → recorte vertical
        ancho = i["alto"] * 9 / 16
        x = max(0, min(i["ancho"] - ancho, (i["ancho"] - ancho) * a.encuadre))
        encaje = f"crop={int(ancho)//2*2}:{i['alto']//2*2}:{int(x)}:0,scale={W}:{H}"
    else:
        encaje = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    filtros.append(f"[{k}:v]{encaje},fps={comun.FPS},format=gbrp,colorchannelmixer=rr={g[0]:.4f}:gg={g[1]:.4f}:bb={g[2]:.4f},format=yuv420p,setsar=1[v{k}]")
    filtros.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo[a{k}]")
    etiquetas += f"[v{k}][a{k}]"
    registro.append({"archivo": os.path.basename(p), "ini": round(t, 3), "fin": round(t + i["duracion"], 3),
                     "ganancia_color": [round(float(x), 4) for x in g]})
    t += i["duracion"]
filtros.append(f"{etiquetas}concat=n={len(tomas)}:v=1:a=1[v][a]")
video = os.path.join(a.trabajo, "video.mp4")
print(f"Uniendo {len(tomas)} toma(s) en vertical {W}×{H}…", flush=True)
comun.ff(entradas + ["-filter_complex", ";".join(filtros), "-map", "[v]", "-map", "[a]"] + comun.args_video("alta", W, H) +
         ["-c:a", "aac", "-b:a", "256k", video])
comun.ff(["-i", video, "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", os.path.join(a.trabajo, "voz48k.wav")])
comun.ff(["-i", video, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", os.path.join(a.trabajo, "voz16k.wav")])
comun.ff(["-ss", "1", "-i", video, "-frames:v", "1", "-vf", "scale=540:-2", os.path.join(a.trabajo, "fotograma.jpg")])
comun.guardar(os.path.join(a.trabajo, "tomas.json"), {"res": a.res, "ancho": W, "alto": H, "tomas": registro})
dur = comun.sonda(video)["duracion"]
print(f"Listo · {len(tomas)} toma(s) · {dur:.1f} s · codificador {comun.codificador()}")
for r in registro:
    print(f"   {r['archivo']:<30} {r['ini']:7.2f} → {r['fin']:7.2f}  color ×{r['ganancia_color']}")
