---
name: brandbook-qa-entrega
description: Auditoria obrigatória pré-entrega de Brandbooks em HTML standalone e PDFs (Alta, Low e Curvas). Evita logos RGBA sumindo no PDF em curvas, links quebrados do Dropbox/Drive, erros de contraste WCAG, inconsistências editoriais e ruído visual na capa.
---

# Brandbook QA & Entrega Final

Use esta skill **sempre antes de declarar um Brandbook concluído** (HTML standalone e PDFs exportados, especialmente a versão em curvas). Nenhum entregável deve ser entregue ao cliente sem passar por todos os gates abaixo.

## 1. Gate de PDF em Curvas (CRÍTICO — Imagens RGBA / `/SMask`)
Ao converter PDFs gerados pelo Chromium para texto em curvas (ex.: Ghostscript `gs -dNoOutputFonts`):
- **Risco conhecido:** Ghostscript frequentemente descarta ou torna invisíveis imagens `RGBA` (WebP/PNG com canal alfa exportadas como `/SMask` no PDF), fazendo logos, selos e diagramas sumirem de páginas inteiras enquanto JPEGs e SVGs permanecem intactos.
- **Prevenção obrigatória:**
  - Preferir SVGs vetoriais para logos/selos ou pré-compor/achatar logos RGBA sobre a cor exata do fundo de cada card antes da conversão em curvas.
  - Manter `pdffonts <arquivo>_CURVAS.pdf` retornando **0 fontes embutidas**.
  - Garantir tamanho final otimizado (evitar PDFs inflados > 25 MB sem necessidade).
- **Inspeção visual obrigatória:** renderizar em PNG (`pypdfium2` / `pdftoppm`) **todas** as páginas que contêm capa, logos, selos, aplicações cromáticas, usos incorretos e fechamento, e inspecionar visualmente cada PNG antes de entregar.

## 2. Gate de Links Externos e Âncoras
- Verificar que **100% das âncoras internas** (`#sumario`, `#sec-01`...) apontam para `id`s únicos e existentes.
- Testar **todos os links externos** (Dropbox, Google Drive, sites) via requisição HTTP antes de gerar os PDFs:
  - Rejeitar status `404`/`410` e páginas de erro do Dropbox contendo `"Este item foi excluído"` / `"This item was deleted"`.
  - Confirmar que links nos botões de cada seção batem com os links da central de downloads final.
  - Nunca deixar selos/pílulas informativas de arquivo sem link quando já existe pasta de download correspondente — converter em botão clicável no mesmo padrão visual.
  - Garantir que os links continuam clicáveis dentro dos PDFs exportados (`Alta`, `Low` e `Curvas`).

## 3. Gate Visual de Capa e Contraste
- **Capa limpa:** se a capa tiver grafismo, fotografia ou constelações ao fundo, verificar visualmente se nenhum traço ou estrela cruza atrás da logo, título ou subtítulo. Quando houver conflito, reduzir opacidade do fundo e aplicar um véu radial suave (`radial-gradient`) atrás do bloco central (`z-index` intermediário).
- **Fórmula WCAG exata:** calcular em Python todas as razões de contraste declaradas na lâmina de Paleta Cromática (luminância relativa sRGB real) e conferir 100% de correspondência entre HEX e RGB declarados.
- **Contraste em faixas/cards:** textos sobre cores claras (como Algodão Cru/Areia) devem usar a cor escura principal da marca; textos sobre tons médios/terrosos devem atingir no mínimo WCAG AA (`>= 4.5:1`).

## 4. Gate Técnico de HTML e Fontes
- **Fontes variáveis em `@font-face`:** verificar se o WOFF2 embutido já possui tabela `fvar` (fonte variável). Se sim, consolidar pesos (ex.: `400`, `500`, `700`) em um único intervalo `font-weight: 400 700;` por `unicode-range` em vez de duplicar o mesmo base64 3 vezes.
- **Paginação exata:** validar `@page { size: 1440px 810px; margin: 0; }`, contagem sequencial de lâminas (capa, sumário, rodapés `.rf-pg` e contagem anunciada na capa/downloads batendo com o total real de `<section class="spread">`).
- **Acessibilidade limpa:** conferir acentuação em todas as tags `<title>` dentro de SVGs e usar `alt=""` + `aria-hidden="true"` em imagens puramente decorativas.

## 5. Gate Editorial (PT-BR)
- **Tratamento consistente do nome da marca:** definir desde o início se o nome da marca leva artigo masculino, feminino ou **sem artigo** (preferível para nomes próprios/estrangeiros terminados em `-a`, ex.: *"Em Etherea..."*, *"de Etherea Glamping Art"*), e revisar 100% das ocorrências no documento.
- **Padronização de maiúsculas:** unificar nomes próprios, biomas e termos recorrentes (ex.: sempre **Cerrado**, nunca alternando entre `Cerrado` e `cerrado`).
- **Contagens cruzadas:** conferir se a quantidade de logos, gravuras, grafismos, ícones e lâminas citada na capa, sumário e central de downloads corresponde exatamente aos itens presentes nas páginas.
