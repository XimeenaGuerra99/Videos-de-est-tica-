"""Transcribe la voz palabra a palabra con Whisper.

  python transcribir.py --trabajo ".../trabajo" --vocab "Claude, Higgsfield, PROMPT"
      → palabras.json (tiempos del vídeo unido; sirve para decidir los cortes)
  python transcribir.py --trabajo ... --corte --vocab "…"
      → palabras_corte.json (tiempos del vídeo ya cortado). Hazlo SIEMPRE después de montar.py:
        si alguien se trabó y repitió una frase, Whisper a veces junta los dos intentos; transcribir
        el vídeo cortado garantiza que cada palabra que se oye tiene su subtítulo.
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun

ap = argparse.ArgumentParser()
ap.add_argument("--trabajo", required=True)
ap.add_argument("--corte", action="store_true", help="transcribir corte.mp4 en lugar del vídeo unido")
ap.add_argument("--idioma", default="es")
ap.add_argument("--modelo", default="turbo", help="turbo (recomendado) · medium · small")
ap.add_argument("--vocab", default="", help="nombres y marcas que deben salir bien escritos")
a = ap.parse_args()
J = lambda *p: os.path.join(a.trabajo, *p)
if a.corte:
    comun.ff(["-i", J("corte.mp4"), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", J("corte16k.wav")])
    entrada, salida = J("corte16k.wav"), J("palabras_corte.json")
else:
    entrada, salida = J("voz16k.wav"), J("palabras.json")

import whisper
dev = "cuda" if comun.dispositivo() == "cuda" else "cpu"     # en Mac, Whisper es más fiable en CPU
print(f"Transcribiendo con Whisper {a.modelo} en {dev}…", flush=True)
modelo = whisper.load_model(a.modelo, device=dev)
r = modelo.transcribe(entrada, language=a.idioma, word_timestamps=True, fp16=(dev == "cuda"),
                      initial_prompt=(f"Vocabulario: {a.vocab}." if a.vocab else None), condition_on_previous_text=False)
palabras = []
for seg in r["segments"]:
    for w in seg.get("words", []):
        texto = w["word"].strip()
        if texto:
            palabras.append({"w": texto, "ini": round(float(w["start"]), 3), "fin": round(float(w["end"]), 3),
                             "p": round(float(w.get("probability", 1)), 2)})
# Whisper a veces alarga una palabra sobre un hueco: se recorta a 1,2 s como mucho
for p in palabras:
    p["fin"] = round(min(p["fin"], p["ini"] + 1.2), 3)
comun.guardar(salida, palabras)
print(f"{len(palabras)} palabras → {os.path.basename(salida)}\n")
print(" ".join(p["w"] for p in palabras))
dudosas = [p["w"] for p in palabras if p["p"] < 0.6]
if dudosas:
    print("\nPalabras dudosas (revísalas):", ", ".join(dudosas))
