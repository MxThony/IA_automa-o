# Agents

Esta pasta centraliza **prompts, configurações e fluxos reutilizáveis de agentes e subagentes** do repositório. O objetivo é padronizar papéis especializados para delegação, automação e orquestração multiagente.

## Padrão de Estrutura

Cada agente ou subagente deve residir em uma pasta própria dentro de `agents/` usando `kebab-case`:

```text
agents/
├── README.md
└── <nome-do-agente>/
    ├── AGENT.md           # Obrigatório: papel, system prompt, escopo e contrato de entrada/saída
    ├── config.yaml        # Opcional: modelo recomendado, ferramentas, permissões e limites
    ├── workflows/         # Opcional: fluxos multi-etapas ou roteiros de orquestração
    └── examples/          # Opcional: exemplos reais de prompts de entrada e respostas esperadas
```

## Como Estruturar um Agente (`AGENT.md`)

Um bom arquivo `AGENT.md` define claramente o contrato do agente para que ele possa ser reutilizado de forma independente ou invocado como subagente:

```markdown
---
name: nome-do-agente
role: Papel curto (ex.: Revisor de Código, Especialista em Automação)
type: agent | subagent
skills:
  - nome-da-skill-relacionada
---

# Nome do Agente

## Missão e Escopo

Descreva exatamente o que este agente resolve e o que está **fora do escopo** dele.

## System Prompt

> Você é um agente especializado em ...
> Suas responsabilidades incluem ...
> Sempre siga as regras abaixo:
> 1. ...
> 2. ...

## Entradas Esperadas

- Contexto mínimo necessário para executar a tarefa.
- Caminhos, URLs, parâmetros ou artefatos que quem delega deve fornecer.

## Formato de Saída

- Defina a estrutura esperada da resposta (ex.: resumo executivo, lista de arquivos alterados, JSON estruturado ou checklist de validação).

## Ferramentas e Permissões

- **Leitura**: leitura de arquivos, busca no repositório, consultas de status.
- **Escrita / Execução**: edição de arquivos, comandos de terminal (especifique se o agente deve ser apenas leitura ou pode modificar arquivos).

## Critérios de Pronto e Escalonamento

- Condições objetivas para considerar a tarefa concluída.
- Quando parar e reportar bloqueio ao agente coordenador ou ao usuário (ex.: falta de credenciais, risco destrutivo, ambiguidade de requisitos).
```

## Configuração Opcional (`config.yaml`)

Quando um agente exigir parâmetros específicos de execução, documente-os em `config.yaml`:

```yaml
name: nome-do-agente
role: Especialista em Monitoramento
model: inherit           # inherit | flash | pro (ou modelo específico)
workspace: inherit       # inherit | branch | share
tools:
  read: true
  write: false
  commands: false
  mcp: false
skills:
  - exemplo-skill
```

## Padrões de Fluxos e Orquestração (`workflows/`)

Para tarefas compostas por múltiplos agentes/subagentes, documente o fluxo em `workflows/<nome-do-fluxo>.md` (ou script de orquestração) deixando explícitos:

1. **Topologia do fluxo**:
   - **Coordenador → Subagente único**: delegação pontual de uma pesquisa, revisão ou implementação isolada.
   - **Fan-out / Paralelo**: vários subagentes independentes atuando em módulos ou frentes diferentes, seguidos de consolidação.
   - **Pipeline em etapas**: saída validada de um agente alimenta o próximo (ex.: *Pesquisador → Implementador → Verificador*).
2. **Contrato de handoff**: quais dados/arquivos um agente entrega ao próximo.
3. **Reaproveitamento de skills**: prefira referenciar skills de `../skills/<nome-da-skill>/SKILL.md` em vez de duplicar procedimentos longos dentro do prompt do agente.
4. **Isolamento e segurança**:
   - Subagentes de pesquisa/auditoria devem operar em modo **somente leitura** sempre que possível.
   - Subagentes que editam código em paralelo devem ter escopos de arquivos bem separados ou workspaces isolados.

## Boas Práticas

- **Responsabilidade única**: crie agentes enxutos com papéis bem definidos em vez de um "agente faz-tudo".
- **Separe instrução estável de contexto volátil**: regras fixas ficam no `AGENT.md`; detalhes da tarefa entram no prompt de invocação.
- **Zero segredos versionados**: nunca salve tokens, senhas ou chaves em `AGENT.md` ou `config.yaml`.
- **Atualize o catálogo abaixo** ao adicionar ou aposentar agentes.

## Catálogo de Agentes

| Agente | Tipo | Papel | Caminho |
| :--- | :--- | :--- | :--- |
| `arquiteto` | `agent` | Define arquitetura, seleciona skills no `INDEX.md` e quebra em subtarefas | [agents/arquiteto.md](./arquiteto.md) |
| `arquiteto-prompts` | `agent` | Transforma pedidos do estúdio em prompts prontos para `agy`, Claude Code e Codex CLI | [agents/arquiteto-prompts.md](./arquiteto-prompts.md) |
| `executor-dev` | `subagent` | Implementa código seguindo `superpowers`, valida e testa | [agents/executor-dev.md](./executor-dev.md) |
| `diretor-arte-video` | `subagent` | Atua com `anti-ai-design`, Motion Design/Remotion, `repertorio-multimodal`, Blender e ponte Adobe | [agents/diretor-arte-video.md](./diretor-arte-video.md) |
| `brand-designer` | `subagent` | Audita apresentações -> `brand.json`, gera Brandbook/Guide Visual/Apresentação HTML, Motion e exporta Standalone + PDFs Alta/Low | [agents/brand-designer.md](./brand-designer.md) |
| `agente-naming` | `agent` | Agente Sênior de Naming (Curvo Branding): briefing -> DNA verbal -> pesquisa competitiva -> territórios -> 300/30 candidatos -> stress test, CNI e Top 3 | [agents/agente-naming.md](./agente-naming.md) |
| `estrategista-branding` | `agent` | Prompt-Mestre de Estudo Estratégico de Branding a partir de briefing: 6 entregas encadeadas (Overview, Futuros, Posicionamento, Empatia, Pilares e Universo Verbal) com sínteses "Para o slide" | [agents/estrategista-branding.md](./estrategista-branding.md) |
| `estrategia-apresentacao` | `agent` | Estrategista de Branding, Negócios e Futuros: protocolo aprofundado com pesquisa externa e fontes para construir estudo estratégico completo de apresentação e Tese Central da Marca | [agents/estrategia-apresentacao.md](./estrategia-apresentacao.md) |
| `revisor-qualidade` | `subagent` | Revisa texto com `texto-humano`, código e detecta estética/texto com "cara de IA" | [agents/revisor-qualidade.md](./revisor-qualidade.md) |
