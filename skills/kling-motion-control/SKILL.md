---
name: kling-motion-control
description: >-
  Fluxo operacional em português para controle e transferência de movimento na Kling AI via CLI oficial
  (`kling motion_control` e `kling omni_ref_video`) combinado com engenharia de prompt anti-artefato:
  trava de direção do olhar, fidelidade exata ao vídeo de referência, estabilidade anatômica de tronco e mãos
  e continuidade rigorosa de roupa, iluminação e cenário. Ative ao gerar ou revisar prompts e comandos
  de Motion Control, Omni Reference, clone/avatar em movimento ou transferência de gestos/câmera na Kling.
---

# Kling Motion Control & Omni Reference (CLI + Prompt Anti-Artefato)

Guia operacional para produzir vídeos consistentes na Kling AI usando exclusivamente a CLI oficial (`kling`), unindo transferência de movimento precisa (`motion_control` e `omni_ref_video`) com prompts estruturados em inglês focados em eliminar artefatos de olhar, mãos, tronco, roupa e cenário.

---

## Quando Usar

- Transferência de movimento, gestos, fala/expressão corporal ou coreografia de um vídeo de referência para um personagem ou clone em foto (`kling motion_control`).
- Composição avançada combinando imagem do personagem, vídeo de referência (movimento/câmera/edição), cenário separado, áudio ou Elements reutilizáveis (`kling omni_ref_video`).
- Revisão ou criação de prompts anti-artefato para Kling 2.6, 3.0, 3.0 Omni e 4.0 / 4.0 Flash.

**Quando não usar:** para geração pura de imagem estática (`text_to_image` / `image_to_image`) ou criação isolada de áudio (`text_to_audio`). Nesses casos, siga a skill oficial `kling-cli`.

---

## Pré-requisitos e Validação Obrigatória

1. CLI oficial `kling` instalada e autenticada via OAuth (`kling login`). Nunca usar cookies, tokens colados manualmente ou chamadas HTTP diretas.
2. Antes de qualquer geração (cada envio consome créditos/inspiração), valide a conta, os modelos ativos e o saldo:

```zsh
kling who_am_i
kling account
```

3. Consulte os parâmetros reais declarados pelo servidor para o comando escolhido (nunca invente flags ou IDs de modelo):

```zsh
kling motion_control --help
kling omni_ref_video --help
```

---

## Checklist Anti-Retrabalho (Ordem de Execução)

Siga esta ordem obrigatória antes de enviar qualquer geração paga na Kling. Cada item evita desperdício de créditos e retrabalho de montagem:

1. **Verificação de entrada (sem compressão):** inspecione primeiro resolução, fps e bitrate do vídeo bruto com `ffprobe`. Se o vídeo vier comprimido (ex.: WhatsApp 720p ou bitrate baixo com borrado de compressão), **alerte o usuário antes de começar** para enviar o arquivo original via AirDrop ou Google Drive, evitando gastar créditos remasterizando trechos que deveriam ficar intactos.
2. **Transcrição e cortes ANTES de gerar na IA:** rode o Whisper local (`word_timestamps=True`) sobre o áudio original antes de fatiar ou gerar qualquer clipe. Apresente o texto transcrito ao usuário para validação rápida de gírias e contrações em PT-BR (ex.: *"Ó, galerinha,"*, *"vai aprendendo, ó,"*) e crave os timestamps exatos das palavras-gatilho (`t1`, `t2`...) checando o envelope de áudio/frames para não iniciar blocos no meio de giros borrados de câmera.
3. **Regra Free-First (`HF_TOKEN`):** priorize primeiro o teste gratuito com `scripts/wan_test.py --mode animate` (Wan 2.2 ZeroGPU), usando `HF_TOKEN` do `.env` quando disponível para ampliar a cota. Só acione a Kling Pro (via CLI/MCP oficial usando créditos da assinatura) **após mostrar o resultado/bloqueio e receber confirmação explícita do usuário**.
4. **Escolha obrigatória de modo na Kling (`omni_ref_video` vs. `motion_control`):**
   - Use **`kling omni_ref_video` (`kling-video-v4_0`, `--video` com áudio original + `--image`, `--aspect_ratio auto --enable_audio false --keepOriginalSound true`, prompt iniciando com `Edit 视频1.`)** SEMPRE que houver troca de roupa ou cenário dentro do mesmo take, pessoa falando (lip-sync), câmera na mão (*handheld*) ou interação física da mão com roupa/objetos.
   - Reserve `kling motion_control` apenas para animar um personagem/foto totalmente novo sem necessidade de continuidade de enquadramento, câmera na mão ou física de tecido do vídeo-guia.
