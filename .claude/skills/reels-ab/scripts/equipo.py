"""Comprueba si el ordenador tiene todo lo que necesita reels-ab. No instala nada.

  python equipo.py              → informe para leer
  python equipo.py --json       → el mismo informe en JSON
  python equipo.py --modelo     → además descarga el modelo de recorte (RobustVideoMatting, ~100 MB, GPL-3.0)
"""
import argparse, importlib.util, json, os, shutil, subprocess, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun

MODELO = os.path.join(comun.SKILL, "modelos", "rvm_resnet50_fp32.torchscript")
URL_MODELO = "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_resnet50_fp32.torchscript"
REQ = os.path.join(comun.SKILL, "requirements.txt")
COMO = {
    "homebrew": {"mac": '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"  (en la app Terminal: pide tu contraseña)'},
    "ffmpeg": {"mac": "brew install ffmpeg", "windows": "winget install Gyan.FFmpeg", "linux": "sudo apt install ffmpeg"},
    "python": {"mac": "brew install python@3.11", "windows": "winget install Python.Python.3.11", "linux": "sudo apt install python3 python3-venv"},
    "paquetes": {k: f'python -m pip install torch && python -m pip install -r "{REQ}"  (mejor dentro de un entorno: python -m venv "{os.path.join(comun.SKILL, ".venv")}")' for k in ("mac", "windows", "linux")},
    "node": {"mac": "brew install node", "windows": "winget install OpenJS.NodeJS.LTS", "linux": "sudo apt install nodejs npm"},
    "modelo": {k: "python equipo.py --modelo" for k in ("mac", "windows", "linux")},
}

ap = argparse.ArgumentParser()
ap.add_argument("--json", action="store_true")
ap.add_argument("--modelo", action="store_true")
a = ap.parse_args()

filas = []
def fila(clave, ok, detalle, para, como=None):
    filas.append({"cosa": clave, "ok": bool(ok), "detalle": detalle, "para": para,
                  "instalar": None if ok else COMO.get(como or clave, {}).get(comun.SISTEMA)})

if comun.SISTEMA == "mac":
    fila("homebrew", comun.herramienta("brew"), comun.herramienta("brew") or "no instalado", "instalar programas en Mac")
ok = subprocess.run([comun.FFMPEG, "-version"], capture_output=True).returncode == 0 if comun.herramienta("ffmpeg") else False
fila("ffmpeg", ok, comun.FFMPEG if ok else "no instalado", "cortar, unir y exportar vídeo y audio")
fila("python", sys.version_info >= (3, 10), f"Python {sys.version.split()[0]} ({sys.executable})", "ejecutar los scripts")
paquetes = {m: importlib.util.find_spec(m) is not None for m in ("torch", "whisper", "numpy", "PIL")}
detalle = ", ".join(f"{m} {'✓' if v else '✗'}" for m, v in paquetes.items())
disp = ""
if paquetes["torch"]:
    disp = comun.dispositivo()
    detalle += f" · IA en {disp}"
fila("paquetes", all(paquetes.values()), detalle, "transcribir la voz y recortar la silueta")
node = comun.herramienta("node")
ver = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip() if node else ""
fila("node", node and int(ver.lstrip("v").split(".")[0] or 0) >= 18, ver or "no instalado", "montar los gráficos (HyperFrames)")
if a.modelo and not os.path.exists(MODELO):
    os.makedirs(os.path.dirname(MODELO), exist_ok=True)
    print("Descargando el modelo de recorte (~100 MB)…", flush=True)
    urllib.request.urlretrieve(URL_MODELO, MODELO + ".parte")
    os.replace(MODELO + ".parte", MODELO)
mb = os.path.getsize(MODELO) / 1e6 if os.path.exists(MODELO) else 0
fila("modelo", mb > 50, f"{mb:.0f} MB" if mb else "sin descargar", "recortar la silueta (texto y fondos detrás de ti)")
libre = shutil.disk_usage(os.getcwd()).free / 1e9
fila("espacio", libre > 10, f"{libre:.0f} GB libres", "archivos de trabajo (un reel usa 2-6 GB)", "libera espacio")

cod = comun.codificador() if ok else "—"
if disp == "cuda":
    perfil, res = "rápido", "4k"
elif disp == "mps" or cod == "h264_videotoolbox":
    perfil, res = "medio", "1080"
else:
    perfil, res = "lento", "1080"
informe = {"listo": all(f["ok"] for f in filas), "faltan": [f["cosa"] for f in filas if not f["ok"]], "perfil": perfil,
           "resolucion_recomendada": res, "codificador": cod, "python": sys.executable, "cosas": filas}
if a.json:
    print(json.dumps(informe, ensure_ascii=False, indent=1))
else:
    print(f"\nreels-ab · revisión del equipo ({comun.SISTEMA})\n")
    for f in filas:
        print(f"  {'✅' if f['ok'] else '❌'} {f['cosa']:<9} {f['detalle']}\n      para: {f['para']}" + (f"\n      cómo: {f['instalar']}" if f["instalar"] else ""))
    print(f"\nPerfil {perfil} · recomiendo {res} · codificador {cod}")
    print("Todo listo ✅" if informe["listo"] else "Falta: " + ", ".join(informe["faltan"]))
