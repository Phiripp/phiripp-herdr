# Notas de este setup

- 2026-12-16: Instalado el layout **Tokyo Night Glass** desde
  https://github.com/AndyWang505/herdr-tokyo-flow (revisado completo antes de copiar).
  - `layouts/tokyo-glass.{json,jpg,svg}` y los mods `tokyo-sidebar`, `tokyo-queue`,
    `tokyo-next-step`, `tokyo-picker`, `tokyo-toast`.
  - Teclas añadidas en `keys.json` global: `cmd-i` (siguiente agente que te necesita),
    `cmd-shift-i` (volver), `cmd-shift-f` (modo focus). `cmd-p` pasó de `mod.open:picker`
    a `mod.open:tokyo-picker` (el picker del layout, clon restilizado del de Herdr).
  - NO se instaló el hook opcional de Claude Code (`tools/install-claude-hook.sh`, que
    tocaría `~/.claude/settings.json`). El repo clonado quedó en el scratchpad de la sesión.
  - `gh` (GitHub CLI) instalado y con sesión iniciada por navegador (OAuth, protocolo SSH); lo
    usan los badges de PR del layout y las pestañas PRs y CI. Los badges no salen en `main`.
- 2026-12-16: Sidebar unificado en Tokyo Glass (pedido del usuario: no quiere Spaces y Agents
  como vistas separadas).
  - `layouts/tokyo-glass.json`: se quitó el bloque `pets` (tira de agentes de `tokyo-queue`).
  - `mods/tokyo-sidebar`: bajo cada space solo salen agentes; las terminales sin agente ya no
    aparecen en el árbol (siguen en la barra de tabs). El encabezado "Spaces" muestra
    "N need you" en rojo o el total de agentes.
- 2026-12-16: Fondo nuevo en Tokyo Glass: pixel art del ELT en Cerro Armazones de noche.
  - `backgrounds/elt-8bit.png` (2880x1800) generado por `backgrounds/elt-8bit.py` (Python sin
    dependencias; dibuja a 480x300 y escala 6x). Para ajustar el dibujo, editar el script y
    volver a correrlo: `python3 elt-8bit.py elt-8bit.png`.
  - `layouts/tokyo-glass.json`: `background` raíz apunta al PNG; las dos tarjetas pasaron de
    `#1a1b26cc` a `#0d0e16a6` (más oscuras y más transparentes, para que se vea el dibujo).
    El fondo anterior sigue en `layouts/tokyo-glass.jpg`.
- 2026-12-16: El fondo pixel art se reemplazó por un plano técnico 3D del ELT (referencia del
  usuario: la gráfica de hack.platan.us/26-cl, wireframe de neón sobre negro).
  - `backgrounds/elt-wire.py` modela cúpula, puertas, telescopio y planta del sitio, y escribe
    `elt-wire.svg`; se convierte con `sips -s format png elt-wire.svg --out elt-blueprint.png`.
  - Herdr guarda la imagen de fondo en caché por ruta: tras regenerarla hay que cambiarle el
    nombre al PNG (y la ruta en `layouts/tokyo-glass.json`) para que la recargue.
  - El pixel art anterior sigue en `backgrounds/elt-8bit.png`.
- 2026-12-16: Widget de consumo de Claude en el sidebar de Tokyo Glass, encima de Settings.
  - `mods/claude-usage` (bloque `usage` en `layouts/tokyo-glass.json`) lee
    `data/claude-usage/usage.json` y dibuja una barra por límite; ámbar desde 70%, rojo desde 90%.
  - Los datos los escribe `tools/claude-usage-statusline.py`, registrado como `statusLine` en
    `~/.claude/settings.json` (respaldo: `settings.json.bak-20261216`). No imprime nada, así
    que la status line de Claude Code sigue vacía. Solo se actualiza mientras hay una sesión de
    Claude Code respondiendo.
  - La fila de Fable (límite semanal por modelo) no viene por la status line. La trae
    `tools/claude-usage-fetch.py`, que el mod ejecuta al cargar y cada 5 minutos: lee el token
    de acceso de Claude Code del llavero de macOS (ítem "Claude Code-credentials", autorizado
    por el usuario) y consulta `api.anthropic.com/api/oauth/usage`. Nunca renueva el token ni
    lo escribe; si está vencido no hace nada. El script de la status line mezcla sus dos filas
    en el archivo sin borrar las demás. Clic en el título "Claude usage" fuerza una consulta.
    El bloque `usage` mide 134 px (tres filas).
