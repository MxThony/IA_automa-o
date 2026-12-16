# Regras Permanentes de Agentes (`IA_automa-o`)

Este arquivo espelha [`GEMINI.md`](./GEMINI.md) para compatibilidade com múltiplos agentes (Antigravity, Gemini CLI, Codex, Claude Code).

## 1. Economia de Contexto
- Leia primeiro apenas [`skills/INDEX.md`](./skills/INDEX.md) e carregue skills completas sob demanda.

## 2. Atalhos Permanentes de Aulas no Obsidian (`play` / `encerrar`)

- **`play`** ou **`play <titulo>`** ou **`play <curso> | <modulo> | <titulo>`**:
  1. Encerre qualquer gravação anterior pendente (`--stop`).
  2. Inicie imediatamente em segundo plano:
     ```zsh
     .venv/bin/python -u scripts/anotar_aula.py --play "<argumentos_ou_vazio>"
     ```
     Presets fixos do `--play`: `--device "BlackHole"`, `--block-seconds 90`, `--llm ollama`, `--llm-model qwen2.5:7b`, `--finish-status concluida`, mantendo último curso/módulo em `~/.config/anotar_aula/last_session.json` e auto-numerando a próxima aula quando aplicável.
  3. Aguarde a confirmação `Gravando continuamente...` e informe o link da nota no Obsidian.

- **`encerrar`**:
  1. Execute `.venv/bin/python scripts/anotar_aula.py --stop` (envia `SIGINT` limpo, aguarda o processamento do último bloco e marca `status: concluida`).
  2. Confirme o salvamento e informe o link da nota final no Obsidian.
