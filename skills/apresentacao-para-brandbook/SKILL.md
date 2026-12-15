---
name: apresentacao-para-brandbook
description: >-
  Lê e audita apresentações existentes de identidade visual (PDF, PPTX, HTML ou pastas de
  slides/imagens) usando extração Python e visão multimodal do Gemini para produzir um
  brand.json fiel (sem inventar cores ou fontes) e gerar um Brandbook completo ou um Guide
  Visual técnico. Ative sempre que o usuário pedir para transformar uma apresentação de marca
  em Brandbook ou Guide Visual.
source: local (IA_automa-o) | integra brandbook-profissional e guide-visual-profissional
---

# Apresentação de Marca -> `brand.json` -> Brandbook ou Guide Visual

Skill dedicada a converter apresentações reais de identidade visual em documentação oficial de marca com **fidelidade absoluta** ao material original.

## Princípio Central: Zero Invenção

Você está **proibido** de inventar cores, códigos HEX/RGB/CMYK, nomes de fontes, slogans, medidas de área de proteção ou variações de logo que não estejam presentes na apresentação ou fornecidos explicitamente pelo usuário.

- Tudo que for confirmado no material entra no `brand.json` com `"source": "presentation"` ou `"user"`.
- Tudo que faltar ou estiver ilegível entra em `"open_questions"` para validação rápida com o usuário antes da geração final.

---

## Etapa 1: Ingestão e Extração Técnica (Python + Visão Multimodal)

Conforme o formato entregue pelo usuário, combine extração estruturada de dados com inspeção visual pelo Gemini:

### A. PDF (`.pdf`)
Extraia texto, metadados de fontes incorporadas e renderize páginas relevantes em imagens leves (ou leia páginas diretamente via visão multimodal) para auditar cores, grid e mockups:

```bash
# Extrair texto e links com pypdf (quando disponivel)
python3 -c "
from pypdf import PdfReader
r = PdfReader('apresentacao.pdf')
for i, p in enumerate(r.pages, 1):
    print(f'=== PAGINA {i} ===')
    print(p.extract_text() or '')
"
```

Se precisar renderizar páginas para inspeção visual sem estourar tokens, converta com `pdftoppm -png -r 150 apresentacao.pdf /tmp/slides/slide` e comprima com `scripts/otimizar_midia.py` antes da leitura visual.

### B. PowerPoint (`.pptx`)
Extraia texto, cores de tema, fontes e imagens embutidas usando `python-pptx` (há referência em `skills/apresentacao-marca-html/scripts/extract-pptx.py`) e inspecione visualmente os slides exportados.

### C. HTML (`.html`)
Leia o arquivo diretamente e inspecione `:root`, variáveis CSS, `@font-face`, SVGs inline, códigos HEX/RGB/OKLCH e textos de cada slide.

### D. Pasta de Slides / Imagens (`.png`, `.jpg`, `.webp`)
Liste os arquivos em ordem sequencial, otimize se forem muito pesados (`scripts/otimizar_midia.py`) e audite cada slide com visão multimodal do Gemini.

---

## Etapa 2: Auditoria Completa dos Elementos Reais da Marca

Mapeie sistematicamente cada item encontrado na apresentação:

1. **Identidade Estratégica e Conceito**: nome da marca, tagline, manifesto, posicionamento, público-alvo, pilares e atributos de personalidade.
2. **Sistema de Logo**: versão principal, horizontal, vertical, símbolo/ícone, monocromática, negativa, grade de construção, área de proteção (`x`), redução mínima e usos incorretos mostrados nos slides.
3. **Paleta Cromática Exata**: todos os códigos HEX, RGB, CMYK e Pantone citados (e, se houver apenas swatch visual sem código escrito, amostre o pixel real em Python com Pillow e marque como `"sampled_confirm": true` para aprovação do usuário).
4. **Tipografia Real**: famílias exatas (display, corpo, auxiliar/mono), pesos, caixa (maiúsculas/mistas), tracking e usos.
5. **Elementos Gráficos e Mockups**: padrões, grafismos, estilo fotográfico, ícones e aplicações reais exibidas na apresentação.
6. **Tom de Voz**: traços verbais, exemplos de copy e termos próprios da marca.
7. **Links Externos para o Entregável (Obrigatório perguntar ao usuário)**:
   - Link para download dos arquivos da logo (ex.: Dropbox / Google Drive) -> página de Marca;
   - Link para download das fontes -> página de Tipografia;
   - Link para templates / mockups / pasta de assets -> página de Aplicações.

