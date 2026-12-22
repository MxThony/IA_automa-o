#!/usr/bin/env bash
# aider_local.sh
# Abre o Aider Local (Ollama flint-1.1) na pasta atual do projeto, anexando
# GEMINI.md + skills/INDEX.md do hub e, sob demanda, SKILL.md das skills informadas.
# Uso: aider-local [nome-da-skill ...] [flags do aider, ex.: --browser, --no-git]
set -euo pipefail

HUB="$HOME/Library/CloudStorage/GoogleDrive-candidoanthony26@gmail.com/Meu Drive/2027/GitHub/IA_automa-o"
OLLAMA_URL="${OLLAMA_URL:-http://127.0.0.1:11434}"
OLLAMA_MODEL="${AIDER_OLLAMA_MODEL:-flint-1.1}"
MODEL="ollama_chat/$OLLAMA_MODEL"

ALIAS_LINE="alias aider-local='\"\$HOME/Library/CloudStorage/GoogleDrive-candidoanthony26@gmail.com/Meu Drive/2027/GitHub/IA_automa-o/scripts/aider_local.sh\"'"

die() {
  echo "ERRO: $*" >&2
  exit 1
}

# 1. Sanidade do hub e do Aider
[ -f "$HUB/GEMINI.md" ] || die "não encontrei $HUB/GEMINI.md (hub do Google Drive montado?)"
[ -f "$HUB/skills/INDEX.md" ] || die "não encontrei $HUB/skills/INDEX.md (hub do Google Drive montado?)"
command -v aider >/dev/null 2>&1 || die "Aider não encontrado no PATH. Instale/ajuste o PATH (~/.local/bin) e tente de novo."

# 2. Ollama respondendo?
TAGS_FILE="$(mktemp -t aider_local_tags)"
trap 'rm -f "$TAGS_FILE"' EXIT
if ! curl -fsS -m 4 "$OLLAMA_URL/api/tags" -o "$TAGS_FILE" 2>/dev/null; then
  echo "AVISO: o Ollama não está respondendo em $OLLAMA_URL." >&2
  echo "Abra o app (open -a Ollama) ou rode 'ollama serve' em outro terminal e execute este script de novo." >&2
  exit 1
fi

# 3. Modelo local disponível?
if command -v python3 >/dev/null 2>&1; then
  if ! python3 - "$TAGS_FILE" "$OLLAMA_MODEL" <<'PY'
import json, sys
tags_file, wanted = sys.argv[1], sys.argv[2]
try:
    with open(tags_file, encoding="utf-8") as fh:
        names = [m.get("name", "") for m in json.load(fh).get("models", [])]
except Exception:
    sys.exit(2)
base = wanted.split(":")[0]
ok = any(n == wanted or n == wanted + ":latest" or n.split(":")[0] == base for n in names)
sys.exit(0 if ok else 1)
PY
  then
    echo "AVISO: o modelo '$OLLAMA_MODEL' não aparece em $OLLAMA_URL." >&2
    echo "Rode 'ollama pull $OLLAMA_MODEL' (ou ajuste AIDER_OLLAMA_MODEL se o seu modelo tiver outro nome/tag)." >&2
    exit 1
  fi
else
  grep -q "\"name\":\"$OLLAMA_MODEL" "$TAGS_FILE" || {
    echo "AVISO: o modelo '$OLLAMA_MODEL' não aparece em $OLLAMA_URL. Rode 'ollama pull $OLLAMA_MODEL'." >&2
    exit 1
  }
fi

# 4. Skills opcionais -> --read apenas no SKILL.md pedido (nunca todas de uma vez)
EXTRA_ARGS=()
SKILLS_LOADED=()
PASS_ARGS=()
for raw in "$@"; do
  case "$raw" in -*) PASS_ARGS+=("$raw"); continue ;; esac
  name="${raw%/}"
  name="${name#skills/}"
  name="${name%/SKILL.md}"
  name="${name%/}"
  skill_file="$HUB/skills/$name/SKILL.md"
  if [ ! -f "$skill_file" ] && [ -f "$raw" ]; then
    skill_file="$raw"
    name="$(basename "$(dirname "$raw")")"
  fi
  if [ ! -f "$skill_file" ]; then
    echo "ERRO: skill '$raw' não encontrada em $HUB/skills/<nome>/SKILL.md" >&2
    echo "Consulte os nomes válidos em $HUB/skills/INDEX.md" >&2
    exit 1
  fi
  EXTRA_ARGS+=(--read "$skill_file")
  SKILLS_LOADED+=("$name")
done

if [ "${#SKILLS_LOADED[@]}" -gt 3 ]; then
  echo "AVISO: ${#SKILLS_LOADED[@]} skills anexadas de uma vez. O ideal é 1 (no máximo 2 ou 3) por tarefa." >&2
fi

# 5. Cabeçalho + alias no final da mensagem inicial
echo "Aider Local | model=$MODEL | cwd=$(pwd)"
echo "  --read $HUB/GEMINI.md"
echo "  --read $HUB/skills/INDEX.md"
if [ "${#SKILLS_LOADED[@]}" -gt 0 ]; then
  for s in "${SKILLS_LOADED[@]}"; do
    echo "  --read $HUB/skills/$s/SKILL.md"
  done
fi
echo "Alias para o ~/.zshrc (se ainda não tiver):"
echo "  $ALIAS_LINE"
echo

# 6. Abre o Aider na pasta atual (flags extras: --browser, --no-git em pastas sem Git)
export OLLAMA_API_BASE="$OLLAMA_URL"
exec aider --model "$MODEL" --read "$HUB/GEMINI.md" --read "$HUB/skills/INDEX.md" \
  ${EXTRA_ARGS[@]+"${EXTRA_ARGS[@]}"} ${PASS_ARGS[@]+"${PASS_ARGS[@]}"}
