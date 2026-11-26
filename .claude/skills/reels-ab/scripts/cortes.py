"""Paso 3 · Calcula los cortes a ras de la voz: cada tramo empieza en la primera onda de la voz y
termina en la última, sin pausas ni silencios entre frases.

  python cortes.py --trabajo ".../trabajo"
  python cortes.py --trabajo ... --quitar 12.4:15.1 --quitar 30.2:31.0   (tomas falsas o giros, en segundos del vídeo unido)
  python cortes.py --trabajo ... --final 0.7                               (deja 0,7 s al final para un gesto de despedida)

Salida: tramos.json  {"tramos": [[ini, fin], …]}  y un informe de pausas quitadas y posibles tomas falsas.
"""
import argparse, os, re, sys, unicodedata
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun

ap = argparse.ArgumentParser()
ap.add_argument("--trabajo", required=True)
ap.add_argument("--umbral", type=float, default=-46, help="dB: por debajo es silencio")
ap.add_argument("--hueco", type=float, default=0.06, help="huecos más cortos que esto no se cortan")
ap.add_argument("--antes", type=float, default=0.008, help="margen antes de la primera onda")
ap.add_argument("--despues", type=float, default=0.012, help="margen tras la última onda")
ap.add_argument("--quitar", action="append", default=[], help="ini:fin a eliminar (tomas falsas, giros)")
ap.add_argument("--final", type=float, default=0.0, help="segundos extra al final del último tramo")
a = ap.parse_args()

PASO = 0.005
voz = comun.leer_audio(os.path.join(a.trabajo, "voz48k.wav"), 48000, 1)[:, 0]
n = len(voz) // 240
db = 20 * np.log10(np.sqrt((voz[: n * 240].reshape(n, 240) ** 2).mean(1)) + 1e-9)
palabras = comun.leer(os.path.join(a.trabajo, "palabras.json"))
quitar = [tuple(map(float, q.split(":"))) for q in a.quitar]
dentro_de_palabra = lambda t: any(p["ini"] + 0.03 < t < p["fin"] - 0.03 for p in palabras)
prohibido = lambda t: any(i <= t <= f for i, f in quitar)

voz_on = (db > a.umbral) & ~np.array([prohibido(i * PASO) for i in range(n)])
idx = np.where(voz_on)[0]
if not len(idx):
    sys.exit("No encuentro voz: revisa el umbral (--umbral -50).")
tramos, ini, prev = [], idx[0], idx[0]
for k in idx[1:]:
    if k - prev > 1:
        tramos.append([ini, prev]); ini = k
    prev = k
tramos.append([ini, prev])
unidos = [tramos[0]]
for t in tramos[1:]:
    hueco = (t[0] - unidos[-1][1]) * PASO
    medio = (t[0] + unidos[-1][1]) / 2 * PASO
    if (hueco <= a.hueco or dentro_de_palabra(medio)) and not any(i <= medio <= f for i, f in quitar):
        unidos[-1][1] = t[1]
    else:
        unidos.append(t)
final = []
for i0, i1 in unidos:
    if (i1 - i0) * PASO < 0.06:
        continue                                   # chasquidos sueltos
    final.append([round(max(0, i0 * PASO - a.antes), 3), round((i1 + 1) * PASO + a.despues, 3)])
final[-1][1] = round(min(final[-1][1] + a.final, len(voz) / 48000), 3)

comun.guardar(os.path.join(a.trabajo, "tramos.json"), {"tramos": final, "quitar": quitar})
total = sum(f - i for i, f in final)
print(f"{len(final)} tramos · {total:.1f} s (antes {len(voz)/48000:.1f} s)")
pausas = [(final[k][1], final[k + 1][0]) for k in range(len(final) - 1) if final[k + 1][0] - final[k][1] > 0.3]
if pausas:
    print("\nPausas quitadas (> 0,3 s):")
    for i, f in pausas:
        print(f"   {i:7.2f} → {f:7.2f}  ({f - i:.2f} s)")

# posibles tomas falsas: la misma secuencia de 3+ palabras dicha dos veces seguidas
limpia = lambda w: re.sub(r"[^\w]", "", unicodedata.normalize("NFKD", w.lower()))
toks = [limpia(p["w"]) for p in palabras]
avisos, cubiertas = [], set()
for L in range(10, 2, -1):                                  # primero las repeticiones más largas
    for i in range(len(toks) - 2 * L + 1):
        if i in cubiertas:
            continue
        for j in range(i + L, min(i + L + 3, len(toks) - L) + 1):   # el segundo intento empieza justo después (≤ 2 palabras en medio)
            if toks[i:i + L] == toks[j:j + L]:
                avisos.append((palabras[i]["ini"], palabras[j]["ini"], " ".join(p["w"] for p in palabras[i:i + L])))
                cubiertas.update(range(i, j + L))
                break
if avisos:
    print("\nPosibles tomas falsas (la frase se repite seguida). Para quitar el primer intento usa --quitar ini:fin:")
    for i, j, txt in sorted(avisos):
        print(f"   --quitar {i:.2f}:{j - 0.05:.2f}   «{txt}»")
print("\nRevisa las uniones con: python uniones.py --trabajo …  (para ver si se nota un giro a mirar notas)")
