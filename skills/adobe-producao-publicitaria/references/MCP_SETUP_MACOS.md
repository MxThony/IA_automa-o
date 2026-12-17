# Setup de MCPs e Skills Adobe no macOS (Photoshop + Illustrator)

Guia de referência rápida dos servidores MCP e skills verificados para macOS.

## Opção A — Dupla Dedicada (Recomendada para Photoshop PT-BR + Illustrator)

### 1. Photoshop: `photoshop-mcp-imt`
- **Repositório:** https://github.com/Immersive-Media-Technologies/photoshop-mcp-imt
- **Por que usar:**
  - Funciona em Photoshop em **Português (PT-BR)** e qualquer idioma da Adobe (não depende de `"Background"` em inglês).
  - **Visão integrada ("checks its work by sight"):** o agente confere visualmente o documento após cada passo.
  - 135 ferramentas + biblioteca própria de skills (incluindo **Generative Expand**, **Generative Fill**, camadas, textos e ações).
  - Roda direto via AppleScript/ExtendScript no macOS, com ponte UXP opcional (`dist/uxp/ps-mcp-imt-bridge.ccx`) para quando o Photoshop estiver em diálogo modal.
- **Requisitos macOS:** Node.js 18+, Photoshop 2024–2026 aberto. Na primeira execução, conceder permissão em *Ajustes do Sistema → Privacidade e Segurança → Automação*.

### 2. Illustrator: `krVatsal/illustrator-mcp`
- **Repositório:** https://github.com/krVatsal/illustrator-mcp
- **Por que usar:** leve, envia scripts ExtendScript (`.jsx`) direto para o Illustrator aberto no macOS via `osascript` (sem plugin UXP) e captura screenshot da janela para conferência.
- **Instalação rápida:**
  ```bash
  git clone https://github.com/krVatsal/illustrator-mcp.git
  cd illustrator-mcp
  python3 -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt
  ```
- **Skills complementares de scripting Illustrator (GitHub Awesome Copilot):**
  - `https://github.com/github/awesome-copilot/blob/main/skills/adobe-illustrator-scripting/SKILL.md`
  - `https://github.com/github/awesome-copilot/blob/main/skills/adobe-illustrator-integrations/SKILL.md`

---

## Opção B — Servidor Unificado (Photoshop + Illustrator + AE + Premiere)

- **Repositório:** https://github.com/AJSMonty/adobe-mcp
- **Skill instalável direto:**
  ```bash
  npx skills add AJSMonty/adobe-mcp
  ```
- **Por que usar:** um único servidor MCP com fluxo *cross-app* (ex.: vetor do Illustrator → composição no Photoshop), preview visual inline e base de erros auto-aprendiz.

---

## Opção C — Fallback Nativo (Zero MCP, sempre funcional no macOS)

Mesmo sem nenhum servidor MCP instalado ou ativo, o `agy` pode operar Photoshop e Illustrator imediatamente usando o runner local:

```bash
bash scripts/run_adobe_jsx.sh photoshop scripts/ps_inspect_kv.jsx
bash scripts/run_adobe_jsx.sh illustrator scripts/ai_inspect_doc.jsx
```

Na primeira execução, o macOS solicitará permissão de **Automação** para o Terminal/Antigravity controlar o Adobe Photoshop / Adobe Illustrator.

---

## Magnific MCP (Banco de Stock via OAuth)

- **Endpoint Streamable HTTP:** `https://mcp.magnific.com` (autenticação OAuth em `https://auth.magnific.com/realms/mcp`)
- **Registro no Antigravity:**
  ```bash
  agy mcp add magnific https://mcp.magnific.com
  ```
- **Regra obrigatória de uso:** usar **ESTRITAMENTE como banco de stock** (fotos, vetores, ilustrações e ícones). **Não gastar créditos do Magnific** com remoção de fundo ou upscale (usar sempre os recursos nativos do Photoshop 2027 via `photoshop-mcp-imt`).

---

## Referência Opcional Fora da Adobe (`CLI-Anything`)

- **Repositório:** https://github.com/HKUDS/CLI-Anything
- **Escopo:** manter apenas como guia opcional para futuros softwares **fora do ecossistema Adobe** (ex.: Blender, Inkscape, LibreOffice, Zoom, Audacity).
- **Restrição:** **não usar** para substituir os servidores MCP (`photoshop-mcp-imt`, `illustrator-mcp`) nem os scripts ExtendScript `.jsx` da Adobe no macOS.
