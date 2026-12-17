# Guia de Instalacao Automatica (Claude Code no macOS)

Voce e o assistente responsavel por instalar e configurar o **Obsidian Aula Auto** neste MacBook do zero, de forma guiada e segura.

> **Regra de ouro sobre consumo de tokens:**
> O Claude Code e usado **apenas agora na instalacao**. Depois que os 7 passos terminarem, instrua o usuario a fechar o Claude Code e rodar os comandos (`aula-auto`, `play`, `pausar`, `encerrar`, `aula-log`, `aula-check`) diretamente no **Terminal normal do macOS**. No dia a dia o sistema funciona 100% fora do Claude, gastando **zero tokens**.

---

## Antes de comecar

Confirme que esta executando dentro da pasta definitiva do projeto (por exemplo `~/Ferramentas/obsidian-aula-auto`). Se o usuario ainda estiver dentro de `~/Downloads`, avise antes de continuar e sugira mover a pasta para um local fixo para que os atalhos do `~/.zshrc` nao quebrem depois.

Execute os 7 passos abaixo em ordem, confirmando cada etapa com o usuario quando precisar de senha (`sudo`) ou escolha pessoal.

---

## Passo 1: Inspecionar o Mac e recomendar o melhor LLM gratuito

1. Rode no terminal:
   ```zsh
   uname -m
   sysctl -n hw.memsize
   ```
   Calcule a RAM total em GB (`hw.memsize / 1073741824`).
2. Verifique o Homebrew e o PATH conforme a arquitetura:
   - Apple Silicon (`arm64`): `/opt/homebrew/bin/brew`
   - Intel (`x86_64`): `/usr/local/bin/brew`
   - Se `brew` nao estiver instalado, oriente a instalacao oficial do Homebrew (`https://brew.sh`) e garanta que o `brew shellenv` esteja no `~/.zshrc`.
3. Verifique se `python3` (>= 3.9) e `ffmpeg` estao instalados. Se `ffmpeg` faltar, instale com `brew install ffmpeg`.
4. Recomende o melhor LLM gratuito para estruturar as notas e pergunte qual o usuario prefere:
   - **Mac com 16 GB de RAM ou mais:** `ollama` local com `qwen2.5:7b` (100% offline, privado, gratuito e sem limites).
   - **Mac com 8 GB de RAM:** `ollama` local com `qwen2.5:3b` (leve e offline) **ou** API gratuita na nuvem (`gemini` ou `groq`) para nao consumir RAM local.
   - **Alternativas gratuitas na nuvem (zero RAM local):**
     - `gemini` (`gemini-2.5-flash` via `GEMINI_API_KEY` gratuita do Google AI Studio)
     - `groq` (`llama-3.3-70b-versatile` via `GROQ_API_KEY` gratuita do Groq Console)
   - **Apenas transcricao bruta:** `none` (usa apenas Whisper local sem resumo por LLM).

---

## Passo 2: Configurar o cofre Obsidian e o template

1. Pergunte ao usuario qual e o caminho do cofre Obsidian dele (ou ofereca criar uma pasta nova, como `~/Documents/Obsidian-Aulas`).
2. Pergunte se ele quer manter o nome padrao da subpasta de cursos (`Cursos & Anotacoes`) ou usar outro nome.
3. Crie o arquivo `config.json` na raiz deste projeto a partir de `config.example.json`, preenchendo:
   - `vault_path` (caminho absoluto do cofre)
   - `courses_dir` (nome da subpasta de cursos dentro do cofre)
   - `llm_provider` e `llm_model` escolhidos no Passo 1
   - `audio_device`: `"BlackHole"`
   - `primary_output`: `""` (detecta automaticamente o fone ou alto-falante padrao do Mac)
   - `silence_end_seconds`: `45`
4. Crie a pasta `<vault_path>/<courses_dir>` se ainda nao existir e copie `templates/Template - Aula.md` para dentro dela.
5. Configure `<vault_path>/.obsidian/templates.json` apontando `"folder"` para o valor de `courses_dir` (se o arquivo ja existir, leia e atualize apenas a chave `"folder"` preservando as demais configuracoes do usuario):
   ```json
   {
     "folder": "Cursos & Anotacoes",
     "dateFormat": "YYYY-MM-DD",
     "timeFormat": "HH:mm"
   }
   ```

