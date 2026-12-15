#!/usr/bin/env python3
"""Cliente CLI para delegar subtarefas baratas ao GitHub Models.

Conecta em https://models.inference.ai.azure.com/chat/completions usando
GITHUB_TOKEN (lido do ambiente ou de .env) para quebrar tarefas, revisar
textos/codigo e executar subtarefas repetitivas sem consumir a cota principal.

Exemplos:
  python3 scripts/llm_router.py --task breakdown --prompt "Criar pipeline de legendas"
  python3 scripts/llm_router.py --task review-text --file rascunho.md
  git diff | python3 scripts/llm_router.py --task review-code
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - fallback sem python-dotenv
    load_dotenv = None


DEFAULT_ENDPOINT = "https://models.inference.ai.azure.com"
DEFAULT_MODEL = "gpt-4o-mini"

TASK_SYSTEM_PROMPTS: dict[str, str] = {
    "general": (
        "Voce e um assistente tecnico objetivo e direto. Responda em portugues do Brasil, "
        "sem rodeios, sem travessoes artificiais e sem cliches de IA."
    ),
    "breakdown": (
        "Voce e um arquiteto tecnico. Quebre o pedido em 3 a 8 subtarefas pequenas, "
        "ordenadas e verificaveis. Para cada subtarefa informe: objetivo, arquivos provaveis "
        "e criterio objetivo de validacao. Seja conciso e direto em PT-BR."
    ),
    "review-text": (
        "Voce e um revisor editorial anti-slop em PT-BR. Identifique e corrija qualquer "
        "sinal de texto gerado por IA: travessoes desnecessarios, emojis em texto profissional, "
        "cliches ('no cenario atual', 'e importante ressaltar', 'robusto', 'desbloquear o potencial', "
        "'nao e apenas X, mas Y'), voz passiva excessiva e frases de tamanho uniforme. "
        "Entregue: 1) problemas encontrados e 2) versao reescrita natural."
    ),
    "review-code": (
        "Voce e um revisor de codigo focado em evidencias. Analise o codigo ou diff fornecido "
        "buscando bugs reais, falhas de seguranca, segredos expostos, tratamento fragil de erro "
        "e problemas de performance. Classifique os achados em Bloqueadores, Recomendados e "
        "Opcionais. Evite nitpicks cosmeticos."
    ),
}


def load_env_file() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    env_path = repo_root / ".env"
    if load_dotenv is not None:
        load_dotenv(env_path)
        return
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def build_user_content(prompt: str | None, file_path: str | None) -> str:
    parts: list[str] = []
    if prompt:
        parts.append(prompt.strip())
    if file_path:
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"Arquivo nao encontrado: {file_path}")
        parts.append(f"Conteudo de {path.name}:\n\n{path.read_text(encoding='utf-8')}")
    if not sys.stdin.isatty():
        stdin_text = sys.stdin.read().strip()
        if stdin_text:
            parts.append(f"Entrada padrao (stdin):\n\n{stdin_text}")
    combined = "\n\n---\n\n".join(parts).strip()
    if not combined:
        raise ValueError("Forneca --prompt, --file ou conteudo via stdin.")
    return combined


def call_github_models(
    *,
    token: str,
    endpoint: str,
    model: str,
    system_prompt: str,
    user_content: str,
    temperature: float,
    max_tokens: int,
    timeout: int,
) -> dict:
    url = f"{endpoint.rstrip('/')}/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Erro HTTP {exc.code} em {url}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Falha de conexao com {url}: {exc.reason}") from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Roteador leve para GitHub Models (subtarefas baratas sem gastar cota principal)."
    )
    parser.add_argument(
        "--task",
        choices=sorted(TASK_SYSTEM_PROMPTS.keys()),
        default="general",
        help="Tipo de subtarefa (define o system prompt padrao).",
    )
    parser.add_argument("--prompt", help="Instrucao ou pergunta direta.")
    parser.add_argument("--file", dest="file_path", help="Caminho de arquivo de entrada para analise/revisao.")
    parser.add_argument("--system", help="Sobrescreve o system prompt padrao da tarefa.")
    parser.add_argument(
        "--model",
        default=None,
        help="Modelo no GitHub Models (padrao: GITHUB_MODELS_DEFAULT_MODEL ou gpt-4o-mini).",
    )
    parser.add_argument("--temperature", type=float, default=0.2, help="Temperatura de geracao (padrao: 0.2).")
    parser.add_argument("--max-tokens", type=int, default=1500, help="Limite de tokens de saida (padrao: 1500).")
    parser.add_argument("--timeout", type=int, default=60, help="Timeout HTTP em segundos (padrao: 60).")
    parser.add_argument("--json", action="store_true", dest="raw_json", help="Imprime resposta JSON completa da API.")
    parser.add_argument("--output", help="Salva o texto gerado neste arquivo.")
    return parser.parse_args()


def main() -> int:
    load_env_file()
    args = parse_args()

    token = os.getenv("GITHUB_TOKEN")
    if not token:
        print("Erro: defina GITHUB_TOKEN no ambiente ou no arquivo .env.", file=sys.stderr)
        return 1

    endpoint = os.getenv("GITHUB_MODELS_ENDPOINT", DEFAULT_ENDPOINT)
    model = args.model or os.getenv("GITHUB_MODELS_DEFAULT_MODEL", DEFAULT_MODEL)
    system_prompt = args.system or TASK_SYSTEM_PROMPTS[args.task]

    try:
        user_content = build_user_content(args.prompt, args.file_path)
        response = call_github_models(
            token=token,
            endpoint=endpoint,
            model=model,
            system_prompt=system_prompt,
            user_content=user_content,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            timeout=args.timeout,
        )
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    if args.raw_json:
        output_text = json.dumps(response, ensure_ascii=False, indent=2)
    else:
        choices = response.get("choices") or []
        if not choices:
            print("Erro: resposta sem choices retornada pela API.", file=sys.stderr)
            return 1
        output_text = (choices[0].get("message", {}).get("content") or "").strip()

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output_text + "\n", encoding="utf-8")
        print(f"Saida salva em {out_path}", file=sys.stderr)
    else:
        print(output_text)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
