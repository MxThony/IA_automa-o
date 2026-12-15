#!/usr/bin/env python3
"""Gera narracao em .mp3 usando a API REST da ElevenLabs.

Le ELEVENLABS_API_KEY (e opcionais ELEVENLABS_VOICE_ID / ELEVENLABS_MODEL_ID)
do ambiente ou de .env. Inclui modo --dry-run para estimar consumo de creditos
antes de gastar a cota gratuita (10.000 creditos/mes).

Exemplos:
  python3 scripts/narrar_elevenlabs.py --file roteiro.txt --dry-run
  python3 scripts/narrar_elevenlabs.py --text "Ola mundo" --output saida/teste.mp3
  python3 scripts/narrar_elevenlabs.py --list-voices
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
except ImportError:  # pragma: no cover
    load_dotenv = None


API_BASE = "https://api.elevenlabs.io/v1"
DEFAULT_VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"  # George (multilingual)
DEFAULT_MODEL_ID = "eleven_multilingual_v2"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"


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


def read_input_text(text: str | None, file_path: str | None) -> str:
    if text and file_path:
        raise ValueError("Use apenas --text ou --file, nao ambos ao mesmo tempo.")
    if file_path:
        p = Path(file_path)
        if not p.is_file():
            raise FileNotFoundError(f"Arquivo nao encontrado: {file_path}")
        content = p.read_text(encoding="utf-8").strip()
    elif text:
        content = text.strip()
    elif not sys.stdin.isatty():
        content = sys.stdin.read().strip()
    else:
        raise ValueError("Forneca --text, --file ou texto via stdin.")
    if not content:
        raise ValueError("Texto de entrada esta vazio.")
    return content


def list_voices(api_key: str, timeout: int) -> None:
    req = urllib.request.Request(
        f"{API_BASE}/voices",
        headers={"xi-api-key": api_key, "Accept": "application/json"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    for voice in data.get("voices", []):
        vid = voice.get("voice_id", "")
        name = voice.get("name", "")
        category = voice.get("category", "")
        print(f"{vid}\t{name}\t({category})")


def synthesize_speech(
    *,
    api_key: str,
    voice_id: str,
    model_id: str,
    text: str,
    output_format: str,
    stability: float,
    similarity_boost: float,
    style: float,
    speaker_boost: bool,
    timeout: int,
) -> bytes:
    url = f"{API_BASE}/text-to-speech/{voice_id}?output_format={output_format}"
    payload = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": stability,
            "similarity_boost": similarity_boost,
            "style": style,
            "use_speaker_boost": speaker_boost,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Erro HTTP {exc.code} da ElevenLabs: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Falha de rede ao chamar ElevenLabs: {exc.reason}") from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gera narracao .mp3 via API REST ElevenLabs.")
    parser.add_argument("--text", help="Texto direto para narrar.")
    parser.add_argument("--file", dest="file_path", help="Arquivo .txt/.md com o roteiro.")
    parser.add_argument("--output", default="narracao.mp3", help="Arquivo .mp3 de saida (padrao: narracao.mp3).")
    parser.add_argument("--voice-id", default=None, help="Voice ID da ElevenLabs (padrao: ELEVENLABS_VOICE_ID).")
    parser.add_argument(
        "--model",
        default=None,
        help="Model ID (ex.: eleven_multilingual_v2 ou eleven_flash_v2_5).",
    )
    parser.add_argument("--format", dest="output_format", default=DEFAULT_OUTPUT_FORMAT, help="Formato de audio.")
    parser.add_argument("--stability", type=float, default=0.5, help="Estabilidade da voz (0.0 a 1.0).")
    parser.add_argument("--similarity", type=float, default=0.75, help="Similaridade ao timbre (0.0 a 1.0).")
    parser.add_argument("--style", type=float, default=0.0, help="Intensidade de estilo (0.0 a 1.0).")
    parser.add_argument("--no-speaker-boost", action="store_true", help="Desativa use_speaker_boost.")
    parser.add_argument("--timeout", type=int, default=90, help="Timeout HTTP em segundos.")
    parser.add_argument("--list-voices", action="store_true", help="Lista as vozes disponiveis na conta e sai.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Mostra contagem de caracteres/creditos estimados sem chamar a API.",
    )
    return parser.parse_args()


def main() -> int:
    load_env_file()
    args = parse_args()

    api_key = os.getenv("ELEVENLABS_API_KEY")
    voice_id = args.voice_id or os.getenv("ELEVENLABS_VOICE_ID", DEFAULT_VOICE_ID)
    model_id = args.model or os.getenv("ELEVENLABS_MODEL_ID", DEFAULT_MODEL_ID)

    if args.list_voices:
        if not api_key:
            print("Erro: defina ELEVENLABS_API_KEY no .env ou ambiente.", file=sys.stderr)
            return 1
        try:
            list_voices(api_key, args.timeout)
            return 0
        except Exception as exc:
            print(f"Erro ao listar vozes: {exc}", file=sys.stderr)
            return 1

    try:
        text = read_input_text(args.text, args.file_path)
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    char_count = len(text)
    multiplier = 0.5 if "flash" in model_id.lower() or "turbo" in model_id.lower() else 1.0
    estimated_credits = int(char_count * multiplier)

    if args.dry_run:
        print(
            f"[dry-run] Caracteres: {char_count} | Modelo: {model_id} | "
            f"Voice ID: {voice_id} | Creditos estimados: ~{estimated_credits} | Saida: {args.output}"
        )
        return 0

    if not api_key:
        print("Erro: defina ELEVENLABS_API_KEY no .env ou ambiente.", file=sys.stderr)
        return 1

    try:
        audio_bytes = synthesize_speech(
            api_key=api_key,
            voice_id=voice_id,
            model_id=model_id,
            text=text,
            output_format=args.output_format,
            stability=args.stability,
            similarity_boost=args.similarity,
            style=args.style,
            speaker_boost=not args.no_speaker_boost,
            timeout=args.timeout,
        )
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(audio_bytes)
    size_kb = len(audio_bytes) / 1024
    print(
        f"Audio salvo em {out_path} ({size_kb:.1f} KB) | "
        f"Caracteres: {char_count} | Creditos estimados: ~{estimated_credits}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
