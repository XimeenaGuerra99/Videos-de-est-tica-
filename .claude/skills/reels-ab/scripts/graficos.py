"""Paso 7 · Genera las composiciones HyperFrames y (con --render) las renderiza.

  python graficos.py --trabajo ".../trabajo" --estilo estilo.json --plan plan.json --modo detras --render
      → trabajo/detras.mov  (palabras de arriba con transparencia; van detrás de la persona)
  python componer.py --trabajo ...                     → graficos/assets/base.mp4
  python graficos.py --trabajo ... --estilo ... --plan ... --modo final --render
      → trabajo/video_final.mp4  (base + zooms + tarjetas)

Todas las medidas del estilo están en px de 4K (2160×3840); en 1080p se dividen entre 2 solas.
Los tiempos del plan aceptan segundos o palabras (@palabra, @palabra#2, @palabra+0.2, @palabra>). Ver plan-ejemplo.json.
"""
import argparse, html, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun
from tiempos import resolver, palabras_de, comprobar, tiempos_del_plan

ap = argparse.ArgumentParser()
ap.add_argument("--trabajo", required=True)
ap.add_argument("--estilo", required=True)
ap.add_argument("--plan", default="")
ap.add_argument("--modo", choices=["detras", "final"], required=True)
ap.add_argument("--render", action="store_true")
a = ap.parse_args()
J = lambda *p: os.path.join(a.trabajo, *p)
G = os.path.abspath(os.path.join(a.trabajo, "..", "graficos"))
for d in ("compositions", "assets/fuentes", "assets/img", "assets/clips"):
    os.makedirs(os.path.join(G, d), exist_ok=True)
info = comun.leer(J("tomas.json"))
W, H = info["ancho"], info["alto"]
S = W / 2160
px = lambda n: f"{round(n * S)}px"
DUR = round(comun.sonda(J("corte.mp4"))["duracion"], 3)
palabras = palabras_de(a.trabajo)
T = lambda v: resolver(v, palabras)
estilo = comun.leer(a.estilo)
base_estilo = os.path.dirname(os.path.abspath(a.estilo))
plan = comun.leer(a.plan) if a.plan else {"elementos": [], "zooms": []}
_errores = comprobar(tiempos_del_plan(plan), palabras) if a.modo == "final" else []
if _errores:
    sys.exit("Hay tiempos del plan que no encuentro (corrígelos en plan.json):\n" + "\n".join(_errores))
C = {"palabra": "#F8EF9A", "clave": "#F2A7F1", "acento": "#6A1538", "tarjeta": "#FAF9F5", "texto": "#252525", "brillo": "#F2A7F1"}
C.update(estilo.get("colores", {}))
SUB = {"tamano": 250, "arriba": 690, "alto": 320}
SUB.update(estilo.get("subtitulos", {}))
TOP = estilo.get("tarjetas", {}).get("arriba", 2470)
NL = "\n"


def ruta(p):
    return p if os.path.isabs(p) else os.path.join(base_estilo, p)


def copiar(p, carpeta="img"):
    origen = ruta(p)
    nombre = os.path.basename(origen).replace(" ", "_")
    destino = os.path.join(G, "assets", carpeta, nombre)
    if not os.path.exists(destino) or os.path.getsize(destino) != os.path.getsize(origen):
        shutil.copy2(origen, destino)
    return f"assets/{carpeta}/{nombre}"


fuentes = []
for rol in ("palabras", "titulos", "texto", "mano"):
    p = estilo.get("fuentes", {}).get(rol)
    if p:
        fmt = "opentype" if p.lower().endswith(".otf") else "truetype"
        fuentes.append(f'@font-face {{ font-family: "ab-{rol}"; src: url("{copiar(p, "fuentes")}") format("{fmt}"); }}')
FUENTES = NL.join("        " + f for f in fuentes)
F_PAL = '"ab-palabras", "ab-titulos", system-ui, sans-serif'
F_TIT = '"ab-titulos", system-ui, sans-serif'
F_TXT = '"ab-texto", system-ui, sans-serif'
F_MANO = '"ab-mano", cursive'
REBOTE = """        const rb = (v, f, r, fr, t) => v * f * Math.sin(r * t * 2 * Math.PI) / Math.exp(fr * t);
        const REB = (f = 0.07, ll = 0.3) => (p) => { const tot = ll + 0.8, t = p * tot; if (t < ll) { const u = t / ll; return u * u; } return 1 + rb(2 / ll, f, 2.5, 5, t - ll); };"""


