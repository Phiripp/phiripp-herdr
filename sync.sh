#!/bin/sh
# Trae al repo lo que hay ahora en ~/.config/herdr-app, para commitearlo.
set -eu
REPO=$(cd "$(dirname "$0")" && pwd)
HOME_APP=${HERDR_APP_HOME:-$HOME/.config/herdr-app}
cp "$HOME_APP/keys.json" "$HOME_APP/settings.json" "$HOME_APP/AGENTS.local.md" "$REPO/herdr-app/"
cp "$HOME_APP"/layouts/tokyo-glass.* "$REPO/herdr-app/layouts/"
rsync -a --delete "$HOME_APP/backgrounds/" "$REPO/herdr-app/backgrounds/"
rsync -a --delete "$HOME_APP/tools/" "$REPO/herdr-app/tools/"
# Solo los mods que ya están en el repo; para sumar uno nuevo, crea su carpeta vacía aquí primero.
for m in "$REPO"/herdr-app/mods/*/; do
  name=$(basename "$m")
  [ -d "$HOME_APP/mods/$name" ] && rsync -a --delete --exclude gpui-kit.d.ts --exclude herdr.d.ts --exclude jsconfig.json --exclude .DS_Store "$HOME_APP/mods/$name/" "$m"
done
[ -e "$HOME/.config/fastfetch/config.jsonc" ] && cp "$HOME/.config/fastfetch/config.jsonc" "$REPO/fastfetch/"
git -C "$REPO" status --short
