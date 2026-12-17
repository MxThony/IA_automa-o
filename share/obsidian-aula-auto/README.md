# Obsidian Aula Auto (macOS)

Captura o audio interno das suas aulas no Mac (sem pegar ruido de microfone), transcreve localmente com Whisper e salva anotacoes estruturadas automaticamente no seu cofre Obsidian.

No modo automatico (`aula-auto`), o sistema fica em standby com consumo minimo de CPU: assim que voce da play em uma aula, ele cria e numera a nota sozinho (`01 - Aula 01`, `02 - Aula 02`...); em pausas curtas, mantem a mesma aula aberta; quando o video termina (45s de silencio), fecha a nota como `concluida` e volta para standby aguardando a proxima aula.

> **Custo no dia a dia:** zero tokens do Claude. Voce usa o Claude Code apenas uma vez para instalar tudo automaticamente; depois roda direto no Terminal normal do macOS com Ollama local (ou Gemini/Groq gratuitos).

---

## Instalacao em 3 passos

1. **Mova a pasta para um local fixo** no seu Mac (nao deixe em `Downloads`), por exemplo:
   ```zsh
   mkdir -p ~/Ferramentas
   mv ~/Downloads/obsidian-aula-auto ~/Ferramentas/obsidian-aula-auto
   ```
2. **Abra o Claude Code dentro dessa pasta:**
   ```zsh
   cd ~/Ferramentas/obsidian-aula-auto
   claude
   ```
3. **Cole este prompt no Claude Code:**
   ```text
   Leia o arquivo CLAUDE.md e execute o passo a passo completo de instalacao e validacao neste MacBook.
   ```

Quando o Claude Code confirmar que o `--check` e o teste de audio passaram, pode fechar o Claude e usar apenas o Terminal normal.

---

## Comandos do dia a dia (Terminal normal)

| Comando | O que faz |
| :--- | :--- |
| `aula-auto` | Ativa o modo automatico em standby no curso atual (cria e encerra aulas sozinho ao detectar fala/silencio) |
| `aula-auto "Nome do Curso \| Modulo 1"` | Ativa o modo automatico definindo o curso e o modulo |
| `play` | Inicia a proxima aula manualmente (ou retoma uma aula pausada) |
| `play "Titulo da Aula"` | Inicia gravacao manual no curso atual com titulo personalizado |
| `play "Curso \| Modulo \| Titulo"` | Inicia gravacao manual definindo curso, modulo e titulo |
| `pausar` | Pausa a gravacao salvando o trecho parcial sem fechar a nota (`em-andamento`) |
| `encerrar` | Encerra a gravacao atual ou o standby, processa o ultimo bloco e marca `status: concluida` |
| `aula-log` | Acompanha o progresso da transcricao e atualizacao das notas em tempo real (`Ctrl+C` sai do log sem parar a gravacao) |
| `aula-check` | Diagnostica o ambiente (Obsidian, Whisper, LLM e dispositivos de audio) |
