---
name: photoshop-social-feed-story-carrossel
description: Execução visual no Adobe Photoshop 2027 de pares obrigatórios feed-N/story-N e carrosséis contínuos (carrossel-N-slide), integrando copy de carrossel-viral e regras de adobe-producao-publicitaria.
---

# Photoshop Social — Feed, Story & Carrossel

Skill operacional específica para montar peças de Instagram/Meta no **Adobe Photoshop 2027** respeitando o sistema visual do estúdio e as regras de `adobe-producao-publicitaria`.

## 1. Quando Acionar

- Sempre que o usuário pedir criação ou desdobramento de **Feed**, **Story** ou **Carrossel** no Photoshop.
- Se precisar estruturar narrativa/gancho antes de diagramar, acionar primeiro `carrossel-viral` e/ou `hook-optimizer`.

## 2. Regras Obrigatórias de Estrutura

1. **Setup automático:** rodar `../adobe-producao-publicitaria/scripts/ps_setup_projeto.jsx` (150 ppcm, RGB 8 bit, `sRGB IEC61966-2.1`, pranchetas, margem `90 px` + grid `3 × 3` vermelho).
2. **Par obrigatório `feed-N` → `story-N`:** nunca criar um `feed-N` isolado — todo `feed-N` (`1080 × 1350 px`) precisa vir acompanhado do seu `story-N` (`1080 × 1920 px`, mesmo número).
3. **Carrosséis contínuos:** nomear como `carrossel-<n>-<slide>` (`1080 × 1350 px`), alinhados em uma única linha horizontal à direita do `story`, colados borda a borda para permitir continuidade visual de fotos, shapes ou tipografia entre slides.
4. **Pastas coloridas dentro de cada prancheta:**
   - `logo` (Vermelho)
   - `text` (Laranja) → `information`, `title`, `paragraph`
   - `imgs` (Amarelo) → `effect`
   - `background` (Verde-água)
   - Textos em cima **e** atrás de uma imagem podem ganhar pastas extras de texto respeitando a ordem de empilhamento.

## 3. Fluxo de Execução (Feed → Story → Carrossel)

1. **Definir ativos:**
   - Buscar fotos, vetores, ilustrações e ícones no **Magnific MCP** (`https://mcp.magnific.com`) — sem gastar créditos de IA do Magnific com remoção de fundo ou upscale.
   - Fazer **remoção de fundo**, **upscale**, **Generative Expand** e **Generative Fill** dentro do **Photoshop**.
2. **Importar sempre Incorporado (*Place Embedded*):**
   - Nunca usar *Place Linked*.
   - Vetores entram como **Objeto Inteligente** (se precisar editar, abrir no Illustrator, salvar `Cmd+S` e voltar para o Photoshop).
3. **Adaptação `feed-N` → `story-N`:**
   - Reaproveitar exatamente os mesmos elementos, fontes e hierarquia do `feed-N`.
   - Expandir fundo verticalmente com **Generative Expand** (sem esticar foto).
   - Respeitar a margem lateral de `90 px` e manter `logo`/`title`/`information` fora das áreas cobertas pela interface do Instagram Stories (`~250 px` topo e `~320 px` base).
4. **Carrossel:**
   - Slide 1 (`carrossel-N-1`): capa de alto impacto (`title` dominante + `imgs` com respiro).
   - Slides internos: ritmo alternado (texto/visual) mantendo alinhamento no grid `3 × 3` e `90 px` de margem.
   - Último slide: fechamento com CTA claro em `paragraph`/`information` + `logo`.
5. **QA Visual e Exportação:**
   - Exportar PNGs para `04_APROVACAO/` (`feed-1.png`, `story-1.png`, `carrossel-1-1.png`...).
   - Inspecionar visualmente cada peça antes de entregar ao usuário.
