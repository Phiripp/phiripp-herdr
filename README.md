# phiripp-herdr

Mi configuración de [Herdr desktop](https://herdr.dev): layout Tokyo Night Glass modificado, fondo del ELT, sidebars y mods propios. Sirve para dejar otro equipo igual.

## Instalar en otro Mac

1. Instala Herdr y ábrelo una vez (crea `~/.config/herdr-app`).
2. Instala lo que usan los mods: `brew install gh fastfetch`, luego `gh auth login`.
3. Clona y corre:

   ```sh
   gh repo clone Phiripp/phiripp-herdr ~/Desktop/phiripp-herdr
   ~/Desktop/phiripp-herdr/install.sh
   ```

El script respalda lo que reemplaza en `~/.config/herdr-app/backup-<fecha>/`, no pisa una status line ni una config de fastfetch que ya existan, y al final lista lo que queda a mano.

Para guardar cambios hechos en Herdr: `./sync.sh`, revisar y commitear.

## Qué trae

| Dónde | Qué |
|---|---|
| Sidebar izquierdo | Spaces con sus agentes anidados (sin terminales), consumo de Claude (sesión, semana, Fable) |
| Sidebar derecho (`cmd-alt-b`) | Files, Changes, Git (PRs, CI, Graph), System; abajo la tarjeta de Spotify |
| Fondo | ELT en wireframe 3D (`backgrounds/elt-wire.py` lo genera) |
| Atajos | `keys.json`; destacan `cmd-z` deshacer en el prompt, `cmd-i` siguiente agente en cola, `cmd-p` buscador |
| Claude Code | status line que alimenta el widget de consumo; skills de `claude/skills.txt` |
| Terminal | banner de fastfetch que se adapta al ancho (`shell/fastfetch-banner.zsh`) |

## Mods

Propios: `claude-usage`, `panel-tabs`, `machine-top`, `spotify-panel`, `github-panel`. Leen datos con los scripts de `herdr-app/tools/`.

De terceros, con cambios locales: el layout y los mods `tokyo-*`, `git-graph` y `auto-title`. Orígenes, licencias y qué se cambió: [`third_party/README.md`](third_party/README.md).

## Notas

- El widget de consumo lee el token de Claude Code del llavero de macOS para consultar `api.anthropic.com`; nunca lo escribe ni lo renueva.
- Solo macOS: los stats, Spotify y el llavero usan herramientas del sistema.
- `claude/skills.txt` lista skills que viven en repos privados míos; si no eres yo, el instalador simplemente se las salta.
- `herdr-app/AGENTS.local.md` es la bitácora de todo lo que se cambió y por qué; Herdr se la muestra a los agentes.