5. **Trava de luz e foco desde o frame 1:** no prompt do `omni_ref_video`, declare explicitamente **foco óptico 100% nítido no rosto e nos olhos desde o primeiro frame até o final** (zero desfoque inicial ou *focus hunting*) e **direção de luz constante do primeiro ao último frame** casando com o lado iluminado do vídeo original (ex.: luz suave vindo da frente-esquerda, sem a luz trocar de lado, sem saltos de exposição e sem o cenário girar no meio do clipe).
6. **Reaproveitamento de blocos:** salve todos os blocos gerados em `_cortes_blocos/` dentro da pasta do projeto. Em ajustes de timing de corte, mixagem de áudio ou correção de legenda, **nunca regere blocos já aprovados na Kling**: reajuste apenas o corte, áudio e legenda via FFmpeg sobre os arquivos locais já baixados.

---

## Decisão Rápida: `motion_control` vs. `omni_ref_video`

| Objetivo | Comando CLI | Modelos típicos (`who_am_i`) | Quando escolher |
| :--- | :--- | :--- | :--- |
| Transferir movimento/gestos de um vídeo para uma cena nova ancorada na foto | `kling motion_control` | `kling-video-v3_0` (padrão), `kling-video-v2_6` | Animar uma foto com enquadramento/câmera próprios da foto (dança, coreografia, avatar partindo de retrato fixo) sem depender de continuidade de corte com o vídeo bruto. |
| **Trocar roupa ou cenário dentro do mesmo take** (preservando enquadramento, câmera na mão, lip-sync e física mão-tecido) | `kling omni_ref_video` | `kling-video-v4_0` (preferencial), `kling-video-v3_0_omni` | **Obrigatório para cortes secos/continuidade no mesmo take:** edita diretamente sobre o vídeo bruto (`--video` com áudio + `--image`, prompt iniciando com `Edit 视频1.`, `--aspect_ratio auto`, `--enable_audio false --keepOriginalSound true`). |
| Combinar múltiplas imagens, câmera de referência ou Elements | `kling omni_ref_video` | `kling-video-v4_0`, `kling-video-v4_0_flash`, `kling-video-v3_0_omni` | Compor sujeito (`图片1`) + cenário (`图片2`) + câmera/movimento (`视频1`) ou vincular Elements (`<<<id>>>`). |

> **Regra de Ouro (Mesmo Take vs. Take Novo):** nunca use `kling motion_control` quando o objetivo for fazer corte seco trocando roupa ou cenário dentro do **mesmo take** filmado na mão (*handheld*). O `motion_control` reconstrói o plano a partir da foto estática, causando salto de enquadramento/posição do rosto, congelamento de câmera, perda de interação da mão beliscando o tecido e queda de lip-sync. Para trocas invisíveis no mesmo take, use sempre **`kling omni_ref_video`** (`--video` com áudio original + `--image`, prompt `Edit 视频1. ...`, `--aspect_ratio auto --enable_audio false --keepOriginalSound true`).

---

## Padrão de Prompt Anti-Artefato

Regras de engenharia de prompt validadas para Kling 3.0 e 4.0 (alinhadas às diretrizes da Kling e ao padrão `kling-ai-prompt-generator`):

1. **Escreva o prompt final em inglês:** a aderência é maior e o limite de caracteres é mais amplo. Mantenha em português apenas falas entre aspas ou textos exibidos na tela, se houver.
2. **Escreva restrições como fatos positivos:** nos modelos 3.0 e 4.0, listas gigantes de negative prompts pioram a coerência. Declare exatamente o que deve permanecer estável e adicione apenas exclusões diretas realmente necessárias (`no subtitles, no background music`, quando aplicável).
3. **Trave a contagem e os papéis dos assets logo no início:** deixe explícito que existe apenas um sujeito (`EXACTLY 1 SUBJECT, NO DUPLICATES`) e o papel exato de cada referência (o que vem da foto vs. o que vem do vídeo).
4. **Atenção à sintaxe de referências (CLI vs. Web App):**
   - No **Web App**, referências usam `@Image1` e `@Video1`.
   - Na **CLI `kling omni_ref_video`**, consulte os nomes de slot em `kling omni_ref_video --help` (normalmente `图片1`, `图片2`, `视频1` nos slots padrão) e use `<<<elementId>>>` para Elements vinculados via `--elements`.
   - Na **CLI `kling motion_control`**, não precisa nomear slots no prompt, pois `--image` é sempre o sujeito e `--video`/`--motionId` é sempre a fonte de movimento.

