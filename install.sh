#!/bin/sh
# Deja Herdr en este equipo igual que en el repo. Se puede correr más de una vez.
# Lo que reemplaza queda respaldado en ~/.config/herdr-app/backup-<fecha>/.
set -eu
REPO=$(cd "$(dirname "$0")" && pwd)
HOME_APP=${HERDR_APP_HOME:-$HOME/.config/herdr-app}
STAMP=$(date +%Y%m%d-%H%M%S)
BACKUP="$HOME_APP/backup-$STAMP"

[ -d "$HOME_APP" ] || { echo "No existe $HOME_APP: instala y abre Herdr una vez antes de correr esto."; exit 1; }
for tool in python3 rsync; do command -v "$tool" >/dev/null || { echo "Falta $tool."; exit 1; }; done

echo "1/5 Respaldo en $BACKUP"
mkdir -p "$BACKUP/mods"
for f in keys.json settings.json AGENTS.local.md layouts/tokyo-glass.json; do
  [ -e "$HOME_APP/$f" ] && cp "$HOME_APP/$f" "$BACKUP/$(basename "$f")"
done
for m in "$REPO"/herdr-app/mods/*/; do
  name=$(basename "$m")
  [ -d "$HOME_APP/mods/$name" ] && cp -R "$HOME_APP/mods/$name" "$BACKUP/mods/$name"
done

echo "2/5 Configuración de Herdr (layout, mods, fondos, herramientas, atajos)"
rsync -a "$REPO/herdr-app/" "$HOME_APP/"
chmod +x "$HOME_APP"/tools/*.py

echo "3/5 Status line de Claude Code (alimenta el widget de consumo)"
python3 - <<'PY'
import json, os, shutil, time
path = os.path.expanduser("~/.claude/settings.json")
os.makedirs(os.path.dirname(path), exist_ok=True)
data = json.load(open(path)) if os.path.exists(path) else {}
command = '"$HOME/.config/herdr-app/tools/claude-usage-statusline.py"'
current = (data.get("statusLine") or {}).get("command")
if current == command:
    print("   ya estaba configurada")
elif current:
    print("   ya tienes otra status line; no la toqué. Para el widget, usa:", command)
else:
    if os.path.exists(path):
        shutil.copy(path, path + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
    data["statusLine"] = {"type": "command", "command": command}
    with open(path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("   agregada")
PY

echo "4/5 Skills de Claude Code"
if command -v gh >/dev/null && gh auth status >/dev/null 2>&1; then
  mkdir -p "$HOME/.claude/skills"
  while read -r skill; do
    [ -n "$skill" ] || continue
    if [ -d "$HOME/.claude/skills/$skill/.git" ]; then git -C "$HOME/.claude/skills/$skill" pull -q --ff-only && echo "   $skill actualizada"
    elif [ -e "$HOME/.claude/skills/$skill" ]; then echo "   $skill ya existe y no es un clon; no la toqué"
    elif gh repo clone "Phiripp/$skill" "$HOME/.claude/skills/$skill" -- -q 2>/dev/null; then echo "   $skill instalada"
    else echo "   $skill: sin acceso al repo; me la salté"
    fi
  done < "$REPO/claude/skills.txt"
else
  echo "   gh no está instalado o sin sesión (gh auth login); me salté las skills"
fi

echo "5/5 fastfetch"
if [ -e "$HOME/.config/fastfetch/config.jsonc" ]; then echo "   ya tienes config.jsonc; no la toqué (la del repo está en fastfetch/)"
else mkdir -p "$HOME/.config/fastfetch" && cp "$REPO/fastfetch/config.jsonc" "$HOME/.config/fastfetch/" && echo "   config copiada"
fi

command -v herdr-app >/dev/null && herdr-app do layout.switch --name tokyo-glass >/dev/null 2>&1 && echo "Layout tokyo-glass activado." || echo "Abre Herdr y cambia al layout tokyo-glass (cmd-shift-l)."
cat <<MSG

Listo. Falta a mano:
  - Banner de fastfetch: agrega a ~/.zshrc ->  source "$REPO/shell/fastfetch-banner.zsh"
  - gh auth login (pestañas PRs y CI), Spotify abierto (tarjeta de música; macOS pedirá permiso de Automatización).
  - Auto Title es opcional: cmd-alt-t y luego Install (descarga un binario que queda corriendo en segundo plano).
MSG
