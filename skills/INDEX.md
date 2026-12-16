# Índice de Skills (Carregamento Sob Demanda)

> **Regra obrigatória:** leia apenas este índice no início da tarefa. Carregue o `SKILL.md` completo **somente** quando o pedido do usuário tiver relação direta com o gatilho da skill.
>
> **Regra fixa de Projetos & Sites:** antes de iniciar qualquer projeto, inspecione primeiro `2027/<Nome_do_Projeto>/Assets/` (incluindo `links.txt`) e salve todos os entregáveis em `2027/<Nome_do_Projeto>/` (nunca em `IA_automa-o/`). Na criação/estruturação de sites, entregue sempre um **HTML inspetor de responsividade multitelas** (mobile/tablet/desktop, padrão N8.LOOMS) com caixinha de URL livre para site no ar ou `localhost`.
>
> **Atalhos fixos de Aulas no Obsidian (`GEMINI.md` / `AGENTS.md`):** se o usuário digitar apenas **`play`** (ou `play <titulo>` / `play <curso> | <modulo> | <titulo>`), encerre qualquer gravação anterior e inicie em segundo plano `.venv/bin/python -u scripts/anotar_aula.py --play "<args>"` (`BlackHole`, `90s`, `Ollama qwen2.5:7b`, `concluida`). Se digitar apenas **`encerrar`**, rode `.venv/bin/python scripts/anotar_aula.py --stop` (`SIGINT` limpo) e confirme o salvamento no Obsidian.

| Nome | Gatilho (quando ativar) | Caminho |
| :--- | :--- | :--- |
| `brainstorming` | Antes de qualquer trabalho criativo ou feature nova para refinar requisitos e design | [skills/brainstorming/SKILL.md](./brainstorming/SKILL.md) |
| `writing-plans` | Quando houver especificação/requisitos prontos e for preciso criar plano em etapas | [skills/writing-plans/SKILL.md](./writing-plans/SKILL.md) |
| `subagent-driven-development` | Ao executar planos com tarefas independentes delegando para subagentes | [skills/subagent-driven-development/SKILL.md](./subagent-driven-development/SKILL.md) |
| `systematic-debugging` | Ao investigar bugs, falhas de teste ou comportamento inesperado antes de propor fix | [skills/systematic-debugging/SKILL.md](./systematic-debugging/SKILL.md) |
| `requesting-code-review` | Ao concluir tarefas ou features importantes antes de merge/commit | [skills/requesting-code-review/SKILL.md](./requesting-code-review/SKILL.md) |
| `anti-ai-design` | Ao criar, criticar, auditar ou polir sites/interfaces UI anti-slop (inclui inspetor HTML multitelas com campo de URL) | [skills/anti-ai-design/SKILL.md](./anti-ai-design/SKILL.md) |
| `apresentacao-marca-html` | Ao criar apresentação de marca em HTML 16:9 (sem botões de download; links só de fontes no slide final) | [skills/apresentacao-marca-html/SKILL.md](./apresentacao-marca-html/SKILL.md) |
| `apresentacao-para-brandbook` | Ao ler apresentação existente (PDF/PPTX/HTML/slides) para gerar `brand.json` fiel -> Brandbook ou Guide Visual | [skills/apresentacao-para-brandbook/SKILL.md](./apresentacao-para-brandbook/SKILL.md) |
| `brandbook-profissional` | Ao construir Brandbook editorial completo em HTML/PDF a partir de `brand.json` com botões clicáveis | [skills/brandbook-profissional/SKILL.md](./brandbook-profissional/SKILL.md) |
| `guide-visual-profissional` | Ao criar Guide Visual técnico rápido (logo, grade, respiro, redução mínima, usos incorretos, HEX/RGB/CMYK, tipografia) | [skills/guide-visual-profissional/SKILL.md](./guide-visual-profissional/SKILL.md) |
| `html-standalone` | Ao empacotar HTML 100% offline (CSS/JS/SVG/fontes/imagens base64, `exportar_branding.py`, `monolith`, Vite singlefile) | [skills/html-standalone/SKILL.md](./html-standalone/SKILL.md) |
| `motion-design-profissional` | Ao definir timing, easing, coreografia, micro-interações ou brand motion identity | [skills/motion-design-profissional/SKILL.md](./motion-design-profissional/SKILL.md) |
| `motion-remotion-video` | Ao dirigir e programar vídeos/motion graphics em React com Remotion (boas práticas + direção) | [skills/motion-remotion-video/SKILL.md](./motion-remotion-video/SKILL.md) |
| `texto-humano` | Ao escrever ou revisar textos, copy, e-mails ou roteiros (PT-BR/EN) sem slop de IA | [skills/texto-humano/SKILL.md](./texto-humano/SKILL.md) |
| `python-patterns` | Ao projetar código Python, escolher padrões async, tipagem ou estrutura de módulo | [skills/python-patterns/SKILL.md](./python-patterns/SKILL.md) |
| `bash-defensive-patterns` | Ao criar scripts Shell/Bash seguros e automações defensivas no terminal | [skills/bash-defensive-patterns/SKILL.md](./bash-defensive-patterns/SKILL.md) |
| `code-review-excellence` | Ao revisar diffs/PRs focando em bugs reais, segurança, performance e manutenibilidade | [skills/code-review-excellence/SKILL.md](./code-review-excellence/SKILL.md) |
| `architecture` | Ao tomar decisões arquiteturais, avaliar trade-offs ou documentar ADRs | [skills/architecture/SKILL.md](./architecture/SKILL.md) |
| `context-optimization` | Quando a janela de contexto estiver cheia ou for preciso compactar/otimizar prompts | [skills/context-optimization/SKILL.md](./context-optimization/SKILL.md) |
| `adobe-premiere-mcp` | Ao configurar o bridge CEP ou operar timelines/efeitos no Adobe Premiere Pro via MCP | [skills/adobe-premiere-mcp/SKILL.md](./adobe-premiere-mcp/SKILL.md) |
| `after-effects-mcp` | Ao configurar o bridge `.jsx` ou automatizar composições/camadas no After Effects via MCP | [skills/after-effects-mcp/SKILL.md](./after-effects-mcp/SKILL.md) |
| `blender-mcp` | Ao instalar `uvx mcp-for-blender` ou criar/inspecionar cenas 3D no Blender via MCP | [skills/blender-mcp/SKILL.md](./blender-mcp/SKILL.md) |
| `repertorio-multimodal` | Ao analisar vídeos em `repertorio/videos/` (Gemini + PySceneDetect) e salvar em `repertorio/analises/` | [skills/repertorio-multimodal/SKILL.md](./repertorio-multimodal/SKILL.md) |
| `edicao-video-terminal` | Ao cortar silêncios/cenas via CLI (`auto-editor --export premiere` + FFmpeg) | [skills/edicao-video-terminal/SKILL.md](./edicao-video-terminal/SKILL.md) |
| `narracao-elevenlabs` | Ao roteirizar e gerar locuções `.mp3` na ElevenLabs (API REST free tier ou MCP hospedado) | [skills/narracao-elevenlabs/SKILL.md](./narracao-elevenlabs/SKILL.md) |
| `otimizacao-midia-e-tokens` | Ao comprimir imagens/vídeos pesados (`otimizar_midia.py`) ou reduzir logs com `rtk` | [skills/otimizacao-midia-e-tokens/SKILL.md](./otimizacao-midia-e-tokens/SKILL.md) |
