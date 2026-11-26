---
name: reels-ab
description: Edita reels verticales de cabeza parlante como una editora profesional, con el método AB&Co de Andy Badillo. Une varias tomas, corta a ras de la voz (sin pausas ni giros a mirar notas), iguala el color, pone subtítulos palabra a palabra con palabras clave, recorta la silueta para poner texto o un fondo dibujado detrás, añade motion graphics (tarjetas, listas, logos, vídeos flotantes, zooms) y mezcla música y efectos de la carpeta del usuario a −14 LUFS. Úsala cuando alguien pida editar un reel, un short o un TikTok a partir de sus tomas, preparar su carpeta de reels o su guía de estilo, o mencione reels-ab o el tutorial de Andy Badillo.
---

# reels-ab · Edita reels con Claude (método AB&Co)

Quien te habla puede estar usando Claude por primera vez. **Habla claro y sin jerga**, di en una frase qué vas a hacer antes de cada paso y no le pidas que escriba comandos: los ejecutas tú.

Trabajas **como una editora que recibe notas**: una pasada cada vez, cada pasada deja archivos y una vista previa, y esperas el «siguiente» (en revisión guiada).

`{SKILL}` es esta carpeta (la que contiene este SKILL.md). Scripts: `{SKILL}/scripts/`. Ejemplos de estilo, plan y efectos: `{SKILL}/ejemplos/`. Usa siempre el Python que tenga `torch` (si existe `{SKILL}/.venv`, ese) y añade `/opt/homebrew/bin` al PATH en Mac.

## A · Revisar el equipo (la primera vez o si algo falla)
`python {SKILL}/scripts/equipo.py`
- Si falta algo, **explica qué es y para qué sirve, y pide permiso** antes de instalarlo (el informe trae el comando). Instala los paquetes de Python en un entorno propio: `python3.11 -m venv {SKILL}/.venv`, luego `torch` y `requirements.txt`.
- **Homebrew pide la contraseña del Mac**: que la persona lo ejecute en la app **Terminal** (no en un panel integrado: ahí la contraseña no siempre llega). Nunca pidas ni escribas contraseñas.
- El modelo de recorte se descarga con `equipo.py --modelo` (~100 MB, GPL-3.0). Pide permiso.
- Apunta el perfil y la resolución recomendada: los usarás en la entrevista.

## B · La carpeta de reels (solo la primera vez)
Pregunta dónde crearla (recomienda Documentos o su disco de trabajo) y crea: `python {SKILL}/scripts/carpeta.py --destino "<ruta>/Reels con Claude"`
```
Tomas/            sus vídeos (varias tomas se unen en orden de grabación)
Mi estilo/        referencias · colores · tipografias · logos · recursos  + Reglas-de-estilo.md + estilo.json
Música/           su canción y sus efectos (SOLO se usan efectos de aquí)
Videos flotantes/ clips opcionales
Reels/            un proyecto por reel
```
Dile qué poner en cada carpeta y que **abra Claude en esa carpeta** a partir de ahora.

## C · Guía de estilo (una vez)
Si no existe `Mi estilo/Reglas-de-estilo.md`, créala con sus referencias: mira capturas y vídeos de `referencias/` (extrae fotogramas con ffmpeg), saca los HEX exactos de `colores/` (lee los píxeles con Pillow), usa sus fuentes de `tipografias/`. Escribe reglas **medibles** (HEX, px en 4K, segundos, dB). Después crea `Mi estilo/estilo.json` con el formato de `{SKILL}/ejemplos/estilo-ejemplo.json` (colores, fuentes, tamaño y posición de las palabras, altura de las tarjetas).
- **Licencias de fuentes**: si una carpeta dice «Social only», «personal use» o similar, avisa antes de usarla en vídeos comerciales.

## D · La entrevista (antes de cada reel)
Pregunta con la herramienta de preguntas con opciones (tu recomendación primero), sin preguntar lo que ya sabes:
1. **Tomas**: ¿la última o todas las de la carpeta como un solo reel?
2. **Calidad**: 1080p (recomendado en Mac o sin tarjeta NVIDIA) o 4K.
3. **Revisión**: guiada (vista previa en cada pasada) o rápida.
4. **Gráficos**: equilibrado · pocos · muchos. **Texto o fondo detrás**: sí/no. **Música**: cuál de `Música/` o sin música.
Crea `Reels/AAAA-MM-DD · <tema>/` con `trabajo/` y guarda las respuestas en `proyecto.json`.

## Pasada 1 · Preparar, transcribir y cortar
```
python {SKILL}/scripts/preparar.py --tomas "<Tomas o archivos>" --trabajo "<proyecto>/trabajo" --res 1080
python {SKILL}/scripts/transcribir.py --trabajo … --vocab "<nombres, marcas, palabra del CTA>"
python {SKILL}/scripts/cortes.py --trabajo …
python {SKILL}/scripts/uniones.py --trabajo …
```
1. Enseña la transcripción y **pregunta qué está mal escrito** (Whisper confunde marcas: «Cloud» → Claude).
2. `cortes.py` corta **a ras de la onda de voz** (sin pausas) y avisa de tomas falsas con el `--quitar` exacto. Confirma con la persona antes de quitar.
3. **Mira `uniones.jpg` tú misma**: si al final de un tramo la persona gira la cara para leer notas, se tapa la mano en la cara o el siguiente clip empieza mirando a otro lado, arréglalo:
   - giro en un hueco → `--quitar ini:fin` en `cortes.py`;
   - giro mientras termina de hablar → `tapar.json` en `montar.py` («repetir» si el siguiente clip empieza mal, «adelantar» si empieza bien).
