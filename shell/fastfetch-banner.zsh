# Banner de fastfetch que se adapta al ancho del panel. Cargar desde ~/.zshrc:
#   source ~/Desktop/phiripp-herdr/shell/fastfetch-banner.zsh
if command -v fastfetch >/dev/null 2>&1; then
  _fastfetch_banner() {
    if (( COLUMNS >= 70 )); then fastfetch
    elif (( COLUMNS >= 54 )); then fastfetch --logo-type small
    else fastfetch --logo none
    fi
  }

  # `clear` limpia la pantalla y vuelve a dibujar el banner.
  clear() { command clear && _fastfetch_banner }

  # Una vez, justo antes del primer prompt.
  autoload -Uz add-zsh-hook
  _fastfetch_banner_once() {
    add-zsh-hook -d precmd _fastfetch_banner_once
    _fastfetch_banner
  }
  [[ -o interactive ]] && add-zsh-hook precmd _fastfetch_banner_once
fi
