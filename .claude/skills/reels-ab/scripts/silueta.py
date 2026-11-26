"""Paso 5 · Recorta la silueta fotograma a fotograma con RobustVideoMatting (blanco = persona).

  python silueta.py --trabajo ".../trabajo"                      → trabajo/silueta.mp4 (de corte.mp4)
  python silueta.py --entrada tramo.mp4 --salida mascara.mp4 --ratio 0.5

El modelo se descarga aparte con: python equipo.py --modelo  (licencia GPL-3.0)
Sin tarjeta gráfica es lento: el script mide la velocidad y avisa del tiempo que queda.
Funciones reutilizables: recortar(), rellenar_huecos(), refinar().
"""
import argparse, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun

MODELO = os.path.join(comun.SKILL, "modelos", "rvm_resnet50_fp32.torchscript")


def recortar(entrada, salida, ratio=0.0, modelo=MODELO, aviso=True):
    import torch
    if not os.path.exists(modelo):
        sys.exit("Falta el modelo de recorte: ejecuta  python equipo.py --modelo")
    info = comun.sonda(entrada)
    W, H = info["ancho"], info["alto"]
    ratio = ratio or (0.25 if W >= 2000 else 0.4)
    dev = comun.dispositivo()
    red = torch.jit.load(modelo, map_location=dev).eval()
    lector = subprocess.Popen([comun.FFMPEG, "-v", "error", "-i", entrada, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    escritor = subprocess.Popen([comun.FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", str(comun.FPS), "-i", "-",
                                 "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", "-color_range", "pc", salida], stdin=subprocess.PIPE)
    total = int(info["duracion"] * comun.FPS)
    rec, n, t0 = [None] * 4, 0, time.time()
    with torch.no_grad():
        while True:
            b = lector.stdout.read(W * H * 3)
            if len(b) < W * H * 3:
                break
            src = torch.from_numpy(np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()).to(dev).permute(2, 0, 1)[None].float() / 255
            _, pha, *rec = red(src, *rec, ratio)
            escritor.stdin.write((pha[0, 0].clamp(0, 1) * 255).byte().cpu().numpy().tobytes())
            n += 1
            if aviso and n in (30, 300, 900):
                v = n / (time.time() - t0)
                print(f"   {n}/{total} fotogramas · {v:.1f} por segundo · quedan ~{(total - n) / v / 60:.1f} min", flush=True)
    escritor.stdin.close(); escritor.wait(); lector.wait()
    return n


def rellenar_huecos(m):
    """Rellena huecos interiores de la máscara (un micrófono negro, un hueco entre brazo y cuerpo…)."""
    H, W = m.shape
    s = 8; h, w = H // s, W // s
    bajo = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)) < 128
    alcance = np.zeros_like(bajo)
    alcance[0, :] = bajo[0, :]; alcance[:, 0] |= bajo[:, 0]; alcance[:, -1] |= bajo[:, -1]
    for _ in range(500):
        nuevo = (np.asarray(Image.fromarray((alcance * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0) & bajo
        if (nuevo == alcance).all():
            break
        alcance = nuevo
    huecos = ((bajo & ~alcance) * 255).astype(np.uint8)
    hb = np.asarray(Image.fromarray(huecos).filter(ImageFilter.MaxFilter(3)).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))) / 255
    return np.maximum(m, hb.astype(np.float32))


def refinar(m):
    """Borde nítido en la cabeza (sin halo del fondo anterior) y máscara suave en el resto (manos, pelo largo, ropa).
    Devuelve (alpha, interior): interior marca dónde conservar el color original."""
    H, W = m.shape
    m = rellenar_huecos(m)
    filas = np.where((m > 0.5).mean(1) > 0.02)[0]
    cima = filas[0] if len(filas) else 0
    y0, y1 = cima + int(0.22 * H), cima + int(0.30 * H)              # la cabeza ocupa ~22 % del alto bajo la coronilla
    peso = np.clip((y1 - np.arange(H, dtype=np.float32)) / max(y1 - y0, 1), 0, 1)[:, None]
    duro = np.clip((m - 0.62) / 0.28, 0, 1)
    duro = np.asarray(Image.fromarray((duro * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(1.2))) / 255
    suave = np.clip((m - 0.10) / 0.60, 0, 1)
    alpha = duro * peso + suave * (1 - peso)
    nucleo = np.asarray(Image.fromarray(((m > 0.93) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9))) / 255
    interior = np.maximum(nucleo, (1 - peso) * (m > 0.05))
    return alpha.astype(np.float32), interior.astype(np.float32)


def _caja(x, r, eje):
    r = max(int(r), 1)
    pad = [(r + 1, r) if i == eje else (0, 0) for i in range(x.ndim)]
    c = np.cumsum(np.pad(x, pad, mode="edge"), axis=eje)
    hi = [slice(None)] * x.ndim; lo = [slice(None)] * x.ndim
    hi[eje] = slice(2 * r + 1, None); lo[eje] = slice(0, -2 * r - 1)
    return (c[tuple(hi)] - c[tuple(lo)]) / (2 * r + 1)


def desenfocar(x, r):
    x = x.astype(np.float32); k = max(int(r * 0.6), 1)
    for _ in range(3):
        x = _caja(_caja(x, k, 0), k, 1)
    return x


def descontaminar(img, alpha, interior):
    """Sustituye el color del filo por el color de la propia persona (tomado del interior)."""
    H, W = alpha.shape
    h, w = H // 2, W // 2
    I = np.asarray(Image.fromarray(img).resize((w, h), Image.BILINEAR)).astype(np.float32) / 255
    c = np.asarray(Image.fromarray((interior * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)) / 255
    F = np.zeros_like(I); hecho = np.zeros((h, w), bool)
    for r in (6, 18, 45):
        num = desenfocar(I * c[..., None], r); den = desenfocar(c, r)
        ok = (den > 0.02) & ~hecho
        F[ok] = num[ok] / den[ok, None]; hecho |= ok
    F = np.asarray(Image.fromarray((np.clip(F, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)) / 255
    k = np.clip(interior + (alpha > 0.995), 0, 1)[..., None]
    return (img.astype(np.float32) / 255) * k + F * (1 - k)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabajo", default="")
    ap.add_argument("--entrada", default="")
    ap.add_argument("--salida", default="")
    ap.add_argument("--ratio", type=float, default=0.0, help="0 = automático (0,25 en 4K, 0,4 en 1080p); 0,5 = más detalle en el pelo")
    a = ap.parse_args()
    ent = a.entrada or os.path.join(a.trabajo, "corte.mp4")
    sal = a.salida or os.path.join(a.trabajo, "silueta.mp4")
    print(f"Recortando la silueta en {comun.dispositivo()}…", flush=True)
    n = recortar(ent, sal, a.ratio)
    print(f"Listo · {n} fotogramas → {sal}")
