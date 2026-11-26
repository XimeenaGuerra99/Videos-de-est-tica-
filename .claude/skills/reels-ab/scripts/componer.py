"""Paso 8 · Monta la base: vídeo cortado (+ fondo dibujado si lo hay) + palabras de arriba detrás de la persona.

  python componer.py --trabajo ".../trabajo"
Usa: corte.mp4, silueta.mp4, detras.mov y, si existen, fondo_tramo.mov + fondo.json
Salida: graficos/assets/base.mp4
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun

ap = argparse.ArgumentParser()
ap.add_argument("--trabajo", required=True)
a = ap.parse_args()
J = lambda *p: os.path.join(a.trabajo, *p)
info = comun.leer(J("tomas.json"))
W, H = info["ancho"], info["alto"]
salida = os.path.abspath(os.path.join(a.trabajo, "..", "graficos", "assets", "base.mp4"))
os.makedirs(os.path.dirname(salida), exist_ok=True)

entradas = ["-i", J("corte.mp4"), "-i", J("silueta.mp4"), "-i", J("detras.mov")]
f = []
placa = "[0:v]"
if os.path.exists(J("fondo_tramo.mov")) and os.path.exists(J("fondo.json")):
    fondo = comun.leer(J("fondo.json"))
    entradas += ["-itsoffset", str(fondo["ini"]), "-i", J("fondo_tramo.mov")]
    f.append(f"[0:v][3:v]overlay=eof_action=pass[placa0]")
    placa = "[placa0]"
f.append(f"{placa}format=gbrp,split[p1][p2]")
f.append(f"[2:v]format=gbrap[pal]")
f.append(f"[p1][pal]overlay=format=gbrp[conpal]")
f.append(f"[1:v]scale={W}:{H},format=gray,lut=c0='clip((val-16)*255/219,0,255)',format=gbrp[m]")
f.append(f"[conpal][p2][m]maskedmerge,format=yuv420p[v]")
print("Componiendo la base…", flush=True)
comun.ff(entradas + ["-filter_complex", ";".join(f), "-map", "[v]", "-map", "0:a?"] + comun.args_video("alta", W, H) + ["-c:a", "copy", salida])
print(f"Listo → {salida}")
