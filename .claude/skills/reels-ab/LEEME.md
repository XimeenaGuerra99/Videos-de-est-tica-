# reels-ab · Edita reels con Claude (método AB&Co)

Skill de Claude Code creada por **Andy Badillo · AB&Co**. Claude edita tus reels como una editora profesional, a partir de tus tomas y de tu identidad visual.

**Qué hace**
- Une varias tomas en orden y las pone en vertical, con el color igualado (y un toque cálido si quieres).
- Corta **a ras de la voz**: sin pausas, sin tomas falsas y sin los momentos en que miras tus notas.
- Subtítulos **palabra a palabra**, arriba, con tus colores y una palabra clave destacada por frase.
- Recorta tu silueta para poner las palabras **detrás de ti** o cambiar el fondo por un **dibujo que se traza como un plano**.
- Motion graphics con tu estilo: pastillas, listas que se marcan, pasos, logos, prompts, comentarios, mensajes, estrellas, vídeos flotantes y zooms.
- Mezcla **tu** música y **tus** efectos de sonido y deja el volumen a −14 LUFS (el de Instagram y TikTok).

## Lo que necesitas
- Una cuenta de Claude con acceso a **Claude Code** (app de escritorio, pestaña Code).
- Un ordenador Mac o Windows con unos 10 GB libres. En Mac, mejor en 1080p.

## 1 · Instalarla
Abre la pestaña Code de Claude y escríbele:

> Instala la skill que hay en este zip: Descargas/reels-ab.zip. Descomprímela en mi carpeta de skills de Claude Code (.claude/skills), comprueba que queda reels-ab/SKILL.md y avísame cuando esté lista.

Abre después una sesión nueva para que la cargue.

## 2 · Preparar el equipo (una vez)
> Usa la skill reels-ab para comprobar mi equipo. Dime qué me falta y para qué sirve cada cosa, y ayúdame a instalarlo paso a paso. Pídeme permiso antes de instalar nada.

| Programa | Para qué |
|---|---|
| ffmpeg | cortar, unir y exportar vídeo y audio |
| Python 3.10+ con PyTorch y Whisper | transcribir tu voz y recortar tu silueta |
| Node.js 18+ | montar los gráficos (HyperFrames) |
| Modelo RobustVideoMatting (~100 MB) | poner texto o fondos detrás de ti |

## 3 · Tu carpeta de reels
> Usa la skill reels-ab para crear mi carpeta de reels en [tu carpeta].

Llénala con tus tomas, tu identidad visual (referencias, colores, tipografías, logos, recursos) y tu música y efectos. Abre Claude siempre en esa carpeta.

## 4 · Editar
> Usa la skill reels-ab para editar las tomas de mi carpeta Tomas como un solo reel.

Claude te hace unas preguntas y edita en pasadas, enseñándote una vista previa en cada una. Corrígelo como a tu editora: cada nota se aplica a todo el vídeo.

## Qué incluye
- `SKILL.md`: las instrucciones que sigue Claude.
- `scripts/`: equipo, carpeta, preparar, transcribir, cortes, uniones, montar, silueta, fondo, subtitulos, graficos, componer, sonido.
- `ejemplos/`: estilo, plan de gráficos, efectos y frases de ejemplo.

## Licencias y avisos
- Skill, scripts e instrucciones: © Andy Badillo · AB&Co. Úsala gratis en tus vídeos; no la revendas.
- Herramientas que usa (se instalan aparte): ffmpeg, Whisper (MIT), PyTorch, HyperFrames y el modelo RobustVideoMatting (GPL-3.0, se descarga de su página oficial).
- Usa solo música, efectos, fuentes y logos que tengas derecho a usar.
