"""Tiempos anclados a palabras: así los gráficos y efectos siguen en su sitio aunque cambien los cortes.

  "12.4"            → 12,4 s
  "@tutorial"       → inicio de la 1.ª vez que se dice «tutorial»
  "@tutorial#2"     → inicio de la 2.ª vez
  "@tutorial>"      → final de la palabra
  "@tutorial+0.3"   → 0,3 s después de su inicio (también -0.1)
  "@paso a paso"    → inicio de una frase de varias palabras

Las palabras se buscan en subtitulos.json (texto ya corregido) si existe; si no, en palabras_corte.json.
Una palabra partida por Whisper («Higgs Field») también vale para «@higgsfield».
"""
import difflib, json, os, re, unicodedata


def _n(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return re.sub(r"[^\w]", "", "".join(c for c in t if not unicodedata.combining(c)))


def palabras_de(trabajo):
    """Lista [{w, ini, fin}] para resolver anclas: subtítulos corregidos si existen."""
    sub = os.path.join(trabajo, "subtitulos.json")
    if os.path.exists(sub):
        with open(sub, encoding="utf-8") as f:
            return [{"w": s["texto"], "ini": s["ini"], "fin": s["fin"]} for s in json.load(f)]
    with open(os.path.join(trabajo, "palabras_corte.json"), encoding="utf-8") as f:
        return json.load(f)


def _coincide(toks, i, objetivo):
    """¿Empieza en i la frase objetivo? Cada palabra objetivo puede ocupar 1 o 2 palabras transcritas."""
    j = i
    for o in objetivo:
        if j < len(toks) and toks[j] == o:
            j += 1
        elif j + 1 < len(toks) and toks[j] + toks[j + 1] == o:
            j += 2
        else:
            return None
    return j - 1


def resolver(valor, palabras):
    if isinstance(valor, (int, float)):
        return float(valor)
    v = str(valor).strip()
    if not v.startswith("@"):
        return float(v)
    m = re.match(r"^@(.+?)(?:#(\d+))?(>)?([+-]\d+(?:\.\d+)?)?$", v)
    if not m:
        raise ValueError(f"No entiendo el tiempo «{valor}»")
    frase, n, al_final, desfase = m.group(1), int(m.group(2) or 1), bool(m.group(3)), float(m.group(4) or 0)
    objetivo = [_n(x) for x in frase.split() if _n(x)]
    toks = [_n(p["w"]) for p in palabras]
    vistas = 0
    for i in range(len(toks)):
        fin = _coincide(toks, i, objetivo)
        if fin is not None:
            vistas += 1
            if vistas == n:
                base = palabras[fin]["fin"] if al_final else palabras[i]["ini"]
                return round(base + desfase, 3)
    total = sum(1 for i in range(len(toks)) if _coincide(toks, i, objetivo) is not None)
    if total:
        raise ValueError(f"«{frase}» solo aparece {total} vez/veces; pediste la vez {n}")
    parecidas = difflib.get_close_matches(objetivo[0] if objetivo else "", sorted(set(toks)), n=5, cutoff=0.6)
    raise ValueError(f"No encuentro «{frase}» en lo que se dice." + (f" ¿Quizá: {', '.join(parecidas)}?" if parecidas else ""))


def comprobar(valores, palabras):
    """Resuelve una lista de tiempos y devuelve todos los errores juntos (lista vacía si todo va bien)."""
    errores = []
    for v in valores:
        try:
            resolver(v, palabras)
        except ValueError as e:
            errores.append(f"   {v}: {e}")
    return errores


def tiempos_del_plan(plan):
    vals = [z["t"] for z in plan.get("zooms", [])]
    for e in plan.get("elementos", []):
        vals += [e[k] for k in ("ini", "fin", "t") if k in e]
        vals += [it["t"] for it in e.get("items", [])] + list(e.get("tiempos", []))
    return vals
