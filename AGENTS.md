# Regras Permanentes de Agentes (`IA_automa-o`)

Este arquivo espelha [`GEMINI.md`](./GEMINI.md) para compatibilidade com múltiplos agentes (Antigravity, Gemini CLI, Codex, Claude Code).

## 1. Economia de Contexto
- Leia primeiro apenas [`skills/INDEX.md`](./skills/INDEX.md) e carregue skills completas sob demanda.

## 2. Atalhos Permanentes de Aulas no Obsidian (`play` / `pausar` / `encerrar`)

- **`play`** ou **`play <titulo>`** ou **`play <curso> | <modulo> | <titulo>`**:
  1. Inicie imediatamente em segundo plano (sem chamar `--stop` antes, pois o próprio `--play` encerra gravações ativas e preserva aulas pausadas):
     ```zsh
     .venv/bin/python -u scripts/anotar_aula.py --play "<argumentos_ou_vazio>"
     ```
     Presets fixos do `--play`: `--device "BlackHole"`, `--block-seconds 90`, `--llm ollama`, `--llm-model qwen2.5:7b`, `--finish-status concluida`. Se a aula anterior estiver pausada (`paused: true`) e nenhum novo título for passado, retoma exatamente a mesma aula de onde parou; caso contrário mantém último curso/módulo e auto-numera a próxima aula.
  2. Aguarde a confirmação `Gravando continuamente...` e informe o link da nota no Obsidian.

- **`pausar`**:
  1. Execute `.venv/bin/python scripts/anotar_aula.py --pause` (suspende a captura salvando o trecho parcial, mantém `status: em-andamento` e `paused: true` sem encerrar a nota).
  2. Confirme a pausa e informe que basta digitar `play` para retomar a mesma aula.

- **`encerrar`**:
  1. Execute `.venv/bin/python scripts/anotar_aula.py --stop` (envia `SIGINT` limpo ou fecha uma sessão pausada, aguarda o último bloco e marca `status: concluida`).
  2. Confirme o salvamento e informe o link da nota final no Obsidian.

## 3. Política Free-First & Proteção de Créditos (Google Flow / Kling / Magnific)
- O MCP `flow` roda com `FLOW_MCP_DEFAULT_MAX_CREDITS=0` (*quote-only* / *dry-run* para vídeos pagos; imagens **Nano Banana 3** custam `0` créditos).
- Ordem obrigatória: (1) gerar frames/rascunhos/imagens gratuitas primeiro (Nano Banana 3 / cota diária), (2) testar gratuito no Wan 2.2 quando aplicável, (3) só gastar créditos de vídeo no Flow (Veo/Omni), Kling ou Magnific após cotação e aprovação explícita do usuário.
- Nunca pedir senha nem tentar logar pelo usuário; para login no Flow, apenas abrir o Chrome dedicado (`npm --prefix /Users/macbookpro/mcp-servers/flow-mcp run login`) e avisar o usuário.

## 4. Roteamento de Executores no Mac (resumo)
Detalhes: [`skills/roteamento-agentes-local/SKILL.md`](./skills/roteamento-agentes-local/SKILL.md).
- **Aider Local** (`aider-local [skill]`, `flint-1.1`, custo zero): CSS/HTML, responsividade, refatoração mecânica, scripts simples, docs, `/ask`. Arquivos explícitos + caminho único.
- **OpenCode / Grok** (cotas free): paralelo, tarefas médias, segunda opinião. **`agy`** (cota semanal): arquitetura, bug multi-arquivo, revisão crítica, destravar o local.
- **Colab Pro**: renders pesados em `/content/work`.
- Aider: só `GEMINI.md` + `INDEX.md` fixos; 1 skill sob demanda. Hub no Drive é a única fonte.

## 5. Integridade de Entregáveis e Portais de Cliente (Anti-Gambiarra)
- Nunca montar artes ou Stories improvisados (fundo desfocado, logo fora de lugar ou texto chutado sobre foto errada) quando não existir arquivo oficial em `ENTREGA_CLIENTE_FINAL/`.
- Nunca sobrepor texto HTML/CSS em Stories ou artes estáticas que já tenham tipografia na própria imagem.
- Se faltar vídeo/arte final, exibir card tipográfico limpo ("Em produção") na paleta oficial do cliente e deixar qualquer aviso **fora** da área da arte.
- Respeitar estritamente o filtro de período/quinzena ativo (ex.: `quinzena=q1` mostra apenas Dias 01 a 15 em todas as abas; nunca vazar `Dia 16+`).
- No mobile, abrir simuladores em nova aba limpa, sem barras brancas do portal empilhadas sobre a barra estilo Instagram.
