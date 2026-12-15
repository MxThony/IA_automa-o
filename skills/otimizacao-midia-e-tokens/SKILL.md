---
name: otimizacao-midia-e-tokens
description: >-
  Reduz peso de imagens, vídeos e textos antes de enviar a modelos multimodais ou publicar,
  usando scripts/otimizar_midia.py (Pillow + FFmpeg), e reduz o consumo de tokens de saída do
  terminal usando rtk-ai/rtk (Rust Token Killer). Ative quando houver mídia pesada ou logs
  extensos no terminal.
source: local (IA_automa-o) | refs: rtk-ai/rtk, FFmpeg, Pillow
---

# Otimização de Mídia e Economia de Tokens (`otimizar_midia.py` + `rtk`)

Skill voltada a duas frentes complementares:
1. **Otimização leve de mídia** (imagens, vídeos e textos) para reduzir banda, tempo de upload e tokens visuais.
2. **Compressão de saída de terminal** com **`rtk-ai/rtk`** (Rust Token Killer) para evitar que logs extensos de `git`, `pytest`, `npm`, `cargo`, `ls` e `find` consumam a janela de contexto.

---

## Parte 1: Otimização de Imagens e Vídeos (`scripts/otimizar_midia.py`)

### Quando otimizar antes de enviar para IA

- Imagens maiores que `1920px` ou acima de `500 KB` (PNGs pesados de screenshot ou câmera): converter para **WebP** ou **JPG** redimensionado economiza tempo e tokens de visão sem perda relevante de leitura.
- Vídeos brutos (`4K` / bitrate alto) antes de análise multimodal no Gemini: reduzir para `720p` com `CRF 28` e áudio mono `64k` reduz o tamanho em até 85-95%.

### Comandos

```bash
# Comprimir uma imagem para WebP (padrão max 1600px, qualidade 82)
python3 scripts/otimizar_midia.py imagem.png --format webp --max-width 1600 --quality 82

# Comprimir para JPG (compatibilidade ampla)
python3 scripts/otimizar_midia.py foto.png --format jpg --quality 85

# Comprimir um vídeo para análise multimodal ou envio rápido
python3 scripts/otimizar_midia.py repertorio/videos/bruto.mp4 --video-height 720 --crf 28

# Processar uma pasta inteira de imagens/vídeos mantendo originais intactos
python3 scripts/otimizar_midia.py ./brutos --output-dir ./otimizados --format webp
```

### Textos e Logs Grandes

- Evite ler arquivos inteiros de log/JSON no contexto do agente.
- Filtre antes no terminal (`head`, `tail`, `rg`, `jq`, ou `rtk`) para trazer apenas as linhas relevantes.

---

## Parte 2: Economia de Tokens no Terminal com `rtk-ai/rtk`

O [`rtk-ai/rtk`](https://github.com/rtk-ai/rtk) é um proxy CLI em Rust que intercepta saídas verbosas de comandos de desenvolvimento e entrega resumos compactos de 60% a 90% menores mantendo erros, diffs e caminhos essenciais.

### Instalação (macOS)

```bash
brew install rtk
# ou via Cargo:
cargo install --git https://github.com/rtk-ai/rtk
```

### Uso no Dia a Dia

Prefixe comandos verbosos com `rtk`:

```bash
rtk git status
rtk git diff
rtk git log -n 10
rtk pytest
rtk npm test
rtk ls -la
```

Para auditar quanto foi economizado em tokens:

```bash
rtk gain
```

### Integração Opcional com Hooks de Agentes

O `rtk` suporta instalação de hook automático (`rtk init -g`) em clientes compatíveis para reescrever comandos verbosos automaticamente, ou uso explícito por comando quando preferir controle manual.

## Checklist de Economia de Contexto

- [ ] Leia primeiro `skills/INDEX.md` e carregue apenas o `SKILL.md` necessário.
- [ ] Use `scripts/otimizar_midia.py` antes de subir imagens/vídeos pesados para análise multimodal.
- [ ] Prefira `rtk <comando>` ou filtros (`rg`, `head`, `tail`) em vez de despejar centenas de linhas de log no contexto.
- [ ] Delegue revisões e subtarefas simples/repetitivas para modelos baratos via `scripts/llm_router.py` (GitHub Models).