- 2026-12-16: Sidebar derecho en Tokyo Glass. El nodo `panel` (antes oculto dentro de la tarjeta
  del editor) ahora es la tercera tarjeta flotante de la raíz, con el mismo fondo, borde y radio
  que el sidebar izquierdo; 340 px, redimensionable. Contiene el stack `panel-body` (hoy `files`
  y `changes`). Para agregar un mod: un `block` más dentro de `panel-body`; su pestaña aparece
  sola en `mods/panel-tabs` (cabecera del stack), con nombre tomado de `title` o del `id`.
  `cmd-alt-b` lo muestra/oculta (`layout.toggle:panel`); la × de la cabecera lo oculta.
  En esta versión `"header": "tabs"` no es válido en un stack: la cabecera debe ser
  `{ "content": { "mod": ... }, "height": n }`. Respaldo previo en el scratchpad de la sesión.
- 2026-12-16: Pestañas del sidebar derecho (`panel-body`): files, changes (ambos con `props.bare`
  para no dibujar marco propio), graph, system, spotify.
  - `graph` = mod de terceros `git-graph` (rabeeh-ta/herdr-git-graph v0.3.3), con dos cambios
    locales: `CHECK = false` en `update.js` (sin consulta diaria a GitHub) y sin marco propio en
    la raíz de `graph.js`. Doble clic en una etiqueta de rama hace checkout sin confirmar.
  - `system` = mod propio `machine-top`; lee `tools/machine-stats.py` cada 3 s solo si la pestaña
    está a la vista (prop `block` = id del bloque).
  - `spotify` = mod propio `spotify-panel`; controla la app de Spotify con `tools/spotify.jxa`
    (osascript), carátulas en `data/spotify-panel/art` (12 más nuevas). Mismo prop `block`.
  - `auto-title` (kryptamine): solo el popup (`cmd-alt-t`). Su instalador descarga un binario y
    un LaunchAgent; NO se ejecutó, queda a decisión del usuario.
  - `cmd-z` en terminales envía ctrl+_ (deshacer en Claude Code y zsh).
  - `herdr-app check` solo prueba el primer render; para probar un render con datos, sembrar
    estado bajo `checking()` temporalmente.
- 2026-12-16 (tarde): reordenado el sidebar derecho. `panel` ahora es una columna sin fondo con
  dos tarjetas: `panel-card` (stack `panel-body`: files, changes, graph, prs, ci, system) y
  `spotify-card` (398 px, siempre visible mientras el sidebar esté abierto; sin volumen).
  - `machine-top`: las listas de procesos se abren al hacer clic en CPU o Memory.
  - `git-graph`: cambio local en `scan()` para que fuera de un repo muestre el estado vacío en
    vez de la lista "Manygit" de repos bajo la carpeta.
  - `github-panel` (propio, `props.view` = "prs" | "ci") lee `tools/github-panel.py` vía gh.
    "Resolve with agent" y "Fix" abren una pestaña `claude` con `tab.new {folder, argv, task}`;
    el prompt le pide al agente preguntar antes de hacer push o responder en GitHub. Los clones
    locales se buscan bajo ~/Desktop (4 niveles).
  - Skills del usuario clonadas en `~/.claude/skills/`: claude-delegate, pr-review, pr-maker,
    commiteador, commit-review (repos privados Phiripp/*; `git pull` en cada una para actualizar).
- 2026-12-16 (más tarde): pestañas del sidebar derecho = files, changes, git, system. `git` es una
  columna con el stack anidado `git-body` (prs, ci, graph) y `panel-tabs` como cabecera con
  `props.stack`. `github-panel` usa `props.path` (pares [stack, hijo]) para saber si está a la
  vista. Preferencias del usuario: sin tooltips en los mods propios; en listas de consumo la
  barra llena significa 100% del total de la máquina, no el mayor de la lista.
- 2026-12-16: toda esta configuración está versionada en `~/Desktop/phiripp-herdr`
  (GitHub: Phiripp/phiripp-herdr). Tras cambiar algo aquí: `./sync.sh` en ese repo,
  revisar y commitear. `install.sh` la replica en otro Mac. Un mod nuevo hay que sumarlo creando
  su carpeta en `herdr-app/mods/` del repo antes de sincronizar.
