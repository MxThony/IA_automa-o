# IA_automa-o

Hub central de skills, agentes, scripts utilitários, repertório visual e regras operacionais do estúdio para agentes de IA de terminal (`agy` / Antigravity CLI, Claude Code e Codex CLI).

## Estrutura do Repositório

- [`CONTEXT.md`](./CONTEXT.md): arquitetura do ambiente no macOS, convenção de pastas de projetos reais (`2027/<Nome_do_Projeto>/Assets/`), regras obrigatórias de sites/branding e infraestrutura local.
- [`skills/INDEX.md`](./skills/INDEX.md): índice enxuto de ativação sob demanda com as **26 skills** do estúdio (engenharia, revisão, texto humano, design anti-slop, branding, HTML standalone, motion, Remotion, Blender, Premiere, After Effects, ElevenLabs e otimização de mídia/tokens).
- [`agents/`](./agents/README.md): agentes e subagentes reutilizáveis (`arquiteto`, `arquiteto-prompts`, `executor-dev`, `brand-designer`, `diretor-arte-video`, `revisor-qualidade`).
- `scripts/`:
  - [`scripts/exportar_branding.py`](./scripts/exportar_branding.py): gera `*-standalone.html`, `*-alta.pdf` (Playwright/Chromium) e `*-low.pdf` (Ghostscript ~144 DPI) preservando texto vetorial e links clicáveis.
  - [`scripts/llm_router.py`](./scripts/llm_router.py): cliente CLI para GitHub Models (`GITHUB_TOKEN`) usado em subtarefas simples e triagens baratas.
  - [`scripts/narrar_elevenlabs.py`](./scripts/narrar_elevenlabs.py): gera locuções `.mp3` via ElevenLabs API REST com `--dry-run` para controlar créditos.
  - [`scripts/otimizar_midia.py`](./scripts/otimizar_midia.py): comprime imagens (WebP/JPG) e vídeos (FFmpeg) automaticamente.
- `repertorio/`: base local para vídeos de referência (`videos/`, ignorados no Git), estilos de edição, frames-chave e análises multimodais em `analises/`.

---

## 1. Instalação Inicial no macOS

Clone o repositório na sua máquina e instale as ferramentas de exportação (Ghostscript, Monolith, ambiente virtual Python e Chromium do Playwright):

```bash
git clone https://github.com/MxThony/IA_automa-o.git
cd IA_automa-o

# Ferramentas de sistema para PDF Low e empacotamento standalone
brew install ghostscript monolith

# Ambiente virtual Python e dependencias dos scripts
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m playwright install chromium

# Variaveis de ambiente locais (preencha suas chaves sem commitar .env)
cp .env.example .env
```

---

## 2. Como Conectar as Skills no Time (`agy`, Claude Code e Codex CLI)

Substitua `/CAMINHO/PARA/IA_automa-o` pelo caminho real do clone na sua máquina (no setup principal do estúdio: `~/Library/CloudStorage/GoogleDrive-candidoanthony26@gmail.com/Meu Drive/2027/GitHub/IA_automa-o`).

### Antigravity CLI (`agy`)

Crie os symlinks globais para que o `agy` descubra as skills em qualquer projeto e instale o plugin oficial `superpowers`:

```bash
mkdir -p ~/.gemini ~/.gemini/config
ln -sfn "/CAMINHO/PARA/IA_automa-o/skills" ~/.gemini/skills
ln -sfn "/CAMINHO/PARA/IA_automa-o/skills" ~/.gemini/config/skills

agy plugin install https://github.com/obra/superpowers
```

### Claude Code

Conecte as skills globalmente em `~/.claude/skills` (ou por projeto em `.claude/skills`):

```bash
mkdir -p ~/.claude
ln -sfn "/CAMINHO/PARA/IA_automa-o/skills" ~/.claude/skills
```

### Codex CLI

Conecte as skills globalmente em `~/.codex/skills` (ou `.agents/skills` na raiz de um projeto):

```bash
mkdir -p ~/.codex
ln -sfn "/CAMINHO/PARA/IA_automa-o/skills" ~/.codex/skills
```

> **Regra de economia de contexto (vale para todos os clientes):** sempre comece lendo apenas `skills/INDEX.md` e carregue um `SKILL.md` completo somente quando o pedido tiver relação direta com aquela skill.

---

## 3. Como Usar o `agents/arquiteto-prompts.md`

O arquivo [`agents/arquiteto-prompts.md`](./agents/arquiteto-prompts.md) é o prompt de sistema oficial do **Arquiteto de Prompts** do estúdio. Ele transforma pedidos rápidos em prompts completos, objetivos e prontos para colar no terminal (`agy`, Claude Code ou Codex CLI), já aplicando automaticamente todas as regras do estúdio.

### Fluxo recomendado para o time

1. Crie um Gem (Gemini), Project (Claude) ou GPT personalizado e cole o conteúdo integral de [`agents/arquiteto-prompts.md`](./agents/arquiteto-prompts.md) nas instruções de sistema.
2. Descreva o que você precisa construir (ex.: "gerar o Guide Visual a partir da apresentação em `Assets/` do projeto X" ou "criar a landing page do projeto Y").
3. Responda às perguntas rápidas que ele fizer caso falte algum dado essencial (nome da pasta em `2027/`, links do Dropbox/fontes, formato de vídeo, etc.).
4. Copie o bloco de código com o **PROMPT PRONTO** gerado por ele e cole diretamente no seu agente de terminal (`agy`, Claude Code ou Codex CLI).

---

## 4. Regras Fixas de Trabalho do Estúdio

- **Projetos reais ficam em `2027/<Nome_do_Projeto>/`:** nunca salve entregáveis de clientes dentro de `IA_automa-o/`.
- **Sempre inspecione `Assets/` primeiro:** leia `links.txt` / `links.md` e liste logos, apresentações, imagens e vídeos antes de iniciar qualquer entrega.
- **Branding e Apresentações (saída tripla):** use `IA_automa-o/.venv/bin/python IA_automa-o/scripts/exportar_branding.py <arquivo.html> --output-dir <pasta>` para gerar `*-standalone.html`, `*-alta.pdf` e `*-low.pdf` com links clicáveis preservados. Em Brandbook e Guide Visual, inclua os botões de download dos links fornecidos; em Apresentação de Marca, nunca coloque botões de download nos slides (links apenas no slide final de referências, se houver).
- **Criação de sites:** toda entrega de site inclui um arquivo HTML inspetor de responsividade multitelas (mobile, tablet e desktop, padrão N8.LOOMS) com caixinha de URL livre para testar site no ar ou `localhost`.
- **Padrão anti-slop:** textos em PT-BR natural sem travessões artificiais, sem emojis desnecessários e sem clichês de IA.
