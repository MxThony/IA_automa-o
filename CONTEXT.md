# Contexto do Projeto (`IA_automa-o`)

Este repositório funciona como o **hub central de skills, agentes, repertório criativo, scripts utilitários e contexto técnico** dos nossos projetos e automações com IA.

---

## 1. Workspace Principal e Regras Obrigatórias

- **Workspace principal (macOS):**
  `~/Library/CloudStorage/GoogleDrive-candidoanthony26@gmail.com/Meu Drive/2027/GitHub`
- **Repositório hub:**
  `~/Library/CloudStorage/GoogleDrive-candidoanthony26@gmail.com/Meu Drive/2027/GitHub/IA_automa-o`
- **Symlinks globais de skills no macOS:**
  - `~/.gemini/skills` -> `IA_automa-o/skills`
  - `~/.gemini/config/skills` -> `IA_automa-o/skills`

### Convenção Padrão de Projetos Reais (`2027/`)

- **Diretório padrão de todo projeto real:**
  `~/Library/CloudStorage/GoogleDrive-candidoanthony26@gmail.com/Meu Drive/2027/<Nome_do_Projeto>/`
- **Subpasta de insumos (`Assets/`):** todo projeto possui uma pasta `Assets/` contendo logos, apresentações, vídeos de inspiração, imagens e arquivos de texto com links (como `links.txt`).
- **Regra obrigatória de entrada:** antes de iniciar qualquer trabalho em um projeto, **sempre inspecione primeiro a pasta `Assets/` do projeto**, leia todos os arquivos de texto/links (ex.: `links.txt`) e liste os insumos disponíveis antes de gerar os entregáveis dentro da própria pasta do projeto em `2027/<Nome_do_Projeto>/` (**nunca** salve entregáveis de clientes/projetos dentro de `IA_automa-o/`).

### Regra Obrigatória na Criação de Sites (Inspetor de Responsividade HTML)

Sempre que criarmos ou estruturarmos um site:

1. **Inspetor de Responsividade em HTML Obrigatório:** gerar também um arquivo HTML de visualização multitelas (no padrão do inspetor de responsividade usado em **N8.LOOMS**, permitindo alternar/comparar viewports **mobile**, **tablet** e **desktop**) para inspecionar o layout em várias telas.
2. **Caixinha de URL (Site no Ar ou Localhost):** o inspetor HTML deve incluir uma caixinha de URL simples e direta para que o usuário informe o endereço a ser carregado (seja um site publicado no ar ou um endereço `localhost` / porta local), **sem forçar URL fixa** quando não houver uma definida.
3. **Respeito à Estrutura e `Assets/`:** conferir primeiro `Assets/` do projeto antes de começar e salvar o site e o inspetor HTML dentro de `2027/<Nome_do_Projeto>/` (nunca dentro de `IA_automa-o/`).

### Atalhos Permanentes de Aulas no Obsidian (`play` / `pausar` / `encerrar`)

- **`play` / `play <titulo>` / `play <curso> | <modulo> | <titulo>`:** inicia em segundo plano `.venv/bin/python -u scripts/anotar_aula.py --play "<args>"` (presets: `BlackHole`, `90s`, `Ollama qwen2.5:7b`, `--finish-status concluida`). Se a aula estiver pausada e nenhum título for passado, retoma exatamente de onde parou; caso contrário encerra a gravação anterior, mantém o último curso/módulo em `~/.config/anotar_aula/last_session.json` e auto-numera a próxima aula.
- **`pausar`:** roda `.venv/bin/python scripts/anotar_aula.py --pause` (suspende a captura de áudio mantendo a nota aberta em `status: em-andamento` para retomar com `play`).
- **`encerrar`:** roda `.venv/bin/python scripts/anotar_aula.py --stop` (`SIGINT` limpo ou fecha sessão pausada), aguarda o último bloco fechar e confirma `status: concluida` no Obsidian.

### Produção Publicitária no macOS (Adobe + Vetorização Local)

