"""Paso 6 · Subtítulos palabra a palabra con palabras clave.

  python subtitulos.py --trabajo ".../trabajo" --frases frases.txt

frases.txt: el texto tal como debe verse (con las correcciones), una frase por línea,
y UNA palabra clave por frase entre *asteriscos* (pueden ser dos palabras: *zoom in*):
  ¿Qué pensarías si te dijera que el *100 %* de este video
  fue editado con *inteligencia artificial?*

Salida: subtitulos.json  [{"texto": "pensarías", "ini": 0.12, "fin": 0.6, "clave": false}, …]
"""
import argparse, difflib, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun
from tiempos import _n

ap = argparse.ArgumentParser()
ap.add_argument("--trabajo", required=True)
ap.add_argument("--frases", required=True)
ap.add_argument("--mantener", default="", help="palabras que conservan mayúsculas, separadas por comas (marcas, PROMPT…)")
ap.add_argument("--mayusculas", action="store_true", help="no pasar a minúsculas")
ap.add_argument("--espera", type=float, default=0.6, help="segundos que una palabra puede quedarse en pantalla tras decirla")
a = ap.parse_args()

palabras = comun.leer(os.path.join(a.trabajo, "palabras_corte.json"))
toks = []
for linea in open(a.frases, encoding="utf-8"):
    linea = linea.strip().replace("|", " ")
    if not linea:
        continue
    for trozo in re.split(r"(\*[^*]+\*)", linea):
        clave = trozo.startswith("*") and trozo.endswith("*")
        for w in trozo.strip("*").split():
            toks.append({"w": w, "clave": clave})
# une signos sueltos (100 %) a la palabra anterior
fus = []
for t in toks:
    if fus and re.fullmatch(r"[%€$]", t["w"]):
        fus[-1]["w"] += t["w"]
    else:
        fus.append(dict(t))
toks = fus

A = [_n(p["w"]) for p in palabras]
B = [_n(t["w"]) for t in toks]
sm = difflib.SequenceMatcher(a=A, b=B, autojunk=False)
asig = {}
for op, a0, a1, b0, b1 in sm.get_opcodes():
    if op == "equal" or (op == "replace" and a1 - a0 == b1 - b0):
        for k in range(a1 - a0):
            asig[b0 + k] = a0 + k
    elif op == "replace":                                  # distinto nº de palabras: reparte el tiempo
        ini, fin = palabras[a0]["ini"], palabras[a1 - 1]["fin"]
        for k in range(b1 - b0):
            asig[b0 + k] = (ini + (fin - ini) * k / (b1 - b0), ini + (fin - ini) * (k + 1) / (b1 - b0))
mantener = {_n(x) for x in a.mantener.split(",") if x.strip()}
salida = []
for k, t in enumerate(toks):
    if k not in asig:
        continue
    v = asig[k]
    ini, fin = (palabras[v]["ini"], palabras[v]["fin"]) if isinstance(v, int) else v
    texto = re.sub(r"[¿?¡!.,;:«»\"]", "", t["w"])
    if not texto:
        continue
    if not a.mayusculas and _n(texto) not in mantener and not texto.isupper():
        texto = texto.lower()
    salida.append({"texto": texto, "ini": round(ini, 3), "fin": round(fin, 3), "clave": t["clave"]})
for k, s in enumerate(salida):
    sig = salida[k + 1]["ini"] if k + 1 < len(salida) else s["fin"] + a.espera
    s["hasta"] = round(min(sig, max(s["fin"], s["ini"] + 0.25) + a.espera), 3)
comun.guardar(os.path.join(a.trabajo, "subtitulos.json"), salida)
sin = len(toks) - len(salida)
print(f"{len(salida)} palabras en pantalla · {sum(s['clave'] for s in salida)} destacadas" + (f" · {sin} sin tiempo (revisa frases.txt)" if sin else ""))
print("Destacadas:", " · ".join(s["texto"] for s in salida if s["clave"]))