---

## Passo 3: Criar o ambiente Python (`.venv`) e instalar dependencias

1. Na raiz do projeto, execute:
   ```zsh
   python3 -m venv .venv
   .venv/bin/pip install --upgrade pip
   .venv/bin/pip install -r requirements.txt
   ```
2. Confirme que `ffmpeg` esta acessivel (`which ffmpeg`). Se nao estiver, instale com `brew install ffmpeg`.

---

## Passo 4: Instalar BlackHole 2ch e configurar a Saida Multipla

O BlackHole 2ch permite capturar o audio interno das aulas no macOS sem captar ruido de microfone, enquanto o usuario continua ouvindo normalmente no fone ou alto-falante.

1. Instale o driver:
   ```zsh
   brew install blackhole-2ch
   ```
2. Reinicie apenas o servico de audio do macOS (nao precisa reiniciar o Mac):
   ```zsh
   sudo killall coreaudiod
   ```
   (Avise o usuario que o comando vai pedir a senha do Mac.)
3. Crie e ative a Saida Multipla automaticamente:
   ```zsh
   .venv/bin/python scripts/anotar_aula.py --setup-multi-output
   ```
4. Peca ao usuario para confirmar dois ajustes rapidos no macOS:
   - No menu de som do macOS (ou **Ajustes do Sistema > Som > Saida**), confirmar que **`Aula Multi-Output (BlackHole)`** esta selecionada quando for assistir aulas.
   - Se o macOS exibir pedido de permissao para captura de audio, liberar o **Terminal** (ou iTerm/Warp) em **Ajustes do Sistema > Privacidade e Seguranca > Microfone**.

---

## Passo 5: Configurar o LLM gratuito escolhido

Execute apenas o bloco correspondente a escolha feita no Passo 1:

- **Se escolheu `ollama` (local e gratuito):**
  ```zsh
  brew install ollama
  brew services start ollama
  ```
  Aguarde 3 segundos e baixe o modelo adequado a RAM do Mac:
  - >= 16 GB RAM: `ollama pull qwen2.5:7b`
  - 8 GB RAM: `ollama pull qwen2.5:3b`
  Confirme que `config.json` tem `"llm_provider": "ollama"` e `"llm_model"` correspondente.

- **Se escolheu `gemini` (Free Tier):**
  1. Copie `.env.example` para `.env`.
  2. Oriente o usuario a gerar uma chave gratuita em `https://aistudio.google.com/apikey` e salvar em `GEMINI_API_KEY=...` no `.env`.
  3. Ajuste `config.json` para `"llm_provider": "gemini"` e `"llm_model": "gemini-2.5-flash"`.

- **Se escolheu `groq` (Free Tier):**
  1. Copie `.env.example` para `.env`.
  2. Oriente o usuario a gerar uma chave gratuita em `https://console.groq.com/keys` e salvar em `GROQ_API_KEY=...` no `.env`.
  3. Ajuste `config.json` para `"llm_provider": "groq"` e `"llm_model": "llama-3.3-70b-versatile"`.

- **Se escolheu `none` (apenas transcricao bruta):**
  Ajuste `config.json` para `"llm_provider": "none"` e `"llm_model": ""`.

---

## Passo 6: Instalar os comandos globais no `~/.zshrc`

1. Descubra o caminho absoluto real desta pasta com `pwd`.
2. Adicione (ou atualize de forma idempotente) o bloco abaixo no `~/.zshrc`, substituindo `__PROJECT_DIR__` pelo caminho retornado por `pwd`:

