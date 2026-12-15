---
name: html-standalone
description: >-
  Empacota apresentações de marca, brandbooks e guides visuais em um único arquivo .html
  100% offline (CSS inline, JS inline, SVGs inline, fontes woff2 em base64 ou fallback limpo
  e imagens otimizadas em WebP/JPG base64), usando scripts/exportar_branding.py, Y2Z/monolith
  ou vite-plugin-singlefile. Ative ao preparar entregáveis HTML portáteis e offline.
source: local (IA_automa-o) | refs: Y2Z/monolith, richardtallent/vite-plugin-singlefile
---

# HTML Standalone (Arquivo Único 100% Offline)

Skill padrão do estúdio para garantir que toda **Apresentação de Marca**, **Brandbook** ou **Guide Visual** funcione perfeitamente ao abrir um único arquivo `.html` em qualquer computador, mesmo sem internet e sem servidor local.

## Requisitos de um HTML Standalone Profissional

1. **CSS e JS 100% inline**: todo estilo dentro de `<style>` e toda interatividade dentro de `<script>` no próprio arquivo (zero `<link rel="stylesheet" href="./...">` ou `<script src="./...">` soltos).
2. **Logos, ícones e grades construtivas em SVG inline**: preserva nitidez infinita tanto na tela quanto nos PDFs Alta e Low (nunca converta logo vetorial em PNG borrado).
3. **Imagens fotográficas/mockups otimizadas em Base64 (`data:image/webp;base64,...` ou `data:image/jpeg;base64,...`)**:
   - Redimensione para a largura real de exibição (normalmente `1600px` a `1920px` máx. em slides 16:9).
   - Comprima com Pillow/WebP ou JPEG qualidade `82-86` antes de codificar em base64 para evitar arquivos HTML gigantes de 80 MB.
4. **Fontes embarcadas (`woff2` em base64) ou fallback limpo**:
   - Preferencial: embutir arquivos `.woff2` locais via `@font-face { src: url("data:font/woff2;base64,...") format("woff2"); }` para funcionamento 100% offline.
   - Se usar Google Fonts / Fontshare em rascunho online, declare sempre uma pilha de fallback limpa e coerente (`font-family: "Fonte Principal", "Helvetica Neue", Arial, sans-serif;`) e valide antes da entrega offline.
5. **Regras de links e impressão em PDF**:
   - Todo link externo deve usar `target="_blank" rel="noopener noreferrer"`.
   - Inclua regras `@media print` e `@page` garantindo `print-color-adjust: exact; -webkit-print-color-adjust: exact;` e quebra limpa por slide/spread (`break-after: page;`) sem cortar botões nem links.

---

## Opção 1: Empacotador Nativo do Repositório (`scripts/exportar_branding.py`) — Padrão

O script `scripts/exportar_branding.py` já realiza o empacotamento standalone automaticamente (inlining de CSS, JS, SVGs, fontes `.woff2/.ttf` e imagens locais otimizadas com Pillow em base64) e opcionalmente gera os PDFs Alta e Low no mesmo comando:

```bash
# Gera *-standalone.html + *-alta.pdf + *-low.pdf
python3 scripts/exportar_branding.py projeto/brandbook.html --output-dir projeto/entregaveis/

# Gera apenas o HTML standalone (sem PDFs)
python3 scripts/exportar_branding.py projeto/brandbook.html --only-standalone --output-dir projeto/entregaveis/
```

## Opção 2: `Y2Z/monolith` (CLI Rust para páginas com assets externos/HTTP)

Quando o HTML de origem referenciar assets externos via HTTP/HTTPS (como Google Fonts CDN ou URLs remotas) e você quiser congelar tudo em um arquivo único pelo terminal:

```bash
# Instalação no macOS
brew install monolith

# Empacotamento completo (mantendo CSS, JS, fontes e imagens embarcadas)
monolith projeto/index.html -o projeto/entregaveis/documento-standalone.html
```

Flags úteis do `monolith`:
- `-I` / `--isolate`: bloqueia acessos externos em tempo de execução.
- `-j` / `--no-js`: remove JS se o documento for puramente estático (não use em apresentações interativas).

## Opção 3: `richardtallent/vite-plugin-singlefile` (Projetos com build Vite/React)

Quando o projeto de apresentação ou brandbook for desenvolvido em Vite (React/TypeScript):

```bash
npm install -D vite-plugin-singlefile
```

No `vite.config.ts`:

```ts
import { defineConfig } from "vite";
import { viteSingleFile } from "vite-plugin-singlefile";

export default defineConfig({
  plugins: [viteSingleFile()],
  build: {
    assetsInlineLimit: 100000000,
    cssCodeSplit: false,
  },
});
```

---

## Checklist de Verificação do Standalone

- [ ] Abrir `*-standalone.html` via `file://` no navegador com a aba Network aberta: **0 requisições quebradas**.
- [ ] Todos os SVGs de logo e grades construtivas nítidos em zoom 400%.
- [ ] Tamanho do arquivo saudável (imagens otimizadas antes do base64).
- [ ] Todos os links externos abrem em nova aba (`target="_blank" rel="noopener noreferrer"`).
- [ ] Modo impressão (`@media print`) renderiza exatamente 1 slide/spread por página sem cortes.
