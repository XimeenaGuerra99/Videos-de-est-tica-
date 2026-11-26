"""Paso 4 · Aplica los cortes: monta el vídeo cortado y recoloca cada palabra en la nueva línea de tiempo.

  python montar.py --trabajo ".../trabajo"
  python montar.py --trabajo ... --tapar tapar.json

tapar.json (opcional) tapa un giro sin tocar el audio. «en» es el segundo del vídeo unido donde empieza el giro
(míralo en uniones.jpg); el script encuentra solo el tramo:
  [{"en": 21.82, "modo": "repetir"},                 ← la imagen se corta en 21,82 s y se repiten los fotogramas
                                                       anteriores con un leve acercamiento (zoom 1.05)
   {"en": 51.9, "modo": "adelantar", "fotogramas": 5}] ← ese tramo acaba 5 fotogramas antes y el siguiente empieza
                                                       5 antes (se ve su inicio, con la persona ya mirando a cámara)
Usa «repetir» cuando el siguiente clip empieza mal (mirando a otro lado) y «adelantar» cuando empieza bien.

Salida: corte.mp4 · palabras_corte.json · vista_previa.mp4 (ligera)
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun

ap = argparse.ArgumentParser()
ap.add_argument("--trabajo", required=True)
ap.add_argument("--tapar", default="")
a = ap.parse_args()
J = lambda *p: os.path.join(a.trabajo, *p)
T = comun.leer(J("tramos.json"))["tramos"]
info = comun.leer(J("tomas.json"))
W, H = info["ancho"], info["alto"]
F = comun.a_fotograma
tapar = comun.leer(a.tapar) if a.tapar else []

# piezas de imagen (fotograma inicio, fin, zoom) por tramo: el audio usa los tramos tal cual
piezas = [[(F(i), F(f), 1.0)] for i, f in T]
for t in tapar:
    en = float(t.get("en", t.get("desde", -1)))
    k = next((i for i, (ini, fin) in enumerate(T) if ini <= en <= fin + 0.05), None)
    if k is None:
        sys.exit(f"tapar: {en:.2f} s no cae dentro de ningún tramo (revisa uniones.jpg y tramos.json)")
    if t["modo"] == "repetir":
        fa, fb, _ = piezas[k][0]
        corte = min(F(en), fb)
        resto = fb - corte
        if resto * 2 > corte - fa:
            sys.exit(f"tapar: en {en:.2f} s queda demasiado poco tramo antes del giro para repetirlo; usa «adelantar» o quita esa frase")
        piezas[k] = [(fa, corte, 1.0)] + ([(corte - resto, corte, float(t.get("zoom", 1.05)))] if resto > 0 else [])
    elif t["modo"] == "adelantar" and k + 1 < len(piezas):
        n = int(t.get("fotogramas", 5))
        fa, fb, z = piezas[k][-1]; piezas[k][-1] = (fa, fb - n, z)
        fa2, fb2, z2 = piezas[k + 1][0]; piezas[k + 1][0] = (fa2 - n, fb2, z2)
planas = [p for grupo in piezas for p in grupo]
assert sum(b - a_ for a_, b, _ in planas) == sum(F(f) - F(i) for i, f in T), "las piezas de imagen deben durar lo mismo que el audio"

filtros, et = [], ""
for k, (fa, fb, z) in enumerate(planas):
    zoom = "" if z == 1.0 else f",scale={int(W*z)//2*2}:{int(H*z)//2*2},crop={W}:{H}:(iw-{W})/2:(ih-{H})*0.3"
    filtros.append(f"[0:v]trim=start_frame={fa}:end_frame={fb},setpts=PTS-STARTPTS{zoom}[v{k}]"); et += f"[v{k}]"
filtros.append(f"{et}concat=n={len(planas)}:v=1:a=0[v]")
aud = ""
for k, (i, f) in enumerate(T):
    filtros.append(f"[1:a]atrim={F(i)/comun.FPS}:{F(f)/comun.FPS},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={max((F(f)-F(i))/comun.FPS-0.008,0):.3f}:d=0.008[a{k}]")
    aud += f"[a{k}]"
filtros.append(f"{aud}concat=n={len(T)}:v=0:a=1[a]")
print(f"Montando {len(T)} tramos…", flush=True)
comun.ff(["-i", J("video.mp4"), "-i", J("voz48k.wav"), "-filter_complex", ";".join(filtros), "-map", "[v]", "-map", "[a]"] +
         comun.args_video("alta", W, H) + ["-c:a", "aac", "-b:a", "256k", J("corte.mp4")])
comun.ff(["-i", J("corte.mp4"), "-vf", "scale=540:-2"] + comun.args_video("ligera", 540, 960) + ["-c:a", "aac", "-b:a", "128k", J("vista_previa.mp4")])

# palabras en la nueva línea de tiempo (cada palabra va al tramo con el que más se solapa)
palabras = comun.leer(J("palabras.json"))
inicios, acum = [], 0.0
for i, f in T:
    inicios.append(acum); acum += (F(f) - F(i)) / comun.FPS
salida, perdidas = [], []
for p in palabras:
    mejor = None
    for k, (i, f) in enumerate(T):
        s = min(p["fin"], f) - max(p["ini"], i)
        if s > 0 and (mejor is None or s > mejor[0]):
            mejor = (s, k)
    if mejor is None:
        perdidas.append(p["w"]); continue
    k = mejor[1]; i, f = T[k]
    ini = max(p["ini"], i) - F(i) / comun.FPS + inicios[k]
    fin = min(p["fin"], f) - F(i) / comun.FPS + inicios[k]
    salida.append({"w": p["w"], "ini": round(ini, 3), "fin": round(max(fin, ini + 0.05), 3)})
comun.guardar(J("palabras_corte.json"), salida)
print(f"Listo · {acum:.2f} s · {len(salida)} palabras" + (f" · quitadas: {' '.join(perdidas)}" if perdidas else ""))
print("Vista previa → vista_previa.mp4")