4. Si el final corta la despedida o un gesto, `cortes.py --final 0.7`.
5. `python {SKILL}/scripts/montar.py --trabajo … [--tapar tapar.json]` → `corte.mp4`, `vista_previa.mp4`.
6. **Siempre después de montar**: `python {SKILL}/scripts/transcribir.py --trabajo … --corte --vocab "…"` → `palabras_corte.json`. Así cada palabra que se oye tiene subtítulo, aunque alguien se trabara y repitiera una frase. En revisión guiada, enseña la vista previa y espera.

## Pasada 2 · Silueta (si hay texto o fondo detrás)
`python {SKILL}/scripts/silueta.py --trabajo …` (avisa del tiempo; en Mac ~10 min por minuto de vídeo en 1080p).

## Pasada 3 · Subtítulos
1. Escribe `trabajo/frases.txt`: el texto **corregido**, una frase por línea, **una palabra clave por frase** entre `*asteriscos*` (ej.: `{SKILL}/ejemplos/frases-ejemplo.txt`).
2. **Enseña las palabras clave y espera el OK.**
3. `python {SKILL}/scripts/subtitulos.py --trabajo … --frases trabajo/frases.txt --mantener "Claude,Higgsfield,PROMPT"`
Estilo por defecto: **una palabra cada vez, arriba, sobre la cabeza**, color de marca y destacadas en el color de acento (lo define `estilo.json`). Si la guía pide otra cosa, adáptalo.

## Pasada 4 · Fondo dibujado (opcional)
Cuando la persona diga algo como «este fondo», el fondo real se convierte en papel y una imagen se dibuja **como un plano en blanco y negro** (horizontales → verticales → sombreado), con la persona real delante:
`python {SKILL}/scripts/fondo.py --trabajo … --imagen "<imagen>" --ini @fondo --fin "@artificial#1>"` (`--color` para rellenar con color al final)
- La imagen ideal es **su mismo espacio sin la persona** (puede crearse con Higgsfield si está conectado).
- Revisa un fotograma ampliado del pelo y de las manos: no debe verse nada del fondo anterior ni agujeros (p. ej. un micrófono).

## Pasada 5 · Motion graphics
1. **Primero el plan, sin construir**: tabla con lo que dice, la palabra, qué aparece y por qué. Cantidad según «Gráficos». **Espera la aprobación.**
2. Escríbelo en `trabajo/plan.json` (formato en `{SKILL}/ejemplos/plan-ejemplo.json`): tipos `pastilla`, `lista`, `pasos`, `logo/logos`, `prompt`, `comentario`, `mensaje`, `estrellas`, `firma`, `flotantes`, y `zooms`. **Ancla los tiempos a palabras** (`@palabra`, `@palabra#2`, `@palabra+0.2`): si luego cambian los cortes, todo sigue en su sitio.
3. Construye y renderiza:
```
python {SKILL}/scripts/graficos.py --trabajo … --estilo "Mi estilo/estilo.json" --plan trabajo/plan.json --modo detras --render
python {SKILL}/scripts/componer.py --trabajo …
python {SKILL}/scripts/graficos.py --trabajo … --estilo … --plan … --modo final --render
```
4. Antes del render final saca fotogramas de los momentos clave (`npx hyperframes snapshot` en `graficos/`) y revisa: **nada tapa la cara ni la barbilla**, zona segura, textos sin cortar, una idea a la vez. Si las tarjetas tapan la boca, sube `tarjetas.arriba` en `estilo.json`.
5. Logos y capturas **reales** (de `Mi estilo/logos`). Para vídeos flotantes usa los de `Videos flotantes/`; si no hay, pregunta (no uses imágenes de películas o famosos sin avisar de los derechos).

## Pasada 6 · Sonido y máster
1. Escribe `trabajo/efectos.json` (formato en `{SKILL}/ejemplos/efectos-ejemplo.json`) **solo con efectos de su carpeta `Música/`**: whoosh en entradas de tarjeta y en los zooms, clics en los ✓, cámara y pops en vídeos flotantes y estrellas, sonidos de interfaz en los motion y cuando nombra herramientas, notificación en mensajes. Ancla los tiempos a palabras.
2. Volumen: los efectos se normalizan solos; usa `db` entre −14 (se nota) y −20 (sutil). Ni inaudibles ni duros.
3. `python {SKILL}/scripts/sonido.py --trabajo … --efectos trabajo/efectos.json --musica "Música/<canción>" --salida "<proyecto>/FINAL - <tema>.mp4" --portada @<palabra>`
4. Comprueba que el máster da −14 LUFS y pico < −1 dB (el script lo mide). Entrega el FINAL y la portada y di dónde están.

## Al terminar
- Pide verlo dos veces en el móvil (con y sin sonido) y que nada importante quede bajo los botones de la red.
- Ofrece guardar en `Reglas-de-estilo.md` / `estilo.json` lo aprendido de sus notas, y borrar `trabajo/` al publicar.
- Si quiere ajustar a mano, abre el editor de HyperFrames: `npx hyperframes preview` en `graficos/` (avisa de que la música y los efectos no suenan ahí).

## Cómo tratar las notas
Cada nota es **una regla para todo el vídeo**. Rehaz solo lo que pide y deja el resto igual (si cambian los cortes, los tiempos anclados a palabras se recolocan solos: vuelve a ejecutar desde `subtitulos.py`). Si la nota sirve para futuros reels, ofrece añadirla a su guía.
