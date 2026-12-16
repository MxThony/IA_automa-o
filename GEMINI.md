# Regras Permanentes do Workspace (`IA_automa-o`)

## 1. Economia de Contexto
- No início de cada sessão, leia apenas [`skills/INDEX.md`](./skills/INDEX.md) e carregue o `SKILL.md` completo somente quando o pedido ativar o gatilho correspondente.
- Consulte [`CONTEXT.md`](./CONTEXT.md) apenas quando precisar das convenções de infraestrutura ou de `2027/<Nome_do_Projeto>/Assets/`.

---

## 2. Atalhos Permanentes de Aulas no Obsidian (`play` / `encerrar`)

### Gatilho `play`
Sempre que o usuário digitar apenas **`play`** ou **`play <argumentos>`** (ex.: `play <titulo>` ou `play <curso> | <modulo> | <titulo>`):
1. Encerre imediatamente qualquer gravação pendente de `scripts/anotar_aula.py` (`--stop`).
2. Inicie imediatamente **em segundo plano** (daemon / background, fora do sandbox no macOS para acessar BlackHole, Ollama e o cofre Obsidian):
   ```zsh
   .venv/bin/python -u scripts/anotar_aula.py --play "<argumentos_ou_vazio>"
   ```
   O flag `--play` já aplica automaticamente:
   - `--device "BlackHole"` (áudio interno via `Aula Multi-Output (BlackHole)`, sem microfone)
   - `--block-seconds 90`
   - `--llm ollama` com `--llm-model qwen2.5:7b`
   - `--finish-status concluida`
   - Memória de estado em `~/.config/anotar_aula/last_session.json`: mantém o último `curso`/`modulo` se só o título for passado, retoma a última aula se tiver `0` blocos gravados, ou auto-numera a próxima aula (`01 -> 02 -> 03...`).
3. Confirme que o log exibiu `Gravando continuamente...` e informe o link clicável da nota no Obsidian para o usuário dar play na aula.

### Gatilho `encerrar`
Sempre que o usuário digitar apenas **`encerrar`**:
1. Execute:
   ```zsh
   .venv/bin/python scripts/anotar_aula.py --stop
   ```
   (envia `SIGINT` limpo para o processo `anotar_aula.py` em execução, aguarda processar o bloco final e marcar `status: concluida` no Obsidian).
2. Confirme ao usuário que a gravação foi encerrada, o `status: concluida` foi gravado e informe o link da nota salva no Obsidian.
