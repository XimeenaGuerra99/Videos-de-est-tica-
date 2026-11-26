"""Hoja de revisión de las uniones: fotogramas antes y después de cada corte, para detectar giros
(la persona mira sus notas), manos delante de la cara o saltos raros.

  python uniones.py --trabajo ".../trabajo"            → trabajo/uniones.jpg
Cada fila es una unión: a la izquierda el final del tramo, a la derecha el inicio del siguiente (cada 0,1 s).
"""
import argparse, os, subprocess, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun

ap = argparse.ArgumentParser()
ap.add_argument("--trabajo", required=True)
a = ap.parse_args()
T = comun.leer(os.path.join(a.trabajo, "tramos.json"))["tramos"]
video = os.path.join(a.trabajo, "video.mp4")
w, h = 90, 160


def foto(t):
    r = subprocess.run([comun.FFMPEG, "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={w}:{h}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    im = Image.frombytes("RGB", (w, h), r.stdout) if len(r.stdout) == w * h * 3 else Image.new("RGB", (w, h), "gray")
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 34, 11), fill="black"); d.text((1, 0), f"{t:.1f}", fill="yellow")
    return im


filas = []
for k in range(len(T) - 1):
    fin, ini = T[k][1], T[k + 1][0]
    filas.append([foto(fin - 0.6 + 0.1 * i) for i in range(7)] + [None] + [foto(ini + 0.1 * i) for i in range(4)])
hoja = Image.new("RGB", (40 + 12 * w, max(1, len(filas)) * h), (60, 60, 60))
d = ImageDraw.Draw(hoja)
for r, fila in enumerate(filas):
    d.text((4, r * h + h // 2), f"U{r + 1}", fill="white")
    for c, im in enumerate(fila):
        if im is None:
            d.rectangle((40 + c * w + w // 2 - 2, r * h, 40 + c * w + w // 2 + 2, (r + 1) * h), fill=(220, 40, 60))
        else:
            hoja.paste(im, (40 + c * w, r * h))
salida = os.path.join(a.trabajo, "uniones.jpg")
hoja.save(salida, quality=85)
print(f"{len(filas)} uniones → {salida}")
print("Si en alguna se ve un giro al final del tramo, tápalo en montar.py con «repetir» o «adelantar» (ver --ayuda).")
