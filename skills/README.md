# Skills

Esta pasta é o catálogo central de **skills** reutilizáveis do repositório. Cada skill encapsula um procedimento, runbook ou fluxo especializado que pode ser descoberto e carregado sob demanda por agentes de IA.

## Padrão de Estrutura

Toda nova skill deve ser criada em sua própria pasta dentro de `skills/` seguindo o formato abaixo:

```text
skills/
├── README.md
└── <nome-da-skill>/
    ├── SKILL.md           # Obrigatório: metadados YAML + instruções principais
    ├── scripts/           # Opcional: scripts auxiliares executáveis (Python, Bash, etc.)
    └── references/        # Opcional: documentação de apoio, templates, schemas ou exemplos
```

### Convenções de Nomenclatura

- Use **`kebab-case`** para o nome da pasta (ex.: `deploy-gate-server`, `voice-monkey-trigger`).
- O campo `name` no frontmatter YAML do `SKILL.md` deve corresponder ao nome da pasta.
- Mantenha cada skill focada em **um único domínio ou tarefa clara**, evitando misturar responsabilidades distintas.

## Modelo de `SKILL.md`

Todo arquivo `SKILL.md` deve começar com um bloco de frontmatter YAML contendo `name` e `description`, seguido de instruções claras e acionáveis:

```markdown
---
name: nome-da-skill
description: >-
  Descrição curta e objetiva do que a skill faz e em quais situações deve ser acionada.
  Inclua palavras-chave relevantes para facilitar a descoberta automática pelo agente.
---

# Nome da Skill

Resumo breve do propósito da skill.

## Quando Usar

- Descreva os gatilhos ou cenários em que esta skill se aplica.
- Informe também quando **não** usar, se houver risco de confusão com outra skill.

## Pré-requisitos

- Ferramentas, acessos, variáveis de ambiente ou caminhos necessários.

## Passo a Passo

1. **Etapa 1**: Ação objetiva e verificável.
2. **Etapa 2**: Comandos ou referências aos scripts em `./scripts/`.
3. **Validação**: Como confirmar que o resultado está correto.

## Regras e Cuidados

- Restrições importantes, limites de segurança e pontos de atenção.
- Nunca inclua senhas, chaves de API ou tokens diretamente na skill.

## Referências

- [Documento auxiliar](./references/exemplo.md)
- [Script auxiliar](./scripts/exemplo.py)
```

## Pastas Opcionais

- **`scripts/`**: scripts determinísticos para tarefas repetitivas (validação, geração de arquivos, chamadas de API, checagem de saúde). Sempre documente no `SKILL.md` como executá-los e quais parâmetros esperam.
- **`references/`**: guias detalhados, payloads de exemplo, diagramas, schemas ou documentação de APIs que complementam o `SKILL.md` sem inflar o arquivo principal.

## Boas Práticas

1. **Escreva uma `description` precisa**: agentes usam esse campo para decidir se carregam ou não a skill.
2. **Prefira instruções imperativas e verificáveis**: evite textos vagos; especifique entradas, saídas e critérios de validação.
3. **Sem segredos no repositório**: referencie apenas nomes de variáveis de ambiente (ex.: `VOICE_MONKEY_TOKEN`), nunca os valores reais.
4. **Atualize o catálogo abaixo** sempre que adicionar ou remover uma skill.

## Catálogo de Skills

Consulte o índice compacto de carregamento sob demanda em [`skills/INDEX.md`](./INDEX.md). Sempre atualize `skills/INDEX.md` ao adicionar ou remover uma skill.
