---
name: repertorio-multimodal
description: >-
  Pipeline multimodal usando Gemini (visão + áudio) e PySceneDetect para decupar vídeos
  colocados em repertorio/videos/, extrair cortes, ritmo de edição, direção de arte e trilha,
  e salvar fichas estruturadas em repertorio/analises/. Ative ao analisar vídeos de referência
  ou construir repertório visual e de edição.
source: local (IA_automa-o)
---

# Repertório Multimodal (Gemini + PySceneDetect)

Skill exclusiva do repositório para transformar vídeos de referência em conhecimento estruturado de edição, ritmo e direção de arte.

## Estrutura de Pastas Utilizada

- **Entrada de vídeos**: `repertorio/videos/` (arquivos `.mp4`, `.mov`, `.mkv` — ignorados pelo Git)
- **Referências visuais/frames**: `repertorio/referencias-visuais/`
- **Guias de ritmo e cortes**: `repertorio/estilos-edicao/`
- **Saída das análises**: `repertorio/analises/<slug-do-video>.md`

## Pré-requisitos

- Python 3.10+ com `scenedetect[opencv]` (`pip install scenedetect[opencv]`) e `ffmpeg`
- Acesso ao Gemini com suporte multimodal (vídeo + áudio nativo, ex.: leitura direta do arquivo ou upload via API Gemini)

## Passo a Passo

### 1. Detectar cortes e medir ritmo com PySceneDetect

Execute `scenedetect` para gerar a lista exata de cenas (timestamps e duração média de cada plano) e exportar frames-chave para referência visual:

```bash
scenedetect -i repertorio/videos/exemplo.mp4 \
  detect-adaptive \
  list-scenes -o repertorio/analises/ \
  save-images -n 1 -o repertorio/referencias-visuais/exemplo/
```

Métricas objetivas a extrair do CSV gerado:
- **Total de cortes** e **ASL (Average Shot Length)** em segundos.
- **Cortes nos primeiros 3 segundos** (gancho / hook).
- **Variação de ritmo** (aceleração em momentos de tensão vs. respiro em explicações).

### 2. Análise multimodal com Gemini (olhos + ouvidos)

Envie o vídeo (ou versão otimizada via `scripts/otimizar_midia.py` se o arquivo original for muito pesado) junto com o CSV de cortes do PySceneDetect e analise simultaneamente **imagem e áudio**:

1. **Gancho (0s a 5s)**: o que prende atenção visualmente e sonoramente nos primeiros segundos.
2. **Ritmo de corte e transições**: relação entre cortes e batida da música, J-cuts/L-cuts, jump cuts, zooms secos vs. câmera fluida.
3. **Direção de arte e cor**: paleta predominante, contraste, iluminação, enquadramentos, tipografia de legendas/títulos, textura e grain.
4. **Design de som e voz**: cadência da locução, uso de SFX (whooshes, risers, hits), ducking da trilha musical e pausas intencionais.
5. **Estrutura narrativa**: divisão em blocos (Hook -> Contexto -> Desenvolvimento -> Clímax/Prova -> Fechamento/CTA).

### 3. Salvar ficha padronizada em `repertorio/analises/`

Crie `repertorio/analises/<slug-do-video>.md` seguindo esta estrutura:

```markdown
# Análise de Repertório: <Título / Referência>

- **Arquivo local**: `repertorio/videos/<arquivo>`
- **Duração**: `MM:SS` | **Total de cortes**: `N` | **ASL**: `X.Xs`
- **Estilo principal**: ex.: documentário ágil / motion editorial / tutorial direto

## 1. Gancho (0-5s)
## 2. Ritmo de Edição e Cortes (com timestamps)
## 3. Direção de Arte, Cor e Tipografia
## 4. Áudio, Voz e Sound Design
## 5. O que replicar no nosso fluxo (Premiere / After Effects / Blender)
## 6. O que evitar
```

Se identificar um padrão recorrente que mereça virar preset de edição, registre o resumo em `repertorio/estilos-edicao/`.

## Regras

- Nunca versione vídeos brutos pesados no Git (mantenha-os em `repertorio/videos/`, já coberto pelo `.gitignore`).
- Antes de subir vídeos grandes para análise multimodal, reduza resolução/bitrate usando `scripts/otimizar_midia.py` (ex.: 720p CRF 28) para economizar banda e tokens.
- Baseie todas as observações em timestamps reais do PySceneDetect e do áudio/vídeo observado; nunca invente cortes ou cores.
