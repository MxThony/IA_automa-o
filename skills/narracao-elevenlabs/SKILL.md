---
name: narracao-elevenlabs
description: >-
  Fluxo completo de roteirização otimizada para fala e geração de narração em áudio (.mp3)
  usando ElevenLabs via API REST (free tier 10.000 créditos/mês com scripts/narrar_elevenlabs.py)
  ou servidor MCP hospedado (https://api.elevenlabs.io/v1/mcp). Ative ao criar locuções,
  voiceovers ou dublagens para vídeos.
source: local (IA_automa-o) | refs: ElevenLabs API & Hosted MCP
---

# Narração com ElevenLabs (Roteiro + API REST + MCP)

Skill para transformar roteiros em locução natural de alta qualidade economizando créditos do plano gratuito (**10.000 créditos/mês**, ~10 minutos de áudio dependendo do modelo).

## Preparação do Roteiro para Fala (Antes de Gastar Créditos)

1. Aplique a skill [`texto-humano`](../texto-humano/SKILL.md) para remover tom artificial e clichês de IA.
2. Adapte o texto especificamente para leitura em voz alta:
   - Escreva siglas e números por extenso quando houver risco de pronúncia errada (ex.: `R$ 150` -> `cento e cinquenta reais`; `API` -> `A P I` se necessário).
   - Prefira frases curtas e pontuação clara (vírgulas e pontos finais controlam a respiração melhor que reticências).
   - Quebre roteiros longos em **blocos curtos por cena** (1 a 3 frases por arquivo) para poder regenerar apenas uma frase se precisar, sem queimar créditos do roteiro inteiro.
3. Estime o custo antes de chamar a API: `1 caractere ~= 1 crédito` no `eleven_multilingual_v2` (e `~0.5 crédito/caractere` nos modelos Flash como `eleven_flash_v2_5`).

## Opção 1: API REST Local via `scripts/narrar_elevenlabs.py` (Recomendado para controle de créditos)

### Configuração

Defina no arquivo `.env` (nunca commitar `.env`):

```env
ELEVENLABS_API_KEY=sua_chave_aqui
ELEVENLABS_VOICE_ID=JBFqnCBsd6RMkjVDRZzb
ELEVENLABS_MODEL_ID=eleven_multilingual_v2
```

### Execução

```bash
# Narração a partir de texto direto
python3 scripts/narrar_elevenlabs.py \
  --text "Texto da primeira cena com ritmo natural." \
  --output saida/cena_01.mp3

# Narração a partir de arquivo .txt ou .md
python3 scripts/narrar_elevenlabs.py \
  --file roteiro_cena_01.txt \
  --output saida/cena_01.mp3 \
  --model eleven_flash_v2_5

# Checar quantos caracteres serão gastos sem consumir créditos (dry-run)
python3 scripts/narrar_elevenlabs.py --file roteiro.txt --dry-run
```

Parâmetros de voz úteis no script:
- `--stability` (padrão `0.5`): valores menores (`0.35-0.45`) deixam a voz mais expressiva; maiores (`0.65+`) deixam mais estável/jornalística.
- `--similarity` (padrão `0.75`): fidelidade ao timbre original da voz escolhida.
- `--style` (padrão `0.0`): exagero estilístico (mantenha entre `0.0` e `0.3` para evitar artefatos).

## Opção 2: MCP Hospedado da ElevenLabs

Para integração direta via cliente MCP compatível com Streamable HTTP / Remote MCP:

- **Endpoint oficial hospedado**: `https://api.elevenlabs.io/v1/mcp`
- **Autenticação**: header `xi-api-key` ou Bearer token configurado no cliente MCP (nunca hardcoded em arquivos versionados).
- Útil quando o agente precisa listar vozes da conta, consultar cota restante ou gerar áudio diretamente sem rodar script local.

## Pós-processamento de Áudio (Opcional)

Após gerar o `.mp3`, normalize o volume para vídeo (`-16 LUFS`) antes de levar para o Premiere ou FFmpeg:

```bash
ffmpeg -i saida/cena_01.mp3 -af "loudnorm=I=-16:TP=-1.5:LRA=11" -c:a libmp3lame -b:a 192k saida/cena_01_norm.mp3
```

## Regras de Economia de Cota

- Sempre rode `--dry-run` ou conte os caracteres antes de gerar arquivos longos.
- Use `eleven_flash_v2_5` para rascunhos/testes de ritmo e `eleven_multilingual_v2` apenas para a gravação final.
- Nunca regenere o roteiro inteiro quando apenas um parágrafo precisar de ajuste.