### Os 4 Travamentos Obrigatórios Anti-Artefato

Inclua estes 4 blocos em todo prompt de personagem/clone com vídeo de referência:

1. **Trava de direção do olhar (Eyeline & Gaze Lock)**
   - Para câmera direta (talking head / apresentador / UGC):
     `Maintain steady, direct eye contact with the camera lens throughout the shot, with natural blinking and grounded facial micro-expressions; keep eye direction locked without wandering gaze.`
   - Para cena narrativa seguindo o olhar da referência:
     `Match the exact eyeline, gaze shifts, and head tilt timing of the reference motion video cleanly, with natural blinking and stable pupil alignment.`

2. **Fidelidade exata ao vídeo de referência (Exact Reference Motion Fidelity)**
   - `Follow the exact body choreography, gesture timing, head turns, shoulder cadence, and pacing of the reference motion video frame for frame. Do not invent extra gestures, sudden cuts, or unrequested camera moves.`

3. **Estabilidade de tronco e mãos (Torso & Hands Anatomical Stability)**
   - `EXACTLY 1 SUBJECT, NO DUPLICATES. Keep torso posture grounded, aligned, and anatomically consistent with natural shoulder proportions. Keep both hands clearly defined with five natural fingers, smooth wrist articulation, and clean separation from clothing and face without finger merging or limb warping.`

4. **Continuidade de roupa, iluminação e cenário (Wardrobe & Environment Continuity)**
   - `Preserve the exact subject identity, facial geometry, hairstyle, skin texture, wardrobe cut, fabric color, prints, background layout, and lighting setup from the reference subject image continuously from first frame to last frame. Reference only the motion from the video; do not carry over the reference video's person, clothing, or room.`

---

## Templates Prontos de Prompt (Inglês)

### Template A: `kling motion_control` (Clone / Apresentador Olhando para Câmera)

```text
EXACTLY 1 SUBJECT, NO DUPLICATES. Preserve the exact facial identity, hairstyle, skin texture, wardrobe, lighting, and static background from the subject image continuously from start to finish. Follow the exact head turns, torso rhythm, hand gesture timing, and pacing of the reference motion video frame for frame without inventing extra gestures or camera motion. Maintain steady, direct eye contact with the camera lens with natural blinking and grounded facial micro-expressions. Keep torso posture anatomically stable and both hands clearly defined with five natural fingers and smooth wrist movement. Reference only the motion from the video; do not carry over the person, clothing, or environment from the motion video. Natural photographic skin detail, sharp focus, consistent exposure, no subtitles, no background music.
```

### Template B: `kling motion_control` (Corpo Inteiro / Coreografia / Movimento Amplo)

```text
EXACTLY 1 SUBJECT, NO DUPLICATES. Keep the exact identity, hair, outfit fabric, colors, footwear, lighting, and environment from the subject image unchanged across every frame. Replicate the exact full-body choreography, foot placement, torso rotation, arm trajectories, and tempo of the reference motion video cleanly. Match the eyeline and head direction of the reference video with natural facial expression. Keep torso alignment physically grounded, limbs proportional, and both hands crisp with five natural fingers throughout fast movement. Transfer only the physical motion from the video; do not carry over the original dancer, outfit, or background. Clean motion physics, realistic fabric movement, no subtitles, no background music.
```

### Template C: `kling omni_ref_video` (Sujeito da Imagem 1 + Movimento/Câmera do Vídeo 1)

```text
[Asset Roles]
图片1 defines the subject, wardrobe, and environment: preserve exact facial features, hairstyle, clothing details, lighting, and room geometry throughout the entire clip.
视频1 defines ONLY the body motion, gesture timing, and camera pacing; do not carry over the person, clothing, or background from 视频1.

[Anti-Artifact Constraints]
EXACTLY 1 SUBJECT, NO DUPLICATES. Maintain steady, direct eye contact with the camera lens with natural blinking. Follow the exact gesture cadence and head movement of 视频1 without adding extra motions. Keep torso posture stable and anatomically consistent, and keep both hands sharply defined with five natural fingers and smooth articulation. Keep clothing folds, colors, lighting, and background elements completely continuous from start to finish.

[Technical & Audio]
Photorealistic camera texture, natural depth of field, stable exposure, no subtitles, no background music.
```

