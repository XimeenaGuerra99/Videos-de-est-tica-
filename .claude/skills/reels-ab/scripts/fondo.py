"""Cambio de fondo «dibujado»: el fondo real se convierte en papel y una imagen se dibuja como un plano
(líneas horizontales → verticales → sombreado a lápiz, en blanco y negro), con la persona real delante.

  python fondo.py --trabajo ".../trabajo" --imagen "Tomas/fondo.png" --ini @fondo --fin "@artificial#1+0.3"
  python fondo.py ... --color          (al final del trazo se rellena con los colores de la imagen)

--ini / --fin aceptan segundos o una palabra: @palabra, @palabra#2 (2.ª vez que se dice), @palabra+0.2
Salida: fondo_tramo.mov + fondo.json (lo usa componer.py). Recorta de nuevo ese tramo con más detalle en el pelo.
"""
import argparse, os, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun
import silueta
from tiempos import resolver, palabras_de

ap = argparse.ArgumentParser()
ap.add_argument("--trabajo", required=True)
ap.add_argument("--imagen", required=True)
ap.add_argument("--ini", required=True)
ap.add_argument("--fin", required=True)
ap.add_argument("--color", action="store_true")
a = ap.parse_args()
J = lambda *p: os.path.join(a.trabajo, *p)
palabras = palabras_de(a.trabajo)
T0, T1 = resolver(a.ini, palabras), resolver(a.fin, palabras)
info = comun.sonda(J("corte.mp4"))
W, H = info["ancho"], info["alto"]
A, B = max(T0 - 0.15, 0), min(T1 + 0.45, info["duracion"])
print(f"Fondo dibujado de {T0:.2f} s a {T1:.2f} s", flush=True)

# 1 · tramo y máscara con más detalle
comun.ff(["-ss", f"{A:.3f}", "-t", f"{B - A:.3f}", "-i", J("corte.mp4"), "-an"] + comun.args_video("alta", W, H) + [J("fondo_video.mp4")])
silueta.recortar(J("fondo_video.mp4"), J("fondo_mascara.mp4"), 0.5, aviso=False)

# 2 · el dibujo (a 1080×1920, se escala al final)
w, h = 1080, 1920
src = Image.open(a.imagen).convert("RGB").resize((w, h), Image.LANCZOS)
col = np.asarray(src).astype(np.float32) / 255
g = np.asarray(src.convert("L")).astype(np.float32)
bl = np.asarray(Image.fromarray((255 - g).astype(np.uint8)).filter(ImageFilter.GaussianBlur(16))).astype(np.float32)
sk = np.clip(g * 255 / np.maximum(255 - bl, 1), 0, 255) / 255
tinta = 1 - np.clip((sk - 0.50) / 0.50, 0, 1) ** 1.5
gs = np.asarray(src.convert("L").filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32) / 255
gx = np.zeros_like(gs); gy = np.zeros_like(gs)
gx[:, 1:-1] = gs[:, 2:] - gs[:, :-2]; gy[1:-1] = gs[2:] - gs[:-2]
lineas = np.clip((np.hypot(gx, gy) - 0.03) / 0.10, 0, 1)
lineas = np.asarray(Image.fromarray((lineas * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) / 255
horiz = lineas * (np.abs(gy) > np.abs(gx) * 1.2); vert = lineas * (np.abs(gx) > np.abs(gy) * 1.2)
otras = np.clip(lineas - horiz - vert, 0, 1); sombra = np.clip(tinta - lineas, 0, 1)
rng = np.random.default_rng(3)
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
papel = 0.975 - 0.02 * np.asarray(Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1))) / 255
papel = papel - ((((xx % 60) < 1.2) | ((yy % 60) < 1.2)) * 0.06)
jf = np.asarray(Image.fromarray((rng.random((h // 20 + 1, 1)) * 255).astype(np.uint8)).resize((1, h), Image.BILINEAR))[:, :1] / 255
jc = np.asarray(Image.fromarray((rng.random((1, w // 20 + 1)) * 255).astype(np.uint8)).resize((w, 1), Image.BILINEAR))[:1, :] / 255
ord_h = (xx / w) * 0.8 + jf * 0.2; ord_v = (yy / h) * 0.8 + jc * 0.2; ord_d = xx / w * 0.4 + yy / h * 0.6
ruido = np.asarray(Image.fromarray((rng.random((h // 30 + 1, w // 30 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(10))) / 255
ruido = (ruido - ruido.min()) / (ruido.max() - ruido.min())
ss = lambda e0, e1, v: np.clip((v - e0) / (e1 - e0), 0, 1)


def dibujo(t):
    p = T0
    pa = ss(p, p + 0.12, t)
    trazo = np.clip(horiz * ss(-0.02, 0, ss(p + 0.08, p + 0.70, t) * 1.05 - ord_h) + vert * ss(-0.02, 0, ss(p + 0.40, p + 1.05, t) * 1.05 - ord_v)
                    + otras * ss(-0.05, 0, ss(p + 0.70, p + 1.25, t) * 1.1 - ord_d) + sombra * ss(p + 0.95, p + 1.65, t) * 0.85, 0, 1)
    gris = papel * (1 - trazo) + 0.16 * trazo
    rgb = np.repeat(gris[..., None], 3, -1)
    if a.color:
        c = ss(-0.08, 0, ss(p + 1.6, p + 2.2, t) * 1.1 - ruido - 0.02)[..., None]
        rgb = rgb * (1 - c) + col * c
    alfa = pa * (1 - ss(-0.08, 0, ss(T1, T1 + 0.33, t) * 1.1 - ruido - 0.02))
    return rgb, alfa


# 3 · composición fotograma a fotograma: persona real (silueta limpia) sobre el dibujo
lv = subprocess.Popen([comun.FFMPEG, "-v", "error", "-i", J("fondo_video.mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
lm = subprocess.Popen([comun.FFMPEG, "-v", "error", "-i", J("fondo_mascara.mp4"), "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
esc = subprocess.Popen([comun.FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(comun.FPS), "-i", "-",
                        "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", J("fondo_tramo.mov")], stdin=subprocess.PIPE)
f = 0
while True:
    bv = lv.stdout.read(W * H * 3); bm = lm.stdout.read(W * H)
    if len(bv) < W * H * 3 or len(bm) < W * H:
        break
    img = np.frombuffer(bv, np.uint8).reshape(H, W, 3)
    t = A + f / comun.FPS
    rgb, alfa = dibujo(t)
    if alfa.max() <= 0.001:
        out = img.astype(np.float32) / 255
    else:
        m = np.frombuffer(bm, np.uint8).reshape(H, W).astype(np.float32) / 255
        al, interior = silueta.refinar(m)
        persona = silueta.descontaminar(img, al, interior)
        D = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
        Da = np.asarray(Image.fromarray((alfa * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.float32)[..., None] / 255
        real = img.astype(np.float32) / 255
        fondo = D * Da + real * (1 - Da)
        out = (persona * al[..., None] + fondo * (1 - al[..., None])) * Da + real * (1 - Da)
    esc.stdin.write((np.clip(out, 0, 1) * 255).astype(np.uint8).tobytes())
    f += 1
esc.stdin.close(); esc.wait()
comun.guardar(J("fondo.json"), {"ini": round(A, 3), "fin": round(B, 3), "dibujo": [round(T0, 3), round(T1, 3)]})
print(f"Listo · {f} fotogramas → fondo_tramo.mov (de {A:.2f} s a {B:.2f} s)")
