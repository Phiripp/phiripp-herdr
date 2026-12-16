# Código de terceros

Este repo incluye copias de estos proyectos, cada uno bajo su propia licencia (los textos están en esta carpeta).

| Carpeta en `herdr-app/` | Origen | Licencia | Cambios hechos aquí |
|---|---|---|---|
| `layouts/tokyo-glass.*`, `mods/tokyo-sidebar`, `tokyo-queue`, `tokyo-next-step`, `tokyo-picker`, `tokyo-toast` | [AndyWang505/herdr-tokyo-flow](https://github.com/AndyWang505/herdr-tokyo-flow) | Apache-2.0 (ver también `NOTICE-herdr-tokyo-flow`) | Layout: fondo propio, tarjetas más oscuras, sin la tira de agentes, bloque de consumo de Claude y sidebar derecho con pestañas y tarjeta de Spotify. `tokyo-sidebar`: bajo cada space solo se listan agentes y el encabezado muestra cuántos te necesitan. |
| `mods/git-graph` | [rabeeh-ta/herdr-git-graph](https://github.com/rabeeh-ta/herdr-git-graph) v0.3.3 | MIT | Sin la consulta diaria de versiones (`update.js`), sin marco propio, y fuera de un repositorio muestra el estado vacío en vez de buscar repos (`graph.js`). |
| `mods/auto-title` | [kryptamine/herdr-auto-title](https://github.com/kryptamine/herdr-auto-title) | MIT | Ninguno. Es solo el popup instalador; el servicio se descarga aparte desde su repo. |

Los íconos de `mods/spotify-panel/*.svg` (shuffle, repeat, volume, music) vienen de [Lucide](https://lucide.dev), licencia ISC.

El resto (`claude-usage`, `panel-tabs`, `machine-top`, `spotify-panel`, `github-panel`, `herdr-app/tools/`, `herdr-app/backgrounds/`, los scripts de la raíz) es propio de este repo.
