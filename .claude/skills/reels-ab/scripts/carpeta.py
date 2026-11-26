"""Crea la carpeta de reels. No borra ni sobrescribe nada que ya exista.

  python carpeta.py --destino "/ruta/Reels con Claude"
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun  # noqa: F401  (consola UTF-8)

TEXTOS = {
    "Tomas": "Tus vídeos tal cual salen del móvil o la cámara. Puedes grabar en varias tomas: se unen en orden.\nNunca se modifican: Claude trabaja con copias.\n",
    "Mi estilo": "Tu identidad visual. Claude la lee antes de cada reel.\nAquí vivirá tu guía: Reglas-de-estilo.md.\n",
    "Mi estilo/referencias": "2 o 3 reels (o capturas) cuyo estilo te guste.\n",
    "Mi estilo/colores": "Una captura de tu paleta. Claude saca los códigos HEX exactos.\n",
    "Mi estilo/tipografias": "Tus fuentes en .ttf u .otf.\n",
    "Mi estilo/logos": "Tu logo y los logos de las herramientas que nombras en tus vídeos (.png o .svg con fondo transparente).\n",
    "Mi estilo/recursos": "Stickers, formas, fondos y cualquier gráfico de tu marca.\n",
    "Música": "Tu canción de fondo y tus efectos de sonido (whoosh, clics, pops, cámara, interfaz…).\nSolo se usará lo que pongas aquí.\n",
    "Videos flotantes": "Opcional: clips cortos para que floten a tu alrededor en el reel.\n",
    "Reels": "Un proyecto por reel. Dentro encontrarás el vídeo FINAL y la portada.\nLa carpeta trabajo/ de cada proyecto ocupa bastante: bórrala cuando publiques.\n",
}

ap = argparse.ArgumentParser()
ap.add_argument("--destino", required=True)
a = ap.parse_args()
for sub, texto in TEXTOS.items():
    ruta = os.path.join(a.destino, *sub.split("/"))
    os.makedirs(ruta, exist_ok=True)
    leeme = os.path.join(ruta, "LEEME.txt")
    if not os.path.exists(leeme):
        with open(leeme, "w", encoding="utf-8") as f:
            f.write(texto)
print(f"Carpeta lista → {a.destino}")
for sub in TEXTOS:
    print("  ", sub + "/")
