#!/usr/bin/env bash
# Runner nativo macOS para executar ExtendScript (.jsx) no Adobe Photoshop ou Adobe Illustrator.
# Uso: bash run_adobe_jsx.sh <photoshop|illustrator> <caminho_do_script.jsx>

set -euo pipefail

APP_KIND="${1:-}"
JSX_PATH="${2:-}"

if [[ -z "$APP_KIND" || -z "$JSX_PATH" ]]; then
  echo "Uso: $0 <photoshop|illustrator> <caminho_do_script.jsx>" >&2
  exit 1
fi

if [[ ! -f "$JSX_PATH" ]]; then
  echo "Erro: arquivo JSX nao encontrado: $JSX_PATH" >&2
  exit 1
fi

ABS_JSX="$(cd "$(dirname "$JSX_PATH")" && pwd)/$(basename "$JSX_PATH")"

find_adobe_app() {
  local pattern="$1"
  local found
  found="$(find /Applications -maxdepth 2 -type d -name "${pattern}*.app" 2>/dev/null | sort -r | head -n 1 || true)"
  if [[ -z "$found" ]]; then
    echo "Erro: nenhum aplicativo encontrado em /Applications combinando com '${pattern}*.app'" >&2
    exit 1
  fi
  basename "$found" .app
}

case "$APP_KIND" in
  photoshop|ps)
    APP_NAME="$(find_adobe_app "Adobe Photoshop")"
    osascript -e "tell application \"$APP_NAME\" to do javascript file POSIX file \"$ABS_JSX\""
    ;;
  illustrator|ai)
    APP_NAME="$(find_adobe_app "Adobe Illustrator")"
    osascript -e "tell application \"$APP_NAME\" to do javascript file POSIX file \"$ABS_JSX\""
    ;;
  *)
    echo "Erro: aplicativo invalido '$APP_KIND'. Use 'photoshop' ou 'illustrator'." >&2
    exit 1
    ;;
esac
