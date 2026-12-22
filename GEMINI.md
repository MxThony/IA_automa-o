# Regras Permanentes do Workspace (`IA_automa-o`)

## 1. Economia de Contexto
- No início de cada sessão, leia apenas [`skills/INDEX.md`](./skills/INDEX.md) e carregue o `SKILL.md` completo somente quando o pedido ativar o gatilho correspondente.
- Consulte [`CONTEXT.md`](./CONTEXT.md) apenas quando precisar das convenções de infraestrutura ou de `2027/<Nome_do_Projeto>/Assets/`.

---

## 2. Atalhos Permanentes de Aulas no Obsidian (`play` / `pausar` / `encerrar`)

### Gatilho `play`
Sempre que o usuário digitar apenas **`play`** ou **`play <argumentos>`** (ex.: `play <titulo>` ou `play <curso> | <modulo> | <titulo>`):
1. Inicie imediatamente **em segundo plano** (daemon / background, fora do sandbox no macOS para acessar BlackHole, Ollama e o cofre Obsidian) **sem rodar `--stop` manualmente antes** (o próprio `--play` já encerra qualquer gravação ativa e preserva o estado de pausa quando chamado sem argumentos):
   ```zsh
   .venv/bin/python -u scripts/anotar_aula.py --play "<argumentos_ou_vazio>"
   ```
   O flag `--play` já aplica automaticamente:
   - `--device "BlackHole"` (áudio interno via `Aula Multi-Output (BlackHole)`, sem microfone)
   - `--block-seconds 90`
   - `--llm ollama` com `--llm-model qwen2.5:7b`
   - `--finish-status concluida`
   - Memória de estado em `~/.config/anotar_aula/last_session.json`:
     - Se a última aula estiver **pausada** (`paused: true`) e o usuário digitar apenas `play`, **retoma exatamente a mesma aula** de onde parou (continuando blocos e consolidando a mesma nota).
     - Se a última aula tiver `0` blocos gravados e o usuário digitar apenas `play`, retoma a mesma aula.
     - Se a última aula já foi concluída (`paused: false`, blocos > 0) e o usuário digitar apenas `play`, auto-numera a próxima aula (`01 -> 02 -> 03...`).
     - Se passar apenas `<titulo>`, mantém último `curso`/`modulo` e auto-numera se necessário.
2. Confirme que o log exibiu `Gravando continuamente...` e informe o link clicável da nota no Obsidian para o usuário dar play na aula.

### Gatilho `pausar`
Sempre que o usuário digitar apenas **`pausar`**:
1. Execute:
   ```zsh
   .venv/bin/python scripts/anotar_aula.py --pause
   ```
   (suspende a captura de áudio da aula atual salvando o trecho parcial, **sem** encerrar a nota nem mudar o status para `concluida`; mantém `status: em-andamento` e `paused: true`).
2. Confirme ao usuário que a captura foi pausada, o arquivo segue aberto em `status: em-andamento` e informe o link da nota para retomar com `play`.

### Gatilho `encerrar`
Sempre que o usuário digitar apenas **`encerrar`**:
1. Execute:
   ```zsh
   .venv/bin/python scripts/anotar_aula.py --stop
   ```
   (envia `SIGINT` limpo para o processo `anotar_aula.py` em execução ou finaliza uma aula pausada, aguarda processar o bloco final e marca `status: concluida` no Obsidian).
2. Confirme ao usuário que a gravação foi encerrada, o `status: concluida` foi gravado e informe o link da nota salva no Obsidian.

---

## 3. Política Free-First & Proteção de Créditos (Google Flow / Kling / Magnific)
- **Proteção padrão no MCP `flow` (`~/.gemini/config/mcp_config.json`)**: `FLOW_MCP_DEFAULT_MAX_CREDITS=0` (modo *quote-only* / *dry-run* para qualquer geração ou extensão paga de vídeo; imagens com **Nano Banana 3** custam `0` créditos e passam normalmente).
- **Ordem obrigatória Free-First**:
  1. Gerar primeiro frames, rascunhos, personagens e imagens gratuitas (**Nano Banana 3** / cota diária no Google Flow).
  2. Quando aplicável para testes de movimento/vídeo sem custo, testar primeiro gratuitamente no **Wan 2.2**.
  3. **Nunca** gastar créditos pagos de vídeo no **Google Flow (Veo / Omni)**, **Kling** ou **Magnific** sem apresentar antes a cotação de créditos e receber aprovação explícita do usuário (passando `max_credits` explícito apenas após aprovação).
- **Login manual**: nunca peça senhas nem tente efetuar login pelo usuário; para autenticar o Google Flow, apenas abra o Chrome dedicado (`npm --prefix /Users/macbookpro/mcp-servers/flow-mcp run login`) e avise o usuário.

---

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