```zsh
# >>> obsidian-aula-auto >>>
export OBSIDIAN_AULA_DIR="__PROJECT_DIR__"

aula-auto() {
  local log_dir="$HOME/.config/obsidian_aula_auto"
  local log_file="$log_dir/last_run.log"
  mkdir -p "$log_dir"
  : > "$log_file"
  if [[ "$1" == -* ]]; then
    nohup "$OBSIDIAN_AULA_DIR/.venv/bin/python" -u "$OBSIDIAN_AULA_DIR/scripts/anotar_aula.py" --auto "" "$@" >"$log_file" 2>&1 </dev/null &!
  else
    local spec="$*"
    nohup "$OBSIDIAN_AULA_DIR/.venv/bin/python" -u "$OBSIDIAN_AULA_DIR/scripts/anotar_aula.py" --auto "$spec" >"$log_file" 2>&1 </dev/null &!
  fi
  local pid=$!
  echo "[aula-auto] Iniciando modo automatico em segundo plano (PID $pid)..."
  for _ in {1..40}; do
    if grep -q "Standby ativo:" "$log_file" 2>/dev/null; then
      grep -E "^(Curso atual:|Modulo atual:|Cofre Obsidian:|Dispositivo:|LLM:|Deteccao:|Standby ativo:)" "$log_file"
      return 0
    fi
    if ! kill -0 "$pid" 2>/dev/null; then
      echo "[aula-auto] Erro ao iniciar modo automatico. Ultimas linhas do log:"
      tail -n 20 "$log_file"
      return 1
    fi
    sleep 0.5
  done
  echo "[aula-auto] Ainda inicializando em segundo plano. Acompanhe com: aula-log"
}

play() {
  local spec="$*"
  local log_dir="$HOME/.config/obsidian_aula_auto"
  local log_file="$log_dir/last_run.log"
  mkdir -p "$log_dir"
  : > "$log_file"
  nohup "$OBSIDIAN_AULA_DIR/.venv/bin/python" -u "$OBSIDIAN_AULA_DIR/scripts/anotar_aula.py" --play "$spec" >"$log_file" 2>&1 </dev/null &!
  local pid=$!
  echo "[play] Gravacao iniciada em segundo plano (PID $pid). Aguardando inicializar..."
  for _ in {1..90}; do
    if grep -q "Gravando continuamente" "$log_file" 2>/dev/null; then
      grep -E "^(Curso:|Aula:|Nota Obsidian:|Dispositivo:|Gravando)" "$log_file"
      return 0
    fi
    if ! kill -0 "$pid" 2>/dev/null; then
      echo "[play] Erro ao iniciar gravacao. Ultimas linhas do log:"
      tail -n 20 "$log_file"
      return 1
    fi
    sleep 0.5
  done
  echo "[play] Ainda carregando em segundo plano. Acompanhe com: aula-log"
}

pausar() {
  "$OBSIDIAN_AULA_DIR/.venv/bin/python" "$OBSIDIAN_AULA_DIR/scripts/anotar_aula.py" --pause
}

encerrar() {
  "$OBSIDIAN_AULA_DIR/.venv/bin/python" "$OBSIDIAN_AULA_DIR/scripts/anotar_aula.py" --stop
}

alias aula-log="tail -f $HOME/.config/obsidian_aula_auto/last_run.log"
alias aula-check="$OBSIDIAN_AULA_DIR/.venv/bin/python $OBSIDIAN_AULA_DIR/scripts/anotar_aula.py --check"
# <<< obsidian-aula-auto <<<
```

3. Valide a sintaxe (`zsh -n ~/.zshrc`) e recarregue o shell (`source ~/.zshrc`).

---

## Passo 7: Validacao final obrigatoria

1. Execute o diagnostico completo:
   ```zsh
   .venv/bin/python scripts/anotar_aula.py --check
   ```
   Verifique se Python, `ffmpeg`, `faster-whisper`, cofre Obsidian, `Template - Aula.md`, LLM escolhido e dispositivo `BlackHole 2ch` estao todos OK.
2. Execute o teste rapido de captura de audio interno no BlackHole:
   ```zsh
   .venv/bin/python scripts/anotar_aula.py --test-audio --device "BlackHole"
   ```
   Confirme que o teste exibe `OK: sinal de audio detectado`. Se ficar silencioso, verifique se a saida de som do macOS esta em `Aula Multi-Output (BlackHole)` e se o Terminal tem permissao em **Ajustes do Sistema > Privacidade e Seguranca > Microfone**.
3. Encerre a instalacao entregando ao usuario um resumo curto com os comandos do dia a dia e **reforcando claramente**:
   - A partir de agora, **nao precisa abrir o Claude Code para assistir aulas**.
   - Basta abrir o **Terminal normal do macOS** e rodar `aula-auto` (ou `play`) gastando **zero tokens do Claude**.
