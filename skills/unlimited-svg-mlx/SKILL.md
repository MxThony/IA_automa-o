---
name: unlimited-svg-mlx
description: Converts raster images (logos, icons, illustrations, diagrams, screenshots, photos) into layered, editable SVGs locally on Apple Silicon (macOS) using Unlimited-SVG (Baidu, MIT) via MLX, ready to embed as Smart Objects in Adobe Photoshop or edit in Adobe Illustrator.
---

# Unlimited-SVG MLX (Vetorização Local em Camadas no macOS)

Converte imagens raster em **SVG editável e estruturado em camadas** localmente no Mac (Apple Silicon), sem gastar créditos de IA e sem deixar buracos como o *Image Trace* do Illustrator (o modelo desenha o fundo primeiro e reconstrói o que está atrás dos objetos).

## Quando usar
- Redesenhar logos, ícones, selos, diagramas ou ilustrações raster em vetor limpo.
- Preparar um asset antes de levar para o **Photoshop** (**Colocar Incorporado** como **Objeto Inteligente**) ou **Illustrator**.
- Não usar como substituto de recorte de foto real com fundo transparente (para isso, usar **Remover Fundo** nativo do Photoshop).

## Instalação no macOS (Apple Silicon)
Recomenda-se instalar em um ambiente virtual Python dedicado:

```bash
python3 -m venv ~/.venvs/unlimited-svg
source ~/.venvs/unlimited-svg/bin/activate
pip install unlimited-svg-mlx
```

Modelos disponíveis (download automático na 1ª execução via Hugging Face):
- **Q8 (recomendado para equilíbrio velocidade/RAM):** ~3,56 GB (`anionex/Unlimited-SVG-MLX-Q8` ou `dennny123/Unlimited-SVG-mlx-8bit`).
- **BF16 (fidelidade máxima):** ~6,67 GB.

Alternativa sem download local (teste rápido): Hugging Face Space oficial `baidu/Unlimited-SVG` (ZeroGPU).

## Parâmetros essenciais (Temperatura)
- **Logos, ícones, CAD, gráficos e diagramas:** `--temperature 0.0` a `0.3` (preserva geometria e traço exato).
- **Fotos e cenas complexas:** `--temperature 0.5` a `0.8` (evita loops repetitivos em temperatura `0`).
- **Atenção ao tempo:** logos levam poucos mil tokens (~2K); ilustrações complexas chegam a 15K–25K tokens e podem levar alguns minutos. Se a geração atingir o limite e truncar, recorte/simplifique a imagem de entrada.
- **Transparência:** se o PNG tiver canal alfa, componha sobre fundo branco antes de vetorizar (evita fundo preto).

## Integração obrigatória com o fluxo do estúdio
1. Gerar o `.svg` limpo na pasta do projeto (`assets/vectors/` ou equivalente).
2. No **Photoshop 2027 (PT-BR)**, sempre importar usando **Colocar Incorporado** (*Place Embedded*) — nunca *Place Linked*.
3. Manter como **Objeto Inteligente** (nunca rasterizar). Quando precisar editar nós, cores ou curvas, abrir o Objeto Inteligente no **Adobe Illustrator**, salvar (`Cmd+S`) e voltar para o Photoshop atualizado.
4. Organizar dentro da pasta correta da prancheta (`logo` em vermelho, `imgs`/`effect` em amarelo, ou `background` em verde-água).

## Referências
- Modelo oficial: https://github.com/baidu/Unlimited-SVG (MIT, arXiv 2612.24780)
- Port Apple Silicon MLX: `Anionex/unlimited-svg-mlx` (PyPI: `unlimited-svg-mlx`)
