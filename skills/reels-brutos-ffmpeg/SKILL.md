---
name: reels-brutos-ffmpeg
description: >-
  Pipeline completo de edição de vídeos verticais (1080×1920) a partir de filmagens brutas
  reais (celular/câmera 10-bit HLG) via FFmpeg + Whisper no terminal. Previne tremores de
  câmera, pisca-pisca de legenda dinâmica, áudio de bastidor vazado, diferença de volume
  entre falas, trilha com clima errado, cor lavada e efeito fantasma em transições.
source: local (IA_automa-o) | refs: FFmpeg, libvidstab, Whisper
---

# Reels com Filmagens Brutas via Terminal (`FFmpeg + Whisper`)

Use esta skill sempre que produzir Reels verticais (`1080×1920`, `30fps`, `H.264`) a partir de **vídeos brutos reais** (clientes falando, obras, imóveis, bastidores ou tours) — seja no formato **Depoimento Emocional com Vozes Reais** ou **Portfólio Técnico no Ritmo da Batida**.

*(Para apresentações de identidade visual feitas a partir de mockups estáticos e narração TTS, use `reels-marca-vertical`; para decupagem de silêncios exportando XML para o Adobe Premiere, use `edicao-video-terminal`.)*

---

## 1. Pré-Análise Obrigatória dos Brutos (`prepara_brutos.py`)

Antes de escrever qualquer script de montagem, execute o script auxiliar [`scripts/prepara_brutos.py`](scripts/prepara_brutos.py) na pasta do projeto:

```bash
python scripts/prepara_brutos.py "Assets/01_Videos_Brutos" "Assets/_preview_gemini"
```

Ele gera automaticamente em poucos segundos:
- `inventario.json` com resolução, orientação, FPS, detecção de **10-bit / HLG**, duração e volume médio/pico de áudio de cada clipe.
- Grades leves `*_frames.jpg` (início, meio e fim) e áudios `*.mp3` mono `32kbps` para decupagem rápida sem estourar tokens ou limite de tamanho.

---

## 2. Cor, Enquadramento e Estabilização (Zero Tremor)

1. **Conversão 10-bit / HLG → SDR BT.709 obrigatória:**
   Sempre verificar `pix_fmt` e `color_transfer` no `ffprobe`. Celulares recentes gravam em `yuv420p10le` / `arib-std-b67` (HLG). Converta para `BT.709` (`zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p` ou equivalente validado em 1 frame antes do render completo) para não entregar imagem lavada ou estourada.
2. **Full-bleed 9:16 (PROIBIDO caixinhas borradas):**
   Se todos os brutos já forem `9:16`, preencher `1080×1920` direto. Se houver take horizontal pontual, fazer crop inteligente centralizado no sujeito com pan suave — nunca colocar em moldura sobre fundo borrado/espelhado.
3. **Estabilização em 2 passos por padrão em todo B-roll na mão:**
   - Aplicar `vidstabdetect=shakiness=7:accuracy=15` → `vidstabtransform=smoothing=18:optzoom=1:zoom=4:interpol=bicubic,unsharp=5:5:0.4:3:3:0.0`.
   - **Takes caminhando (passos / entrada de porta):** usar estabilização reforçada (`smoothing=30..35`, `zoom=6`) + opcionalmente leve slow-motion (`0.8x`) e **cortar fora** a parte final onde o passo balança demais.
   - Se o FFmpeg local não tiver `libvidstab`, usar fallback via OpenCV (estimativa afim + suavização gaussiana da trajetória + crop de 5–6%).
4. **Coesão de balanço de branco:**
   Comparar frames de cenas vizinhas (ex.: sala vs. cozinha) e neutralizar desvios amarelados/azulados com `colorbalance` antes da montagem final.

---

## 3. Áudio, Vozes Reais e Escolha de Trilha

1. **Zero áudio de bastidor:**
   Todo clipe de B-roll (fachada, ambientes, detalhes, caminhadas) entra **100% MUDO**.
