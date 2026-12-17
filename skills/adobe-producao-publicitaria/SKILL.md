---
name: adobe-producao-publicitaria
description: Produção publicitária e desdobramentos em lote no Adobe Photoshop 2027 e Adobe Illustrator no macOS (via MCP + ExtendScript JSX), seguindo o padrão visual, de pranchetas, pastas coloridas e importação incorporada do estúdio.
---

# Adobe Produção Publicitária (Photoshop 2027 + Illustrator no macOS)

Skill mestre operacional para o `agy` executar a produção publicitária repetitiva mantendo intacta a **Direção de Arte** do KV criado pelo usuário.

## 1. Divisão de Papéis e Ferramentas (Regra Inviolável)

- **Direção de Arte (Usuário):** cria o KV, define fonte, hierarquia, paleta, estilo fotográfico e posicionamento do logo.
- **Produção / Arte-final (`agy`):** monta pranchetas, busca ativos, aplica estrutura de pastas e guias, adapta formatos, substitui copy/valores em lote, exporta e faz QA visual.
- **Divisão de IAs e Economia de Créditos:**
  - **Adobe Photoshop 2027 (`photoshop-mcp-imt`):** usar IAs nativas do Photoshop para **remoção de fundo (Remove Background)**, **upscale (Generative Upscale)**, **Generative Expand** e **Generative Fill**.
  - **Adobe Illustrator (`krVatsal/illustrator-mcp` / `run_adobe_jsx.sh`):** edição de vetores, artboards e fechamento de print/CMYK.
  - **Magnific (`https://mcp.magnific.com`):** usar **ESTRITAMENTE como banco de stock** (buscar e baixar fotos/imagens, vetores, ilustrações e ícones). **Proibido** gastar créditos de IA do Magnific com remoção de fundo ou upscale.
  - **Vetorização local (`unlimited-svg-mlx`):** usar o ambiente `~/.venvs/unlimited-svg` para converter logos/ícones/ilustrações raster em SVG editável em camadas antes de importar como Objeto Inteligente (`--temperature 0.0–0.3` para logos/diagramas, `0.5–0.8` para fotos; compor PNG transparente sobre branco antes de vetorizar).
  - **Referência opcional fora da Adobe (`CLI-Anything`):** `https://github.com/HKUDS/CLI-Anything` serve apenas como guia opcional para futuros softwares **fora** da Adobe (Blender, Inkscape, LibreOffice, Zoom, Audacity). **Nunca** usar para substituir os MCPs/scripts `.jsx` da Adobe no macOS.

---

## 2. Padrão de Novo Documento (Photoshop 2027 PT-BR — Fixo)

- **Dimensão base (Feed 4:5):** `1080 × 1350 px` (Retrato)
- **Outros formatos frequentes:** `1080 × 1080 px` (1:1), `1080 × 1920 px` (Story/Reels), `1920 × 1080 px` (Horizontal)
- **Pranchetas:** **sempre ativado (`✓`)**
- **Resolução:** **`150 Pixels/centímetro` (`150 ppcm`)** *(preferência fixa do estúdio — não alterar para ppi/dpi)*
- **Modo de cores:** `Cores RGB`, `8 bit`
- **Conteúdo do plano de fundo:** `Branco`
- **Perfil de cor:** `sRGB IEC61966-2.1`
- **Proporções de pixel:** `Pixels Quadrados`

---

## 3. Novo Layout de Guia (Valores Exatos)

- **Destino:** `todas as pranchetas`
- **Cor:** Personalizado — **Vermelho (`#FF0000`)**
- **Colunas:** `3` *(Largura e Medianiz vazios)*
- **Linhas:** `3` *(Altura e Medianiz vazios)*
- **Margem:** **`90 px` nos 4 lados** (`Acima: 90 px`, `À Esquerda: 90 px`, `Abaixo: 90 px`, `À Direita: 90 px`)
- **Colunas centrais:** desmarcado (`☐`)
- **Limpar guias existentes:** marcado (`✓`)

---

## 4. Nomenclatura de Pranchetas e Árvore de Pastas Coloridas

Tudo em **minúsculo** e separado por **hífen**:

- **Feeds:** `feed-1`, `feed-2`, `feed-3`... (`1080 × 1350 px`)
- **Stories correspondentes (OBRIGATÓRIO):** **todo `feed-N` sempre gera sua versão `story-N`** (`1080 × 1920 px`, mesmo número)
- **Carrosséis:** `carrossel-<n>-<slide>` (`1080 × 1350 px` cada), dispostos em **uma linha horizontal por carrossel** à direita do `story`, com os slides encostados lado a lado (ex.: linha 1: `carrossel-1-1`, `carrossel-1-2`, `carrossel-1-3`; linha 2 abaixo: `carrossel-2-1`, `carrossel-2-2`).

Dentro de **cada** prancheta (de cima para baixo):

| Pasta | Cor da Etiqueta no Photoshop | Função |
| :--- | :--- | :--- |
| `logo` | **Vermelho** (`red`) | Logo e assinaturas oficiais (intocável — nunca distorcer) |
| `text` | **Laranja** (`orange`) | Grupo principal de textos |
| └─ `information` | Laranja (`orange`) | Datas, horários, selos, arroba, endereço, preço |
| └─ `title` | Laranja (`orange`) | Headline principal |
| └─ `paragraph` | Laranja (`orange`) | Subtítulos, corpo e CTA |
| `imgs` | **Amarelo** (`yellowColor`) | Imagens, recortes e produtos |
| └─ `effect` | Amarelo (`yellowColor`) | Luzes, sombras, texturas, ajustes e overlays da imagem |
| `background` | **Verde-água** (`seafoam`) | Fundo, cores sólidas, gradientes e cenários |

> Se um layout tiver texto **atrás** e texto **na frente** da imagem na pilha de camadas, criar pastas extras de texto respeitando o empilhamento visual e mantendo cores distintas para leitura rápida.

---

## 5. Importação e Edição de Vetores (Regras Obrigatórias)

1. **Sempre Incorporado (*Place Embedded*):** toda imagem, logo, ícone ou vetor deve ser importado como **incorporado** — **nunca vincular (*Place Linked*)**, garantindo arquivos autossuficientes sem links quebrados no Google Drive ou em outra máquina.
2. **Vetores como Objeto Inteligente → Illustrator:** nunca rasterizar vetores no Photoshop. Inserir/colar como **Objeto Inteligente de Vetor**; quando precisar editar, abrir o Objeto Inteligente (abre direto no **Adobe Illustrator**), editar lá, salvar (`Cmd+S`) e voltar para o Photoshop já atualizado automaticamente.

---

## 6. Scripts e Stack macOS

- `scripts/run_adobe_jsx.sh <photoshop|illustrator> <script.jsx>`: runner nativo macOS via `osascript` (detecta automaticamente Photoshop 2027 ou Illustrator em `/Applications`).
- `scripts/ps_setup_projeto.jsx`: cria automaticamente o documento no padrão `150 ppcm` com pranchetas `feed-N`, `story-N`, `carrossel-N-slide`, pastas coloridas e guias `3 × 3` / `90 px`.
- `scripts/ps_inspect_kv.jsx`: mapeia documento aberto, fontes, textos e árvore de camadas em JSON (PT-BR e EN).
- `scripts/ps_batch_from_csv.jsx`: gera variações em lote a partir de CSV sem alterar o KV mestre.
- `scripts/ai_inspect_doc.jsx`: mapeia artboards, camadas e textos do Illustrator.
- Consulte `references/MCP_SETUP_MACOS.md` para instalação de `photoshop-mcp-imt`, `krVatsal/illustrator-mcp` e Magnific MCP.

## 7. Checklist de QA Visual Obrigatório

- [ ] Documento em `150 ppcm`, `RGB 8 bit`, `sRGB IEC61966-2.1`, com pranchetas e guias `90 px` `3 × 3` vermelhas (`#FF0000`).
- [ ] Todo `feed-N` possui seu `story-N` correspondente.
- [ ] Todos os ativos estão **incorporados** (sem ícones de link quebrado) e vetores como Objeto Inteligente.
- [ ] Pastas seguem nomes e cores (`logo` vermelho, `text` laranja, `imgs`/`effect` amarelo, `background` verde-água).
- [ ] Nenhum texto cortado, fora das margens/zonas seguras, ou logo distorcido.
- [ ] Nunca sobrescrever o KV mestre original; exportar versões de aprovação em `04_APROVACAO/` e finais em `05_FINALIZADOS/`.
