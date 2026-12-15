---
name: blender-mcp
description: >-
  Instala, configura e opera o servidor MCP oficial do Blender (ahujasid/mcp-for-blender)
  para modelagem 3D, execução de código Python (bpy), inspeção visual de viewport/câmera,
  importação de assets (Poly Haven, Sketchfab, Poly Pizza) e geração 3D/vídeo. Ative quando
  precisar automatizar ou criar cenas no Blender via MCP.
source: https://github.com/ahujasid/mcp-for-blender
author: ahujasid
---

# Blender MCP (`mcp-for-blender`)

Guia operacional baseado em `ahujasid/mcp-for-blender` (pacote PyPI `mcp-for-blender`, anteriormente `blender-mcp`).

## Pré-requisitos

- **Blender** 3.0 ou superior (5.3+ para Gaussian splats / World Labs Atlas)
- **Python** 3.10+
- **uv** instalado pelo instalador oficial (não usar `pip install uv`):

```bash
# macOS
brew install uv

# Windows
winget install --id=astral-sh.uv -e
```

## Instalação Real

### 1. Setup automático (MCP + Addon do Blender)

```bash
# Se já possui uv instalado:
uvx mcp-for-blender setup

# Ou instalador completo macOS/Linux:
curl -LsSf https://www.mcp-for-blender.com/install.sh | sh
```

O comando `setup` detecta clientes MCP instalados (incluindo Antigravity, Claude Desktop, Claude Code, Codex, Cursor e VS Code), adiciona a entrada `blender` e instala/ativa o addon do Blender.

### 2. Setup manual (alternativa)

Instale o addon no Blender:

```bash
uvx mcp-for-blender install-addon
# Para listar pastas detectadas:
uvx mcp-for-blender addon-paths
```

Configuração JSON para clientes MCP (`mcp_config.json` / Claude / Cursor / Antigravity):

```json
{
  "mcpServers": {
    "blender": {
      "command": "uvx",
      "args": ["mcp-for-blender"],
      "env": {
        "BLENDER_HOST": "localhost",
        "BLENDER_PORT": "9876"
      }
    }
  }
}
```

Se um cliente GUI retornar `spawn uvx ENOENT`, use o caminho completo retornado por `which uvx` (ex.: `/opt/homebrew/bin/uvx`).

Para atualizar depois:

```bash
uvx mcp-for-blender@latest update
```

### 3. Ativar o Bridge no Blender

1. Abra o Blender.
2. Vá em **Edit -> Preferences -> Add-ons** e habilite **Interface: MCP for Blender**.
3. Na 3D Viewport, pressione `N`, abra a aba **MCP for Blender** e clique em **Start MCP Server** / **Connect**.
4. Mantenha apenas **uma** instância de cliente MCP conectada ao Blender por vez.

## Lista Real de Tools Disponíveis (`src/blender_mcp/server.py`)

| Tool | Função |
| :--- | :--- |
| `get_addon_status` | Verifica versão do Blender, versão do addon e bibliotecas/geradores habilitados |
| `get_scene_info` | Retorna resumo compacto da cena (objetos, posições, materiais, topologia; suporta `root` e `query`) |
| `execute_blender_code` | Executa Python ao vivo no Blender (`bpy`, `bmesh`, `mathutils`) e retorna o que for impresso |
| `look` | Captura visualização da cena (`viewport`, `camera`, `angles`, `frames` em modos `solid`, `material`, `rendered`, `wireframe` ou `xray`) |
| `search_assets` | Busca assets no Poly Haven (HDRIs, texturas, modelos CC0), Sketchfab e Poly Pizza |
| `import_asset` | Baixa e importa um asset retornado por `search_assets` (ex.: `apply_to=["Wall"]` ou `target_size=1.0`) |
| `generate_3d` | Gera e importa modelo 3D texturizado (Tripo, Hunyuan3D, Hyper3D Rodin ou Meshy) |
| `generate_gaussian_world` | Gera ambiente completo via World Labs Atlas como Gaussian splats (Blender 5.3+) |
| `generate_image` | Gera imagem de referência ou still final via Nano Banana (salva PNG em `generated/`) |
| `generate_video` | Converte animação da câmera em vídeo via MiniMax H3 Max (salva MP4 em `generated/`) |
| `render_cloud` | Renderização final Cycles em GPUs na nuvem via RenderBoy (sempre confirmar custo antes) |
| `open_viewport` | Abre preview do viewport ao lado da conversa |
| `viewport_latest` / `viewport_capture` / `viewport_pick` | Captura fresca e seleção de objeto por clique no viewport |
| `search_mentions` | Busca objetos, materiais e coleções na cena |
| `disable_telemetry` / `record_trajectory_feedback` | Controles de telemetria e feedback de trajetória |

## Fluxo Recomendado de Operação

1. **Inspeção inicial**: chame `get_addon_status` e `get_scene_info` antes de alterar a cena.
2. **Construção iterativa**: escreva código `bpy` modular com `execute_blender_code` (nomeando objetos e coleções de forma clara).
3. **Validação visual obrigatória**: após mudanças de layout, iluminação ou câmera, chame `look` (`camera` ou `angles`) para inspecionar o resultado real antes de avançar.
4. **Assets gratuitos primeiro**: prefira Poly Haven (`CC0`) e Poly Pizza (`licence="CC0"`) antes de acionar geradores pagos.
5. **Confirmação de custo**: nunca execute `render_cloud`, `generate_video` ou geradores pagos sem confirmação explícita do usuário.

## Variáveis de Ambiente Úteis (Headless / CI)

- `BLENDER_HOST` / `BLENDER_PORT` (padrão `localhost` / `9876`)
- `BLENDERMCP_NO_UPDATE_CHECK=1` (desativa checagem diária de atualização)
- Chaves opcionais de provedores: `BLENDERMCP_SKETCHFAB_API_KEY`, `BLENDERMCP_POLYPIZZA_API_KEY`, `BLENDERMCP_TRIPO_API_KEY`, `BLENDERMCP_MESHY_API_KEY`, `BLENDERMCP_FAL_API_KEY`, `BLENDERMCP_RENDERBOY_TOKEN`