2. **Normalização individual por clipe de fala (CRÍTICO):**
   Falas gravadas em momentos ou distâncias diferentes (ex.: um take perto do celular e outro mais longe no mesmo banco/obra) **nunca** podem ser apenas somadas na mesma faixa. Para **cada** trecho de fala selecionado:
   - Corte pausas mortas e palavras soltas no final antes de ruído.
   - Aplique cadeia vocal: redução de ruído (`afftdn` / `anlmdn`), `highpass=f=85`, `lowpass=f=12000`, ganho de presença (`+3dB a +4dB` em `2.5kHz–3.5kHz`), compressor suave (`acompressor`) e **normalização individual de fala** (`loudnorm` / `dynaudnorm`) para que todas as falas tenham exatamente o mesmo volume claro e presente.
3. **Ducking forte + Master `-14 LUFS`:**
   Abaixar a trilha em `-14dB a -16dB` sempre que houver voz falada (sidechain/envelope suave), retornando nas pausas e nos B-rolls sem fala.
4. **Regra de clima musical (Tom Maior vs. Tom Menor):**
   - Histórias de **conquista, gratidão, entrega de chave, realização ou prova social** exigem trilha **esperançosa e luminosa em tom maior** (*uplifting emotional piano & warm strings*). **Proibido** usar piano lento em tom menor com cara de tristeza/luto só porque o briefing pede "emocional".
   - Vídeos de **portfólio técnico / ritmo** usam trilha percussiva marcada, com cortes secos dentro das cenas sincronizados nos beats detectados.

---

## 4. Legendas Dinâmicas, Transições e Marca

1. **Legenda dinâmica SEM "pisca-pisca" de fundo (REGRA DE OURO):**
   - Gerar timestamps por palavra com **Whisper local** apenas nos trechos de fala usados.
   - Exibir em blocos curtos de 2–4 palavras, fonte geométrica bold branca (`#FFFFFF`) com a **palavra ativa destacada** na cor principal da marca (ex.: `#D4AF38`).
   - **PROIBIDO** embutir retângulo/degradê escuro individual dentro de cada PNG/evento de legenda — isso faz a barra escura piscar a cada troca de frase.
   - **Solução correta:** usar **um único degradê inferior contínuo** (fade-in no início do bloco de diálogo e fade-out no fim) **ou** apenas sombra projetada limpa + contorno discreto direto nas letras.
2. **Transições sem efeito fantasma:**
   - **Nunca** usar `xfade` longo (`>0.2s`) entre dois ângulos do mesmo objeto (ex.: porta fechada → porta aberta), pois gera dupla exposição/porta fantasma. Nesses casos, usar **corte seco** ou transição curta de `0.15s`.
   - Em vídeos técnicos/ritmados, manter **corte seco na batida dentro dos blocos** e usar `xfade` rápido (`0.18s`, ex.: `smoothleft`) + whoosh super sutil (`-16dB`) apenas nas viradas entre blocos.
3. **Marca d'água e fechamento:**
   - A marca d'água no canto superior esquerdo deve ter **sombra projetada suave** (ou gradiente superior de 15%) para não desaparecer sobre tetos/paredes claras.
   - Respeitar as safe zones do Instagram Reels (legendas acima de 22% da base e tudo longe da coluna direita de ícones).
   - Fechamento com dip-to-black limpo (`0.22s`), entrada animada oficial do logotipo da marca e fade-out suave da trilha nos últimos `1.2s–1.5s`.

---

## 5. Performance e QA Antes de Entregar

- Usar `-preset fast` (ou `h264_qsv` / `h264_nvenc` quando disponível) nos testes e builds intermediários.
- Sempre extrair frames de QA de cada cena, das legendas dinâmicas e do fechamento em `build/<versao>/qa_frames/` e inspecionar visualmente antes de concluir.
- No Windows, ao concluir builds longos no terminal, emitir alerta sonoro (`winsound.Beep`).
