---
name: after-effects-mcp
description: >-
  Instala, configura a ponte ExtendScript (.jsx) e opera o Adobe After Effects via MCP
  (Dakkshin/after-effects-mcp) para criar composições, camadas (texto, shape, solid, câmera,
  null), keyframes, expressões e efeitos. Ative quando precisar automatizar motion graphics
  no After Effects.
source: https://github.com/Dakkshin/after-effects-mcp
author: Dakkshin
---

# After Effects MCP (`after-effects-mcp`)

Guia operacional baseado em `Dakkshin/after-effects-mcp` (servidor MCP Node.js + ponte ExtendScript `mcp-bridge-auto.jsx`).

## Pré-requisitos

- **Adobe After Effects** 2022 ou superior
- **Node.js** v14+ e `npm` (ou `yarn`)
- Permissão no After Effects: **Settings / Preferences -> Scripting & Expressions -> Allow Scripts to Write Files and Access Network**

## Instalação Real e Bridge `.jsx`

```bash
git clone https://github.com/Dakkshin/after-effects-mcp.git
cd after-effects-mcp
npm install
npm run build
npm run install-bridge
```

O script `install-bridge.js` copia `src/scripts/mcp-bridge-auto.jsx` e os scripts auxiliares para a pasta `ScriptUI Panels` da instalação do After Effects (pode exigir privilégios de administrador).

### Configuração do Cliente MCP

Adicione ao seu arquivo de configuração MCP (ex.: `.mcp.json` / `mcp_config.json`):

```json
{
  "mcpServers": {
    "AfterEffectsMCP": {
      "command": "node",
      "args": ["/caminho/absoluto/para/after-effects-mcp/build/index.js"]
    }
  }
}
```

### Ativação do Bridge no After Effects

1. Abra o **Adobe After Effects** e abra um projeto.
2. Vá em **Window -> mcp-bridge-auto.jsx**.
3. Deixe marcada a opção **"Auto-run commands"** para o painel monitorar comandos automaticamente.
4. Diretório de troca de arquivos usado pelo servidor e pelo painel `.jsx`:
   - `~/Documents/ae-mcp-bridge/ae_command.json` (fila de comando)
   - `~/Documents/ae-mcp-bridge/ae_mcp_result.json` (resultado retornado pelo AE)

## Lista Real de MCP Tools (`src/index.ts`)

| Tool MCP | Função |
| :--- | :--- |
| `create-composition` | Cria nova composição (`name`, `width`, `height`, `pixelAspect`, `duration`, `frameRate`, `backgroundColor`) |
| `run-script` | Enfileira a execução de um dos scripts predefinidos no After Effects via bridge |
| `get-results` | Lê o retorno mais recente em `~/Documents/ae-mcp-bridge/ae_mcp_result.json` |
| `get-help` | Exibe ajuda integrada com scripts permitidos e templates de efeito |
| `apply-effect` / `mcp_aftereffects_applyEffect` | Aplica um efeito específico a uma camada |
| `apply-effect-template` / `mcp_aftereffects_applyEffectTemplate` | Aplica presets prontos de efeito (`gaussian-blur`, `directional-blur`, `color-balance`, `brightness-contrast`, `curves`, `glow`, `drop-shadow`, `cinematic-look`, `text-pop`) |
| `mcp_aftereffects_get_effects_help` | Documentação das opções de efeitos disponíveis |
| `test-animation` | Testa animações básicas na composição |
| `run-bridge-test` | Executa `bridgeTestEffects` para validar comunicação MCP <-> AE |

### Resource e Prompts MCP

- Resource: `aftereffects://compositions` (executa `listCompositions` e aguarda o bridge)
- Prompts: `list-compositions`, `analyze-composition`, `create-composition`

### Scripts `.jsx` Permitidos em `run-script` (`allowedScripts` em `src/index.ts`)

- Leitura e inspeção: `getProjectInfo`, `listCompositions`, `getLayerInfo`
- Criação: `createComposition`, `createTextLayer`, `createShapeLayer`, `createSolidLayer`, `createCamera`
- Edição de camadas e composição: `setLayerProperties`, `batchSetLayerProperties`, `setCompositionProperties`, `duplicateLayer`, `deleteLayer`, `setLayerMask`
- Animação e efeitos: `setLayerKeyframe`, `setLayerExpression`, `applyEffect`, `applyEffectTemplate`
- Diagnóstico: `test-animation`, `bridgeTestEffects`

## Fluxo Operacional Recomendado

1. **Verifique o bridge**: execute `run-script` com `getProjectInfo` ou `listCompositions` e em seguida chame `get-results`.
2. **Aguarde o ciclo do painel**: como a comunicação é baseada em arquivos (`ae_command.json` -> `ae_mcp_result.json`), espere alguns segundos após `run-script` antes de chamar `get-results`. Se `ae_mcp_result.json` tiver mais de 30s, confirme que o painel `mcp-bridge-auto.jsx` está aberto com *Auto-run* ativo.
3. **Trabalhe por composição**: crie ou inspecione a composição alvo, adicione camadas (texto, shapes, sólidos, câmera), configure propriedades e aplique keyframes/expressões em passos pequenos e verificáveis.
4. **Cuidado com ações destrutivas**: confirme antes de executar `deleteLayer` ou sobrescrever propriedades em lote (`batchSetLayerProperties`) em projetos importantes.