def escribir(nombre, texto):
    with open(os.path.join(G, nombre), "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)


def compo(id_, estilo_css, cuerpo, js, tl):
    return f"""<!doctype html>
<html lang="es"><head><meta charset="UTF-8" /></head>
  <body>
    <template>
      <style>
{FUENTES}
{estilo_css}
      </style>
      <div id="{id_}-root" data-composition-id="{id_}" data-width="{W}" data-height="{H}" data-duration="{DUR}">
{cuerpo}
      </div>
      <script>
{REBOTE}
        const {tl} = gsap.timeline({{ paused: true }});
{js}
        window.__timelines["{id_}"] = {tl};
      </script>
    </template>
  </body>
</html>
"""


# ───────── capa DETRÁS: una palabra cada vez, arriba ─────────
def capa_detras():
    subs = comun.leer(J("subtitulos.json"))
    cuerpo, js = [], []
    for k, s in enumerate(subs):
        cls = "pal clave" if s["clave"] else "pal"
        cuerpo.append(f'        <div id="p{k}" class="hueco clip" data-start="{s["ini"]:.3f}" data-duration="{max(s["hasta"] - s["ini"], 0.08):.3f}" data-track-index="1"><span class="{cls}">{html.escape(s["texto"])}</span></div>')
        js.append(f'        dtl.fromTo("#p{k} .pal", {{ opacity: 0, scale: .88, y: {round(18*S)} }}, {{ opacity: 1, scale: 1, y: 0, duration: 0.12, ease: "power2.out" }}, {s["ini"]:.3f});')
    css = f"""        #detras-root {{ position: absolute; inset: 0; }}
        #detras-root .hueco {{ position: absolute; left: {px(80)}; right: {px(80)}; top: {px(SUB['arriba'])}; height: {px(SUB['alto'])}; display: flex; align-items: center; justify-content: center; }}
        #detras-root .pal {{ display: inline-block; font-family: {F_PAL}; font-weight: 700; font-size: {px(SUB['tamano'])}; line-height: 1; letter-spacing: -.02em; white-space: nowrap; color: {C['palabra']};
              text-shadow: 0 0 {px(50)} {C['palabra']}55, 0 {px(12)} {px(30)} rgba(0,0,0,.35); }}
        #detras-root .pal.clave {{ color: {C['clave']}; text-shadow: 0 0 {px(60)} {C['clave']}88, 0 {px(12)} {px(30)} rgba(0,0,0,.35); }}"""
    escribir("compositions/detras.html", compo("detras", css, NL.join(cuerpo), NL.join(js), "dtl"))
    return f'      <div id="detras-host" class="capa" data-composition-id="detras" data-composition-src="compositions/detras.html" data-start="0" data-duration="{DUR}" data-track-index="1" data-width="{W}" data-height="{H}"></div>'


# ───────── capa de GRÁFICOS ─────────
def capa_graficos():
    cuerpo, js, extra = [], [], []

    def tarjeta(id_, ini, fin, html_):
        cuerpo.append(f'        <div id="{id_}" class="g clip" data-start="{ini:.3f}" data-duration="{fin - ini:.3f}" data-track-index="1"><div class="in">{html_}</div></div>')
        js.append(f'        gtl.fromTo("#{id_} > .in", {{ opacity: 0, y: {round(110*S)}, scale: .9 }}, {{ opacity: 1, y: 0, scale: 1, duration: 1.1, ease: REB(0.07) }}, {ini:.3f});')
        js.append(f'        gtl.fromTo("#{id_} > .in", {{ filter: "blur({round(20*S)}px)" }}, {{ filter: "blur(0px)", duration: 0.35, ease: "power2.out" }}, {ini:.3f});')
        if fin < DUR - 0.05:
            js.append(f'        gtl.to("#{id_} > .in", {{ opacity: 0, y: {-round(40*S)}, scale: .96, duration: 0.22, ease: "power2.in", overwrite: "auto" }}, {fin - 0.22:.3f});')

    def libre(id_, ini, fin, html_):
        cuerpo.append(f'        <div id="{id_}" class="fs clip" data-start="{ini:.3f}" data-duration="{fin - ini:.3f}" data-track-index="1"><div class="in">{html_}</div></div>')

    for n, e in enumerate(plan.get("elementos", [])):
        tipo, id_ = e["tipo"], f"e{n}"
        ini, fin = T(e["ini"]), T(e.get("fin", DUR))
        fin = min(fin, DUR)
        esc = lambda x: html.escape(str(x))
        if tipo == "pastilla":
            tarjeta(id_, ini, fin, f'<div class="pastilla"><span class="chispa">✦</span><b>{esc(e["texto"])}</b><span>{esc(e.get("sub", ""))}</span></div>')
        elif tipo == "lista":
            filas = "".join(f'<div id="{id_}r{k}" class="fila"><span id="{id_}c{k}" class="ok">✓</span><span>{esc(it["texto"])}</span></div>' for k, it in enumerate(e["items"]))
            tarjeta(id_, ini, fin, f'<div class="tarjeta lista"><div class="cab"><span class="mano">{esc(e.get("mano", ""))}</span><b>{esc(e.get("titulo", ""))}</b></div>{filas}</div>')
            for k, it in enumerate(e["items"]):
                t = T(it["t"])
                js.append(f'        gtl.fromTo("#{id_}r{k}", {{ opacity: .25, x: {-round(40*S)} }}, {{ opacity: 1, x: 0, duration: 0.5, ease: "power3.out" }}, {t - 0.03:.3f});')
                js.append(f'        gtl.fromTo("#{id_}c{k}", {{ scale: 0 }}, {{ scale: 1, duration: 1.1, ease: REB(0.045) }}, {t:.3f});')
        elif tipo == "pasos":
            n_ = len(e["tiempos"])
            bolas = '<span class="barra"></span>'.join(f'<span id="{id_}b{k}" class="bola"><i>{k+1}</i><b id="{id_}k{k}">✓</b></span>' for k in range(n_))
            tarjeta(id_, ini, fin, f'<div class="tarjeta pasos"><div class="cab"><span class="mano">{esc(e.get("mano", ""))}</span><b>{esc(e.get("titulo", ""))}</b></div><div class="bolas">{bolas}</div></div>')
            for k, tt in enumerate(e["tiempos"]):
                t = T(tt)
                js.append(f'        gtl.to("#{id_}b{k} i", {{ opacity: 0, duration: 0.1 }}, {t:.3f});')
                js.append(f'        gtl.fromTo("#{id_}k{k}", {{ scale: 0, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 1.1, ease: REB(0.045) }}, {t:.3f});')
        elif tipo in ("logo", "logos"):
            imgs = e.get("logos") or [e["logo"]]
            logos = '<span class="por">×</span>'.join(f'<img class="logo" src="{copiar(p)}" alt="">' for p in imgs)
            tarjeta(id_, ini, fin, f'<div class="tarjeta logos">{logos}<div class="txt"><b>{esc(e.get("titulo", ""))}</b><span>{esc(e.get("sub", ""))}</span></div></div>')
        elif tipo == "prompt":
            tarjeta(id_, ini, fin, f'<div class="tarjeta chat"><span class="av">{esc(e.get("avatar", "AB"))}</span><div><span class="etq">{esc(e.get("etiqueta", "prompt"))}</span><span id="{id_}t" class="esc"></span></div></div>')
            t0, texto = T(e.get("t", e["ini"])) + 0.2, e["texto"]
            js.append(f'        gtl.call(() => {{ document.getElementById("{id_}t").textContent = ""; }}, null, {ini + 0.01:.3f});')
            for k in range(1, len(texto) + 1):
                js.append(f'        gtl.call(() => {{ document.getElementById("{id_}t").textContent = {texto[:k]!r}; }}, null, {t0 + k * 0.035:.3f});'.replace("'", '"'))
        elif tipo == "comentario":
            tarjeta(id_, ini, fin, f'<div class="cta"><div class="tarjeta caja"><span class="av">{esc(e.get("avatar", "AB"))}</span><span class="campo"><span id="{id_}ph" class="ph">{esc(e.get("placeholder", "Añade un comentario…"))}</span><span id="{id_}t"></span><span class="cursor">|</span></span><span class="enviar">➤</span></div><span id="{id_}f" class="flecha">↓</span></div>')
            t0, texto = T(e.get("t", e["ini"])), e["texto"]
            js.append(f'        gtl.call(() => {{ document.getElementById("{id_}t").textContent = ""; }}, null, {ini + 0.01:.3f});')
            js.append(f'        gtl.to("#{id_}ph", {{ opacity: 0, duration: 0.1 }}, {t0 - 0.03:.3f});')
            for k in range(1, len(texto) + 1):
                js.append(f'        gtl.call(() => {{ document.getElementById("{id_}t").textContent = {texto[:k]!r}; }}, null, {t0 + (k - 1) * 0.06:.3f});'.replace("'", '"'))
            js.append(f'        gtl.fromTo("#{id_}f", {{ y: 0 }}, {{ y: {round(40*S)}, duration: 0.35, yoyo: true, repeat: 5, ease: "sine.inOut" }}, {t0 + 0.4:.3f});')
        elif tipo == "mensaje":
            icono = f'<img src="{copiar(e["icono"])}" alt="">' if e.get("icono") else "✓"
            tarjeta(id_, ini, fin, f'<div class="tarjeta mensaje"><span class="ic">{icono}</span><div class="txt"><b>{esc(e.get("usuario", ""))}</b><span>{esc(e["texto"])}</span></div><span class="ahora">ahora</span></div>')
        elif tipo == "estrellas":
            imgs = "".join(f'<img id="{id_}s{k}" class="estrella" src="{copiar(p)}" alt="">' for k, p in enumerate(e["imagenes"][:3]))
            libre(id_, ini, fin, imgs)
            for k, (x, y, r) in enumerate([(-760, -80, -25), (760, -160, 20), (640, 260, 35)][:len(e["imagenes"])]):
                js.append(f'        gtl.fromTo("#{id_}s{k}", {{ x: 0, y: 0, scale: 0, rotation: 0, opacity: 1 }}, {{ x: {round(x*S)}, y: {round(y*S)}, scale: 1, rotation: {r}, duration: 1.1, ease: REB(0.045) }}, {ini + k * 0.08:.3f});')
                js.append(f'        gtl.to("#{id_}s{k}", {{ scale: 0, opacity: 0, duration: 0.2, overwrite: "auto" }}, {fin - 0.2:.3f});')
        elif tipo == "firma":
            extras = "".join(f'<img id="{id_}x{k}" class="mini" src="{copiar(p)}" alt="">' for k, p in enumerate(e.get("extras", [])[:2]))
            libre(id_, ini, fin, f'<img id="{id_}i" class="firma" src="{copiar(e["imagen"])}" alt="">{extras}')
            js.append(f'        gtl.fromTo("#{id_}i", {{ scale: 0, rotation: -120, opacity: 0 }}, {{ scale: 1, rotation: 0, opacity: 1, duration: 1.1, ease: REB(0.045) }}, {ini + 0.05:.3f});')
            for k, x in enumerate((-420, 420)[:len(e.get("extras", []))]):
                js.append(f'        gtl.fromTo("#{id_}x{k}", {{ scale: 0, x: 0, y: 0 }}, {{ scale: 1, x: {round(x*S)}, y: {round(-100*S)}, rotation: {-20 if k == 0 else 25}, duration: 1.1, ease: REB(0.045) }}, {ini + 0.25 + k * 0.1:.3f});')
        elif tipo == "flotantes":
            pos_h = [(40, 1480, -6), (1480, 1400, 5)]; pos_v = [(70, 2180, 4), (1670, 2120, -5)]
            ih = iv = 0
            for k, c in enumerate(e["clips"][:4]):
                origen = ruta(c["archivo"]); i_ = comun.sonda(origen)
                horizontal = i_["ancho"] > i_["alto"]
                if horizontal and ih < 2:
                    x, y, r = pos_h[ih]; ih += 1; cw, ch = 640, 360
                else:
                    x, y, r = pos_v[iv % 2]; iv += 1; cw, ch = 420, 747
                destino = os.path.join(G, "assets", "clips", f"{id_}_{k}.mp4")
                comun.ff(["-ss", str(c.get("desde", 0)), "-t", f"{fin - ini + 0.3:.2f}", "-i", origen, "-an", "-vf",
                          f"scale={round(cw*S*1.5)//2*2}:{round(ch*S*1.5)//2*2}:force_original_aspect_ratio=increase,crop={round(cw*S*1.5)//2*2}:{round(ch*S*1.5)//2*2},fps={comun.FPS}",
                          "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", destino])
                extra.append(f'        <div id="{id_}f{k}" class="flota" style="left:{px(x)};top:{px(y)};width:{px(cw)};height:{px(ch)}"><video id="{id_}v{k}" class="clip" src="assets/clips/{id_}_{k}.mp4" muted playsinline data-start="{ini:.3f}" data-duration="{fin - ini:.3f}" data-track-index="{5 + k}"></video></div>')
                t = ini + 0.05 + k * 0.15
                js.append(f'        gtl.fromTo("#{id_}f{k}", {{ opacity: 0, scale: .4, rotation: {r * 3} }}, {{ opacity: 1, scale: 1, rotation: {r}, duration: 1.1, ease: REB(0.045) }}, {t:.3f});')
                js.append(f'        gtl.fromTo("#{id_}f{k}", {{ y: 0 }}, {{ y: {-round(46*S)}, duration: 1.3, yoyo: true, repeat: 2, ease: "sine.inOut" }}, {t + 0.9:.3f});')
                js.append(f'        gtl.to("#{id_}f{k}", {{ opacity: 0, scale: .7, duration: 0.25, overwrite: "auto" }}, {fin - 0.25:.3f});')
        else:
            print(f"Aviso: tipo de elemento desconocido «{tipo}» (se ignora)")

    css = f"""        #graficos-root {{ position: absolute; inset: 0; font-family: {F_TXT}; color: {C['texto']}; }}
        #graficos-root .g {{ position: absolute; left: 0; right: 0; top: {px(TOP)}; display: flex; justify-content: center; }}
        #graficos-root .fs {{ position: absolute; inset: 0; }}
        #graficos-root .in {{ display: block; position: relative; }}
        #graficos-root .fs > .in {{ position: absolute; inset: 0; }}
        #graficos-root .tarjeta {{ position: relative; background: {C['tarjeta']}; border-radius: {px(48)}; box-shadow: 0 0 {px(80)} {C['brillo']}99, 0 {px(50)} {px(110)} {px(-40)} rgba(0,0,0,.5); }}
        #graficos-root .mano {{ font-family: {F_MANO}; font-size: {px(110)}; color: {C['acento']}; line-height: .9; }}
        #graficos-root .cab {{ display: flex; align-items: baseline; gap: {px(26)}; margin-bottom: {px(16)}; }}
        #graficos-root .cab b {{ font-family: {F_TIT}; font-weight: 700; font-size: {px(92)}; letter-spacing: -.02em; }}
        #graficos-root .pastilla {{ display: flex; align-items: center; gap: {px(30)}; padding: {px(34)} {px(76)} {px(34)} {px(56)}; border-radius: 999px; background: {C['acento']}e0; border: {px(3)} solid {C['brillo']}; box-shadow: 0 0 {px(80)} {C['brillo']}88; color: {C['tarjeta']}; }}
        #graficos-root .pastilla .chispa {{ font-size: {px(100)}; color: {C['palabra']}; }}
        #graficos-root .pastilla b {{ font-family: {F_TIT}; font-weight: 700; font-size: {px(140)}; letter-spacing: -.02em; }}
        #graficos-root .pastilla span:last-child {{ font-size: {px(70)}; }}
        #graficos-root .lista {{ width: {px(1400)}; padding: {px(40)} {px(70)} {px(50)}; }}
        #graficos-root .fila {{ display: flex; align-items: center; gap: {px(28)}; padding: {px(8)} 0; font-family: {F_TIT}; font-weight: 700; font-size: {px(94)}; }}
        #graficos-root .ok {{ width: {px(96)}; height: {px(96)}; border-radius: 50%; display: grid; place-items: center; font-size: {px(64)}; background: {C['clave']}; color: {C['acento']}; }}
        #graficos-root .pasos {{ width: {px(1500)}; padding: {px(40)} {px(70)} {px(54)}; }}
        #graficos-root .bolas {{ display: flex; align-items: center; }}
        #graficos-root .bola {{ position: relative; width: {px(170)}; height: {px(170)}; border-radius: 50%; border: {px(8)} solid {C['acento']}40; display: grid; place-items: center; }}
        #graficos-root .bola i {{ font-style: normal; font-family: {F_TIT}; font-weight: 700; font-size: {px(84)}; color: {C['acento']}; }}
        #graficos-root .bola b {{ position: absolute; inset: 0; display: grid; place-items: center; font-size: {px(96)}; color: {C['acento']}; background: {C['clave']}; border-radius: 50%; opacity: 0; }}
        #graficos-root .barra {{ flex: 1; height: {px(10)}; border-radius: {px(5)}; background: {C['acento']}30; margin: 0 {px(26)}; display: block; }}
        #graficos-root .logos {{ display: flex; align-items: center; gap: {px(40)}; padding: {px(44)} {px(80)} {px(44)} {px(50)}; }}
        #graficos-root .logo {{ width: {px(230)}; height: {px(230)}; border-radius: {px(56)}; object-fit: contain; display: block; }}
        #graficos-root .por {{ font-family: {F_TIT}; font-weight: 700; font-size: {px(110)}; color: {C['acento']}; }}
        #graficos-root .txt {{ display: flex; flex-direction: column; }}
        #graficos-root .txt b {{ font-family: {F_TIT}; font-weight: 700; font-size: {px(84)}; letter-spacing: -.02em; }}
        #graficos-root .txt span {{ font-size: {px(64)}; color: {C['acento']}; }}
        #graficos-root .chat {{ width: {px(1700)}; display: flex; align-items: center; gap: {px(40)}; padding: {px(40)} {px(50)}; border-radius: {px(64)}; }}
        #graficos-root .chat .etq {{ display: block; font-size: {px(54)}; letter-spacing: .12em; text-transform: uppercase; color: {C['acento']}; }}
        #graficos-root .chat .esc {{ display: block; font-family: {F_TIT}; font-size: {px(86)}; min-height: {px(100)}; }}
        #graficos-root .av {{ flex: none; width: {px(160)}; height: {px(160)}; border-radius: 50%; display: grid; place-items: center; background: {C['acento']}; color: {C['clave']}; font-family: {F_TIT}; font-weight: 700; font-size: {px(64)}; }}
        #graficos-root .cta {{ display: flex; flex-direction: column; align-items: center; gap: {px(24)}; }}
        #graficos-root .caja {{ width: {px(1660)}; height: {px(240)}; border-radius: 999px; display: flex; align-items: center; gap: {px(40)}; padding: 0 {px(50)}; }}
        #graficos-root .campo {{ flex: 1; position: relative; font-family: {F_TIT}; font-weight: 700; font-size: {px(108)}; white-space: nowrap; }}
        #graficos-root .ph {{ position: absolute; left: 0; top: 50%; transform: translateY(-50%); opacity: .45; font-weight: 500; font-size: {px(82)}; }}
        #graficos-root .cursor, #graficos-root .enviar {{ color: {C['acento']}; }}
        #graficos-root .enviar {{ font-size: {px(100)}; }}
        #graficos-root .flecha {{ font-family: {F_TIT}; font-weight: 700; font-size: {px(200)}; line-height: 1; color: {C['acento']}; text-shadow: 0 0 {px(40)} {C['tarjeta']}, 0 0 {px(80)} {C['brillo']}; display: block; }}
        #graficos-root .mensaje {{ width: {px(1600)}; display: flex; align-items: center; gap: {px(40)}; padding: {px(44)} {px(60)}; border-radius: {px(64)}; }}
        #graficos-root .mensaje .ic {{ width: {px(170)}; height: {px(170)}; border-radius: 50%; background: {C['clave']}; display: grid; place-items: center; font-size: {px(90)}; color: {C['acento']}; }}
        #graficos-root .mensaje .ic img {{ width: {px(120)}; height: auto; }}
        #graficos-root .ahora {{ align-self: flex-start; font-size: {px(56)}; opacity: .5; }}
        #graficos-root .estrella {{ position: absolute; left: {px(930)}; top: {px(700)}; width: {px(300)}; height: auto; filter: drop-shadow(0 0 {px(40)} {C['brillo']}); }}
        #graficos-root .firma {{ position: absolute; left: {px(870)}; top: {px(TOP)}; width: {px(420)}; height: auto; filter: drop-shadow(0 0 {px(60)} {C['brillo']}); }}
        #graficos-root .mini {{ position: absolute; left: {px(990)}; top: {px(TOP + 120)}; width: {px(180)}; height: auto; }}
        #graficos-root .flota {{ position: absolute; border-radius: {px(44)}; overflow: hidden; border: {px(10)} solid {C['tarjeta']}; box-shadow: 0 0 {px(70)} {C['brillo']}bb; opacity: 0; }}
        #graficos-root .flota video {{ width: 100%; height: 100%; object-fit: cover; display: block; }}"""
    escribir("compositions/graficos.html", compo("graficos", css, NL.join(cuerpo + extra), NL.join(js), "gtl"))
    return f'      <div id="graficos-host" class="capa" data-composition-id="graficos" data-composition-src="compositions/graficos.html" data-start="0" data-duration="{DUR}" data-track-index="2" data-width="{W}" data-height="{H}"></div>'


def indice(cuerpo, fondo, zoom_js):
    escribir("index.html", f"""<!doctype html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: {fondo}; }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
      #zoom {{ position: absolute; inset: 0; transform-origin: 50% 30%; }}
      #base {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
      .capa {{ position: absolute; inset: 0; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="{W}" data-height="{H}">
{cuerpo}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
{zoom_js}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
""")


npx = comun.herramienta("npx") or "npx"
if a.modo == "detras":
    indice(capa_detras(), "transparent", "")
    salida = J("detras.mov"); extra = ["--format", "mov"]
else:
    if not os.path.exists(os.path.join(G, "assets", "base.mp4")):
        sys.exit("Falta graficos/assets/base.mp4: ejecuta antes  python componer.py --trabajo …")
    video = f'      <div id="zoom"><video id="base" class="clip" src="assets/base.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{DUR}" data-track-index="0"></video></div>'
    zjs, actual = [], plan.get("zoom_inicial", 1.06)
    if actual != 1:
        zjs.append(f'      tl.fromTo("#zoom", {{ scale: {actual} }}, {{ scale: 1, duration: 1.4, ease: "power3.out" }}, 0);'); actual = 1
    for z in plan.get("zooms", []):
        t = T(z["t"])
        zjs.append(f'      tl.fromTo("#zoom", {{ scale: {actual} }}, {{ scale: {z["a"]}, duration: {z.get("dur", 0.6)}, ease: "{z.get("curva", "power2.inOut")}" }}, {t:.3f});')
        actual = z["a"]
    indice(video + NL + capa_graficos(), C["acento"], NL.join(zjs))
    salida = J("video_final.mp4"); extra = []
print(f"Composición «{a.modo}» lista en {G}")
if a.render:
    env = dict(os.environ, PATH=os.path.dirname(npx) + os.pathsep + os.environ.get("PATH", ""))
    chk = subprocess.run([npx, "-y", "hyperframes", "check", "."], cwd=G, capture_output=True, text=True, env=env)
    errores = [l for l in chk.stdout.splitlines() if "✗" in l and "contrast" not in l.lower() and "occluded" not in l and "overlap" not in l]
    if errores:
        print("Avisos de la comprobación:\n" + "\n".join(errores[:8]))
    print("Renderizando… (varios minutos)", flush=True)
    r = subprocess.run([npx, "-y", "hyperframes", "render", ".", "-o", salida] + extra, cwd=G, capture_output=True, text=True, env=env)
    if r.returncode != 0 or not os.path.exists(salida):
        sys.exit("El render falló:\n" + (r.stderr or r.stdout)[-1500:])
    print(f"Listo → {salida}")
