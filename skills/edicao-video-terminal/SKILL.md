---
name: edicao-video-terminal
description: >-
  Pipeline de edição automatizada no terminal usando WyattBlue/auto-editor (--export premiere)
  e FFmpeg para cortar silêncios, trechos parados e normalizar áudio/vídeo, gerando XML pronto
  para ajuste fino no Adobe Premiere Pro. Ative ao automatizar decupagem, corte de silêncio ou
  preparo de timeline via CLI.
source: local (IA_automa-o) | refs: WyattBlue/auto-editor, FFmpeg
---

# Edição de Vídeo no Terminal (`auto-editor` + FFmpeg)

Skill para fazer o trabalho pesado de decupagem e corte de silêncio direto no terminal e entregar uma timeline XML limpa pronta para refinamento no **Adobe Premiere Pro** (manualmente ou via skill `adobe-premiere-mcp`).

## Pré-requisitos

- **FFmpeg** instalado (`brew install ffmpeg`)
- **auto-editor** (`WyattBlue/auto-editor`) instalado (`pip install auto-editor`)

Verifique a instalação antes de rodar:

```bash
ffmpeg -version | head -n 1
auto-editor --version
```

## Pipeline Padrão

### 1. Inspeção rápida do arquivo bruto (ffprobe)

Sempre confira codec, taxa de quadros (FPS), resolução e áudio antes de cortar (FPS variável de celular pode causar dessincronia no Premiere):

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=codec_name,width,height,r_frame_rate,avg_frame_rate \
  -of default=noprint_wrappers=1 entrada.mp4
```

Se `r_frame_rate` e `avg_frame_rate` divergirem (VFR — Variable Frame Rate), normalize primeiro para CFR com FFmpeg:

```bash
ffmpeg -i entrada.mp4 -c:v libx264 -preset fast -crf 18 -r 30 -c:a aac -b:a 192k entrada_cfr.mp4
```

### 2. Corte de silêncios e exportação XML para Premiere (`auto-editor`)

Gera o arquivo `.xml` (Final Cut Pro XML compatível com Adobe Premiere Pro) mantendo os arquivos originais intactos e sem re-encodar o vídeo:

```bash
auto-editor entrada_cfr.mp4 \
  --edit audio:threshold=4% \
  --margin 0.15s,0.2s \
  --export premiere \
  --output timeline_premiere.xml
```

Ajustes úteis de parâmetros:
- `--edit audio:threshold=4%` (aumente para `6%` em ambientes com ruído de fundo; reduza para `2%` em microfone tratado).
- `--margin 0.15s,0.2s` (respiro antes e depois da fala para evitar cortes secos demais).
- `--edit "(or audio:4% motion:2%)"` (mantém partes sem fala quando há movimento relevante em tela, útil para screencasts/tutoriais).
- Para pré-visualizar rapidamente em MP4 sem abrir o Premiere: remova `--export premiere` e use `--output preview_cortado.mp4`.

### 3. Preparo de áudio (normalização de loudness para voz)

Quando precisar entregar áudio pronto ou limpar o ganho antes da montagem:

```bash
ffmpeg -i entrada_cfr.mp4 -vn -af "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11" -c:a pcm_s16le audio_limpo.wav
```

### 4. Handoff para o Adobe Premiere Pro

1. Importe `timeline_premiere.xml` no Premiere (`File -> Import`).
2. Mantenha o arquivo de mídia referenciado no mesmo caminho absoluto usado durante o `auto-editor`.
3. Para ajustes finos automatizados (inserir B-roll, marcadores, efeitos, MOGRTs ou exportação final), acione a skill [`adobe-premiere-mcp`](../adobe-premiere-mcp/SKILL.md).

## Boas Práticas

- Nunca sobrescreva o arquivo bruto original; gere saídas em pasta temporária ou com sufixo (`_cfr`, `_cut`, `_premiere.xml`).
- Em gravações longas, teste o threshold de silêncio em um recorte de 30 segundos com FFmpeg (`-t 30`) antes de processar o vídeo inteiro.
- Não versione arquivos `.mp4`, `.mov`, `.mkv` ou `.wav` pesados no repositório.
