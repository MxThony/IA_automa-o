---
name: roteamento-agentes-local
description: >-
  Matriz de roteamento do estúdio no macOS para escolher o executor certo por tarefa: Aider Local
  (Ollama flint-1.1, custo zero), agy (cota semanal), OpenCode/Grok (cotas free) e Google Colab Pro
  (renders pesados). Ative ao decidir qual agente executa a tarefa, ao abrir o Aider local ou ao
  montar prompts no Arquiteto de Prompts.
source: local (IA_automa-o)
---

# Roteamento de Agentes Local

Gastar a cota do `agy` só no que exige raciocínio pesado; o resto roda local ou em paralelo.

## Matriz

| Executor | Custo | Usar para |
| :--- | :--- | :--- |
| **Aider Local** (`flint-1.1`, Ollama) | Zero | CSS/HTML, responsividade, refatorações mecânicas, scripts simples, docs, `/ask` |
| **OpenCode / Grok** | Cotas free | Execução paralela, tarefas médias, segunda opinião fora da cota do `agy` |
| **`agy`** | Cota semanal | Arquitetura complexa, bugs difíceis multi-arquivo, revisões críticas, destravar o que o local não fechou |
| **Colab Pro** | Nuvem | Renders pesados: vídeo, Remotion, Blender, Playwright + FFmpeg, Whisper em lote (trabalhar em `/content/work`) |

Ordem: comece no Aider Local se for mecânico; escale ao `agy` se o local errar 2x no mesmo ponto ou a tarefa for arquitetural.

## Aider Local

- Ambiente: M3 Max 48 GB, modelo `ollama_chat/flint-1.1`, contexto 64K, `http://127.0.0.1:11434`.
- Abrir na pasta do projeto: `aider-local [skill]` (`scripts/aider_local.sh`; anexa `--read` de `GEMINI.md` + `skills/INDEX.md` e, sob demanda, `skills/<nome>/SKILL.md`). Máximo 1 skill; nunca todas.
- Flags extras passam direto ao Aider: `aider-local --browser` (interface web remota) e `aider-local --no-git` (pastas Dropbox sem Git).
- **Sempre** passar arquivos explícitos (`/add a.html b.css`) e **UM único caminho fechado** no prompt. Evitar "A ou B, com fallback": gera loop em modelo local.
- Ollama fora do ar: `open -a Ollama` ou `ollama serve`.
- Fluxo: `/add` -> prompt curto -> `/diff` -> `/undo` se preciso -> `/exit`.

## Gotchas já resolvidos (commit `288ae3f`)

- PDF `-low.pdf`: sempre `pypdfium2` + Pillow + `reportlab`. Nunca Ghostscript (quebra o `/SMask`).
- `@media print`: zerar `box-shadow` e `filter`.
- Decks standalone no iPhone: `display: none` nos slides inativos + `100dvh` + `visualViewport`.

## Regras

- Hub `IA_automa-o` é a única fonte das skills; não duplicar em projetos nem no Colab.
- Entregáveis de clientes ficam em `2027/<Projeto>/`, nunca no hub.
- Alias: `alias aider-local='"$HOME/Library/CloudStorage/GoogleDrive-candidoanthony26@gmail.com/Meu Drive/2027/GitHub/IA_automa-o/scripts/aider_local.sh"'`