*(Se usar um segundo cenário estático em `--image ./cenario.png`, declare `图片1` como sujeito/roupa e `图片2` como cenário/iluminação).*

---

## Comandos da CLI (Passo a Passo)

### 1. Motion Control com vídeo de referência local (`kling motion_control`)

Restrições técnicas reais verificadas no servidor:
- **Vídeo de movimento:** lado menor `>= 340px`, lado maior `<= 3850px`, `SDR` (evite HDR), duração `3s` a `30s`.
- **`--motionDirection` (obrigatório):**
  - `motion_direction`: segue a orientação do vídeo de movimento (aceita `3s` a `30s`; ideal para corpo inteiro, giros e enquadramentos que acompanham o vídeo).
  - `image_direction`: trava a orientação pela imagem do sujeito (aceita **somente `3s` a `10s`**; ideal para manter o enquadramento exato da foto de retrato/busto).
- **Resolução:** `720p` (padrão/std) ou `1080p` (pro).
- **Áudio original:** `--keepOriginalSound true` (mantém áudio do vídeo de movimento) ou `false`.

```zsh
kling motion_control \
  --model kling-video-v3_0 \
  --image ./sujeito.png \
  --video ./movimento_ref.mp4 \
  --motionDirection motion_direction \
  --resolution 1080p \
  --keepOriginalSound true \
  --prompt "EXACTLY 1 SUBJECT, NO DUPLICATES. Preserve the exact facial identity, hairstyle, wardrobe, lighting, and static background from the subject image continuously. Follow the exact head turns, torso rhythm, and hand gesture timing of the reference motion video frame for frame. Maintain steady, direct eye contact with the camera lens with natural blinking. Keep torso posture grounded and both hands clearly defined with five natural fingers and smooth wrist articulation. Reference only the motion from the video; do not carry over the person, clothing, or room from the motion video. No subtitles, no background music." \
  --poll 300
```

### 2. Motion Control com movimento salvo da biblioteca (`--motionId`)

Nunca envie `--video` e `--motionId` juntos (são mutuamente exclusivos):

```zsh
kling motion_library_list

kling motion_control \
  --model kling-video-v3_0 \
  --image ./sujeito.png \
  --motionId <MOTION_ID> \
  --motionDirection image_direction \
  --resolution 1080p \
  --prompt "EXACTLY 1 SUBJECT, NO DUPLICATES. Preserve exact face, hair, clothing, lighting, and background from the subject image. Keep steady eye contact, grounded torso posture, and five natural fingers on both hands. No subtitles." \
  --poll 300
```

### 3. Omni Reference com imagem + vídeo de referência (`kling omni_ref_video`)

Regras críticas verificadas em `kling omni_ref_video --help`:
- Quando `--video` é fornecido: **`--enable_audio` deve ser `false`**. Nunca habilite `enable_audio=true` e `keepOriginalSound=true` ao mesmo tempo.
- Limites com vídeo em `kling-video-v3_0_omni`: `imagens + elements <= 4`, vídeo MP4/MOV `SDR`, `3–10s`, `<= 200 MB`, `720–2160px`, `24–60fps`. Em `kling-video-v4_0`, confira limites atualizados em `kling who_am_i`.
- Para edição direta de vídeo existente, use o verbo `Edit` no prompt (`Edit 视频1...`) e `--aspect_ratio auto`; para referência criativa, informe proporção explícita (`9:16`, `16:9` ou `1:1`).

```zsh
kling omni_ref_video \
  --model kling-video-v4_0 \
  --image ./sujeito.png \
  --video ./referencia.mp4 \
  --aspect_ratio 9:16 \
  --resolution 1080p \
  --enable_audio false \
  --keepOriginalSound true \
  --prompt "图片1 defines the subject, wardrobe, lighting, and background; preserve them strictly throughout. 视频1 defines only the body motion, hand gestures, and camera pacing; do not carry over the person, outfit, or room from 视频1. EXACTLY 1 SUBJECT, NO DUPLICATES. Maintain direct eye contact with the camera lens, grounded torso alignment, and five natural fingers on both hands. Continuous wardrobe and background, no subtitles, no background music." \
  --poll 300
```

