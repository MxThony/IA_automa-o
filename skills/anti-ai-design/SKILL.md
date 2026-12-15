---
name: anti-ai-design
description: >-
  Design, crítica, auditoria e polimento anti-slop para interfaces frontend, landing pages,
  dashboards, componentes e direção de arte visual. Baseado em pbakaus/impeccable: elimina
  estética genérica de IA (cards repetitivos, gradientes gratuitos, glassmorphism decorativo,
  emojis como ícones) e aplica craft real via critique, polish, audit e craft-floor.
source: https://github.com/pbakaus/impeccable
author: pbakaus
---

# Anti-AI Design (`pbakaus/impeccable`)

Skill adaptada diretamente de `pbakaus/impeccable` para produzir interfaces e direção visual com craft real, eliminando padrões genéricos de IA ("AI slop").

## Princípios Centrais

- **Finish the job**: sem atalhos ou entregas pela metade; tudo deve ser funcional e completo, exceto assets que o usuário precisa fornecer.
- **Scale ambition to the surface's mode**:
  - **Persuade** (landing pages, marketing, pricing): compromisso máximo, ponto de vista claro e imagens reais quando o brief pedir.
  - **Operate** (apps, dashboards, ferramentas): precisão, contenção, escaneabilidade e padrões previsíveis para execução rápida.
  - **Read** (docs, artigos): hierarquia e legibilidade em primeiro lugar.
  - **Experience** (portfólios, galerias, showcases): o trabalho/artefato lidera e a interface recua.
- **The brief wins**: respeite a estética, paleta, tipografia e restrições definidas no brief mesmo quando divergirem de preferências genéricas.
- **Refinement preserves; redesign replaces**: refinamentos preservam identidade, copy factual e comportamento fora de escopo; redesigns substituem o visual antigo sem ficar no meio-termo.
- **Verifique o resultado renderizado**: nunca confie apenas no código; valide contraste, alinhamento, overflow, estados e responsividade no navegador ou via screenshots reais.

## Regras Obrigatórias Antes de Editar UI

1. Leia sempre [references/craft-floor.md](./references/craft-floor.md) imediatamente antes de qualquer edição de interface (contraste >= 4.5:1, tipografia 65-75ch, espaçamento, estados completos, recusa a padrões AI slop como grids repetitivos de cards, kickers/eyebrows artificiais, gradient text, borda colorida unilateral em cards, emojis como ícones e glassmorphism gratuito).
2. Carregue o playbook correspondente ao tipo de tarefa:

| Fluxo | Quando usar | Referência local |
| :--- | :--- | :--- |
| **New Work** | Criar nova interface, página ou redesign completo | [references/new-work.md](./references/new-work.md) |
| **Critique** | Revisão crítica de UX/design com pontuação heurística | [references/critique.md](./references/critique.md) + [references/critique-rubric.md](./references/critique-rubric.md) |
| **Audit** | Auditoria de acessibilidade, performance e responsividade | [references/audit.md](./references/audit.md) |
| **Polish** | Passe final de acabamento antes da entrega | [references/polish.md](./references/polish.md) |
| **Craft Floor** | Piso mínimo mecânico e lista de padrões recusados (AI slop) | [references/craft-floor.md](./references/craft-floor.md) |

## Regras Obrigatórias do Estúdio para Criação de Sites

Sempre que criar ou estruturar um site/landing page/web app:

1. **Inspeção prévia de `Assets/` e destino correto:** antes de iniciar, confira `2027/<Nome_do_Projeto>/Assets/` (logos, referências, imagens, `links.txt`) e salve todos os entregáveis dentro de `2027/<Nome_do_Projeto>/` (nunca dentro de `IA_automa-o/`).
2. **Inspetor de Responsividade em HTML obrigatório:** entregue junto com o site um arquivo HTML de visualização multitelas (padrão **N8.LOOMS**, permitindo alternar entre viewports **mobile**, **tablet** e **desktop**) para validar o layout em várias telas.
3. **Caixinha de URL livre (site no ar ou `localhost`):** o inspetor HTML deve conter uma caixinha de URL simples e direta para o usuário informar qualquer endereço (site publicado ou `localhost:porta`), sem forçar URL fixa quando não houver uma definida.

## Checklist Rápido Anti-Slop

- [ ] Sem grids genéricos de 3 cards idênticos (`ícone + título + texto`) usados como muleta de layout.
- [ ] Sem cards aninhados ou barras coloridas em um único lado do card.
- [ ] Sem gradient text, glassmorphism puramente decorativo ou sombras neon difusas sem propósito.
- [ ] Sem emojis ou glifos Unicode substituindo ícones (use biblioteca de ícones real ou SVG consistente).
- [ ] Sem eyebrow/kicker genérico acima de títulos ou numeração decorativa `01 / 02 / 03`.
- [ ] Contraste verificado (>= 4.5:1 texto normal, >= 3:1 texto grande) e todos os estados cobertos (`hover`, `focus`, `disabled`, `loading`, `error`, `empty`).
- [ ] Em criação de sites: inspetor HTML multitelas (mobile/tablet/desktop) com campo de URL livre salvo em `2027/<Nome_do_Projeto>/`.
