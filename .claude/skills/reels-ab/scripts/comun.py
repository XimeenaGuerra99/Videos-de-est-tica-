"""Utilidades compartidas de la skill reels-ab (AB&Co).

Encuentra ffmpeg/ffprobe, elige el codificador de vídeo del equipo, lee y escribe JSON
y ofrece funciones pequeñas que usan todos los scripts.
"""
import json
import os
import platform
import shutil
import subprocess
import sys

for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30
SISTEMA = {"Windows": "windows", "Darwin": "mac"}.get(platform.system(), "linux")
_EXTRA = ["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"]


def herramienta(nombre):
    """Ruta de un programa aunque no esté en el PATH de esta ventana (Homebrew en Mac)."""
    ruta = shutil.which(nombre)
    if ruta:
        return ruta
    for carpeta in _EXTRA:
        candidato = os.path.join(carpeta, nombre)
        if os.path.exists(candidato):
            return candidato
    return None


FFMPEG = herramienta("ffmpeg") or "ffmpeg"
FFPROBE = herramienta("ffprobe") or "ffprobe"


def ff(args, silencioso=True):
    """Ejecuta ffmpeg y se detiene con un mensaje claro si falla."""
    cmd = [FFMPEG, "-hide_banner"] + (["-v", "error"] if silencioso else []) + ["-y"] + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg falló:\n" + (r.stderr or "")[-1500:])
    return r


def sonda(ruta):
    """Ancho, alto (ya girados), fps, duración y fecha de grabación de un vídeo."""
    r = subprocess.run([FFPROBE, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", ruta],
                       capture_output=True, text=True, check=True)
    info = json.loads(r.stdout)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    w, h = int(v["width"]), int(v["height"])
    giro = 0
    for dato in v.get("side_data_list", []) or []:
        if "rotation" in dato:
            giro = int(float(dato["rotation"]))
    giro = int(v.get("tags", {}).get("rotate", giro) or giro)
    if abs(giro) % 180 == 90:
        w, h = h, w
    num, den = (v.get("avg_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    fecha = info.get("format", {}).get("tags", {}).get("creation_time", "")
    return {"ancho": w, "alto": h, "fps": fps, "duracion": float(info["format"]["duration"]), "fecha": fecha,
            "audio": any(s["codec_type"] == "audio" for s in info["streams"])}


_COD = None


def codificador():
    """nvenc (NVIDIA) → videotoolbox (Mac) → libx264 (cualquier equipo)."""
    global _COD
    if _COD:
        return _COD
    for nombre in ("h264_nvenc", "h264_videotoolbox"):
        r = subprocess.run([FFMPEG, "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.2", "-c:v", nombre, "-f", "null", "-"],
                           capture_output=True)
        if r.returncode == 0:
            _COD = nombre
            return _COD
    _COD = "libx264"
    return _COD


def args_video(calidad="alta", ancho=1080, alto=1920):
    """Argumentos de codificación. calidad: alta (trabajo) | ligera (vista previa)."""
    cod = codificador()
    if cod == "h264_nvenc":
        return ["-c:v", cod, "-preset", "p6", "-rc", "vbr", "-cq", "18" if calidad == "alta" else "28", "-b:v", "0", "-pix_fmt", "yuv420p"]
    if cod == "h264_videotoolbox":
        mbps = ancho * alto * FPS * (0.22 if calidad == "alta" else 0.05) / 1e6
        return ["-c:v", cod, "-b:v", f"{max(mbps, 2):.0f}M", "-allow_sw", "1", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "medium" if calidad == "alta" else "veryfast", "-crf", "17" if calidad == "alta" else "27", "-pix_fmt", "yuv420p"]


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def guardar(ruta, dato):
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(dato, f, ensure_ascii=False, indent=1)


def dispositivo():
    import torch
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def a_fotograma(t):
    return int(round(t * FPS))


def leer_audio(ruta, sr=48000, canales=1):
    """Audio como array float32 (muestras × canales)."""
    import numpy as np
    r = subprocess.run([FFMPEG, "-v", "error", "-i", ruta, "-f", "f32le", "-ac", str(canales), "-ar", str(sr), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, canales).copy()