---

## Etapa 3: Gerar `brand.json` Fiel (Fonte Única da Verdade)

Salve `brand.json` na pasta do projeto do cliente antes de escrever qualquer HTML. Baseie-se no schema de [`skills/brandbook-profissional/references/brand-json.md`](../brandbook-profissional/references/brand-json.md) acrescido dos blocos de links e rastreabilidade:

```json
{
  "brand": {
    "name": "Nome Exato da Marca",
    "tagline": "Tagline real da apresentacao",
    "source_presentation": "caminho/ou/nome-do-arquivo",
    "deliverable_type": "brandbook | guide-visual"
  },
  "strategy": {
    "concept": "",
    "manifesto": "",
    "pillars": [],
    "personality": []
  },
  "logo": {
    "variants": [],
    "construction_grid": "",
    "clear_space": "",
    "min_size_digital_px": "",
    "min_size_print_mm": "",
    "misuses": [],
    "download_url": ""
  },
  "colors": [
    {
      "name": "",
      "role": "primary | secondary | neutral | accent",
      "hex": "",
      "rgb": "",
      "cmyk": "",
      "pantone": "",
      "source": "presentation | sampled_confirm"
    }
  ],
  "typography": {
    "primary": { "family": "", "weights": [], "usage": "" },
    "secondary": { "family": "", "weights": [], "usage": "" },
    "download_url": ""
  },
  "voice": {
    "traits": [],
    "do_say": [],
    "dont_say": []
  },
  "applications": {
    "mockups": [],
    "templates_url": ""
  },
  "open_questions": []
}
```

Se `open_questions` não estiver vazio (ou se faltarem os links de download do usuário), apresente um resumo curto e objetivo das lacunas antes de gerar o documento final.

---

## Etapa 4: Ramificação Conforme o Pedido do Usuário

A partir do `brand.json` aprovado, acione **somente** a skill do entregável pedido:

- **Pedido = Brandbook Completo** (narrativa editorial, estratégia, manifesto, spreads completos + sistema visual):
  -> Siga [`skills/brandbook-profissional/SKILL.md`](../brandbook-profissional/SKILL.md).
- **Pedido = Guide Visual Técnico** (manual direto, técnico e rápido de consulta: logo, grid, respiro, redução mínima, usos incorretos, paleta HEX/RGB/CMYK, tipografia e aplicações):
  -> Siga [`skills/guide-visual-profissional/SKILL.md`](../guide-visual-profissional/SKILL.md).

---

## Etapa 5: Empacotamento e Exportação dos 3 Arquivos Finais

1. Garanta que **todos os textos** passem pelo padrão [`skills/texto-humano/SKILL.md`](../texto-humano/SKILL.md) (sem travessões, sem emojis e sem clichês de IA).
2. Garanta que **todos os botões de download** (logo, fontes, templates) tenham `<a href="..." target="_blank" rel="noopener noreferrer">` e sejam renderizados como texto/botões vetoriais clicáveis.
3. Execute o pipeline oficial de exportação:
   ```bash
   python3 scripts/exportar_branding.py caminho/do/documento.html --output-dir caminho/saida/
   ```
   Entregando sempre:
   - `*-standalone.html` (100% offline, assets incorporados em base64/SVG inline);
   - `*-alta.pdf` (alta definição vetorial com links clicáveis);
   - `*-low.pdf` (versão leve ~130-150 DPI com texto vetorial nítido e links clicáveis intactos).