- **Skills indexadas em `skills/INDEX.md`:** `adobe-producao-publicitaria` (mestre), `photoshop-social-feed-story-carrossel` e `unlimited-svg-mlx`.
- **MCPs configurados (`~/.gemini/config/mcp_config.json`):**
  - `photoshop`: `~/mcp-servers/photoshop-mcp-imt` (Photoshop 2027 PT-BR — remoção de fundo, upscale, Generative Expand/Fill e layout).
  - `illustrator`: `~/mcp-servers/illustrator-mcp` + fallback `skills/adobe-producao-publicitaria/scripts/run_adobe_jsx.sh` (vetores e CMYK/fechamento).
  - `magnific`: `https://mcp.magnific.com` (OAuth) — **ESTRITAMENTE banco de stock** (fotos, vetores, ilustrações, ícones); nunca gastar créditos com remoção de fundo ou upscale.
- **Vetorização local (Apple Silicon):** `~/.venvs/unlimited-svg` (`unlimited-svg-mlx`); temperatura `0–0.3` (logos/diagramas) ou `0.5–0.8` (fotos); compor PNG transparente sobre branco antes de vetorizar.
- **Referência opcional fora da Adobe (`CLI-Anything`):** `https://github.com/HKUDS/CLI-Anything` apenas para futuros softwares fora da Adobe (Blender, Inkscape, LibreOffice, Zoom, Audacity) — nunca substitui MCPs/JSX Adobe no macOS.
- **Regras fixas de produção:** novo doc `1080×1350 px`, Pranchetas ativadas, `150 ppcm`, RGB 8 bit, branco, `sRGB IEC61966-2.1`, pixels quadrados; guias em todas as pranchetas `#FF0000`, `3×3`, margem `90 px` nos 4 lados, limpar existentes; par obrigatório `feed-N` + `story-N` (`1080×1920 px`) e `carrossel-<n>-<slide>` em linha à direita; pastas (topo → base) `logo` (vermelho), `text` (`information`, `title`, `paragraph`, laranja), `imgs` (`effect`, amarelo), `background` (verde-água); importação sempre **Colocar Incorporado** e vetores como **Objeto Inteligente** (editar no Illustrator com `Cmd+S`).

### Roteamento de Executores no Mac (Aider Local + Ollama)

Detalhes: [`skills/roteamento-agentes-local/SKILL.md`](./skills/roteamento-agentes-local/SKILL.md).
- **Aider Local** (`aider-local [skill]`, `flint-1.1`, custo zero): CSS/HTML, responsividade, refatoração mecânica, scripts simples, docs, `/ask`. Arquivos explícitos + caminho único.
- **OpenCode / Grok** (cotas free): paralelo, tarefas médias, segunda opinião. **`agy`** (cota semanal): arquitetura, bug multi-arquivo, revisão crítica, destravar o local.
- **Colab Pro**: renders pesados em `/content/work`.
- Aider: só `GEMINI.md` + `INDEX.md` fixos; 1 skill sob demanda. Hub no Drive é a única fonte.

### Regra Estrita de Carregamento de Skills (Economia de Contexto)

> **Leia APENAS [`skills/INDEX.md`](./skills/INDEX.md) no início da sessão.**
> Carregue um `SKILL.md` completo **SOMENTE** quando o pedido do usuário tiver relação direta com o gatilho daquela skill. Nunca leia todas as skills de uma vez.

### Regras de Organização e Plugin Oficial

1. **Novas Skills -> `skills/`**: salve todas as novas skills em `skills/<nome-da-skill>/SKILL.md` (padrão em [`skills/README.md`](./skills/README.md)) e registre uma linha no [`skills/INDEX.md`](./skills/INDEX.md).
2. **Novos Agentes / Subagentes -> `agents/`**: salve todos os agentes especializados em `agents/` (padrão em [`agents/README.md`](./agents/README.md)).
3. **Plugin oficial `obra/superpowers` no Antigravity CLI**:
   ```bash
   agy plugin install https://github.com/obra/superpowers
   ```
   As 5 skills essenciais de fluxo (`brainstorming`, `writing-plans`, `subagent-driven-development`, `systematic-debugging`, `requesting-code-review`) também estão versionadas localmente em `skills/` para consulta offline e portabilidade.
4. **Delegação de subtarefas baratas**: use `scripts/llm_router.py` (GitHub Models via `GITHUB_TOKEN`) para quebrar tarefas, revisar textos/código em primeira passada e rodar subtarefas simples sem consumir a cota do modelo principal.
5. **Segurança e mídias pesadas**: nunca commite `.env`, tokens, chaves de API nem arquivos pesados (`.mp4`, `.mov`, `.mkv`, `.wav`, `.mp3`).