### 4. Com Element reutilizável (`element_list` / `element_get`)

Use quando quiser identidade travada em múltiplos clipes:

```zsh
kling element_list
kling element_get <ELEMENT_ID>

kling motion_control \
  --model kling-video-v3_0 \
  --image ./sujeito.png \
  --video ./movimento_ref.mp4 \
  --motionDirection motion_direction \
  --elements '[{"id":"<ELEMENT_ID>","bindName":"Presenter"}]' \
  --resolution 1080p \
  --prompt "EXACTLY 1 SUBJECT, NO DUPLICATES. <<<ELEMENT_ID>>> keeps exact facial features, hair, clothing, and background from the subject image while following the exact motion and gesture timing of the reference video. Direct camera eye contact, stable torso, five natural fingers on both hands. No subtitles." \
  --poll 300
```

### 5. Consulta de tarefa e download seguro

Se o envio rodar sem `--poll` ou atingir timeout (o timeout do `--poll` não cancela a tarefa no servidor), consulte o resultado pelo `generationId`:

```zsh
kling query_tasks <generationId>
```

Extraia a URL final em `works[].url` (ou `urlWithoutWatermark` quando presente) e salve o arquivo localmente fora do repositório (`2027/<Nome_do_Projeto>/`), pois os links da Kling expiram em 30 dias.

---

## Regras, Diagnóstico de Artefatos e Cuidados

| Artefato observado | Causa mais comum | Ajuste recomendado antes de reenviar |
| :--- | :--- | :--- |
| Salto de enquadramento, câmera congelada, roupa sem física da mão puxando ou perda de lip-sync em corte seco | Uso de `kling motion_control` em vez de edição direta V2V sobre o vídeo bruto | Trocar para **`kling omni_ref_video`** (`kling-video-v4_0` ou `kling-video-v3_0_omni`) com `--video` (mantendo o áudio original), `--image`, `--aspect_ratio auto --enable_audio false --keepOriginalSound true` e prompt iniciando com `Edit 视频1.` preservando câmera handheld, posição do rosto, lip-sync e interação mão-tecido. |
| Olhar desviando ou piscando estranho | Prompt vago sobre direção do olhar ou desalinhamento entre foto e vídeo | Reforçar a trava de olhar (`direct eye contact with camera lens`) e usar foto inicial com rosto em ângulo próximo ao início do vídeo de referência. |
| Mãos fundindo / dedos extras | Movimento muito rápido passando na frente do rosto ou prompt com excesso de adjetivos conflitando | Simplificar o prompt, manter o bloco de estabilidade de mãos e preferir vídeo de referência com mãos bem iluminadas e sem motion blur extremo. |
| Roupa ou fundo "vazando" do vídeo de referência | Falta de separação explícita entre o que copiar e o que ignorar | Declarar explicitamente: `Reference only the motion from the video; do not carry over the person, clothing, or environment from the motion video.` |
| Erro de duração no `motion_control` | Uso de `--motionDirection image_direction` com vídeo > 10s | Trocar para `--motionDirection motion_direction` (aceita até 30s) ou cortar o vídeo de referência para 3–10s. |
| Erro de `dynamicRange` ou resolução | Vídeo gravado em iPhone HDR (Dolby Vision/HLG) ou abaixo de 340px | Converter para SDR H.264 8-bit (`ffmpeg -i in.mov -vf "zscale=t=linear:npl=100,format=gbrpf32le,tonemap=hable,zscale=p=bt709:t=bt709:m=bt709,format=yuv420p" -c:v libx264 -crf 18 out_sdr.mp4`). |

### Disciplina de Créditos e Execução
- Nunca altere prompt, modelo ou parâmetros e reenvie automaticamente em caso de erro ou resultado ruim: explique a falha ao usuário e peça autorização antes de gerar novamente.
- Nunca salve vídeos `.mp4` ou mídias pesadas dentro de `IA_automa-o/`; salve em `2027/<Nome_do_Projeto>/`.
- Coloque `--poll` sempre após os demais argumentos (ou use `--poll=300`) para não consumir o prompt posicional.
- Sempre confira `kling who_am_i` ao iniciar uma sessão nova para garantir que nomes de modelos e parâmetros refletem o servidor atual.