### Estrutura do Repositório

```text
IA_automa-o/
├── CONTEXT.md                 # Contexto global, regras de economia de contexto e infraestrutura
├── .env.example               # Template de variaveis de ambiente (GITHUB_TOKEN, ELEVENLABS_API_KEY)
├── .gitignore                 # Ignora segredos, caches e midias pesadas (.mp4/.mov/.mkv/.wav/.mp3)
├── requirements.txt           # Dependencias Python dos scripts utilitarios
├── skills/
│   ├── INDEX.md               # Indice curto de ativacao sob demanda (ler primeiro)
│   ├── README.md              # Padrao de criacao de skills
│   └── <nome-da-skill>/       # Skills importadas do GitHub e skills proprias
├── agents/
│   ├── README.md              # Padrao de agentes/subagentes e catalogo
│   ├── arquiteto.md           # Arquitetura, selecao de skills no INDEX.md e quebra em subtarefas
│   ├── executor-dev.md        # Implementacao seguindo superpowers, validacao e testes
│   ├── brand-designer.md      # Apresentacao -> brand.json -> Brandbook/Guide Visual, Motion e exportacao PDF/HTML
│   ├── diretor-arte-video.md  # Design anti-slop, Motion/Remotion, repertorio multimodal, Blender e ponte Adobe
│   └── revisor-qualidade.md   # Revisao anti-slop (texto-humano), code review e auditoria visual
├── scripts/
│   ├── aider_local.sh         # Abre o Aider Local (Ollama flint-1.1) com GEMINI.md + skills/INDEX.md e skills sob demanda
│   ├── anotar_aula.py         # Captura continua (BlackHole), faster-whisper + Ollama/Gemini -> Obsidian (--play / --pause / --stop)
│   ├── exportar_branding.py   # Exporta HTML standalone + PDF Alta (Playwright) + PDF Low (Ghostscript) com links
│   ├── llm_router.py          # Cliente GitHub Models (models.inference.ai.azure.com)
│   ├── narrar_elevenlabs.py   # Gerador de narracao .mp3 via API ElevenLabs (com --dry-run)
│   └── otimizar_midia.py      # Compressor automatico de imagens (WebP/JPG) e videos (FFmpeg)
└── repertorio/
    ├── videos/                # Videos de referencia locais (pesados, ignorados pelo Git)
    ├── estilos-edicao/        # Padroes de ritmo, cortes e presets documentados
    ├── referencias-visuais/   # Frames-chave e referencias esteticas leves
    └── analises/              # Fichas geradas via skills/repertorio-multimodal/SKILL.md
```

---

## 2. Servidor de Monitoramento do Portão

Resumo técnico do ambiente de monitoramento visual e automação do portão:

| Propriedade | Valor |
| :--- | :--- |
| **Endereço local (HTTP)** | `http://192.168.0.213:8000` |
| **Diretório no host (Windows)** | `C:\Users\Anna Júlia\Desktop\teste` |
| **Função principal** | Monitoramento em tempo real do portão com detecção por ROI, interfaces de visualização e integrações de alerta/automação |

### Rotas, Recursos e Integrações

- **Voice Monkey API v3**: integração para disparar avisos de voz e rotinas de automação (Alexa / Voice Monkey) a partir de eventos detectados no monitoramento do portão.
- **`/tv-pip`** (`http://192.168.0.213:8000/tv-pip`): interface/rota dedicada à visualização em modo **Picture-in-Picture (PiP)** na TV.
- **`/viewer`** (`http://192.168.0.213:8000/viewer`): interface web principal de visualização ao vivo do monitoramento do portão.
- **ROI (Region of Interest)**: área delimitada sobre a imagem da câmera para restringir a detecção à região relevante do portão e reduzir falsos positivos.
- **Mini Bot**: módulo/bot auxiliar integrado ao monitoramento para acompanhamento, notificações ou comandos rápidos relacionados ao estado do portão.

---

## 3. Notas de Manutenção

- Ao criar skills ou agentes voltados ao servidor do portão, referencie sempre o host `192.168.0.213:8000` e o diretório Windows `C:\Users\Anna Júlia\Desktop\teste`, validando conectividade na rede local antes de aplicar alterações.
- Mantenha este arquivo objetivo; runbooks extensos devem viver em `skills/<nome-da-skill>/references/`.
