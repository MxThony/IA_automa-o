#!/usr/bin/env python3
"""Obsidian Aula Auto: captura audio interno de aulas no macOS, transcreve localmente
com faster-whisper e salva anotacoes estruturadas automaticamente no Obsidian.

Modos principais:
  --auto               Standby de baixo consumo no BlackHole 2ch (inicia/encerra aulas sozinho)
  --play [spec]        Gravacao manual rapida (ou retoma aula pausada)
  --pause              Pausa gravacao mantendo status em-andamento
  --stop               Encerra gravacao ou standby salvando ultimo bloco (status: concluida)
  --check              Diagnostico completo (Mac, Obsidian, Whisper, LLM, BlackHole)
  --test-audio         Teste rapido de 3s medindo nivel de sinal (dBFS)
  --setup-multi-output Cria e ativa Saida Multipla (fone/alto-falante + BlackHole 2ch) no macOS
"""

from __future__ import annotations

import argparse
import array
from collections import deque
import datetime as dt
import importlib.util
import json
import math
import os
import platform
import queue
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.json"
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"

STATE_DIR = Path.home() / ".config" / "obsidian_aula_auto"
STATE_FILE = STATE_DIR / "last_session.json"
PID_FILE = STATE_DIR / "active.pid"
PAUSE_FLAG_FILE = STATE_DIR / "pause.flag"
DEFAULT_LOG_FILE = STATE_DIR / "last_run.log"

RAW_DIR_NAME = "_transcricoes"
MIN_BLOCK_SECONDS = 60
MAX_BLOCK_SECONDS = 120
DEFAULT_BLOCK_SECONDS = 90
DEFAULT_SILENCE_END_SECONDS = 45.0
DEFAULT_SILENCE_THRESHOLD_DB = -45.0
DEFAULT_SPEECH_START_SECONDS = 3.0
AUTO_FRAME_SECONDS = 0.5
AUTO_BRIDGE_SILENCE_SECONDS = 1.5
SAMPLE_RATE = 16000
CHANNELS = 1
MAX_FULL_TRANSCRIPT_CHARS = 22000

DEFAULT_CONFIG: dict[str, Any] = {
    "vault_path": "",
    "courses_dir": "Cursos & Anotacoes",
    "template_name": "Template - Aula.md",
    "llm_provider": "ollama",
    "llm_model": "",
    "ollama_url": "http://localhost:11434",
    "audio_device": "BlackHole",
    "primary_output": "",
    "block_seconds": DEFAULT_BLOCK_SECONDS,
    "silence_end_seconds": DEFAULT_SILENCE_END_SECONDS,
    "silence_threshold_db": DEFAULT_SILENCE_THRESHOLD_DB,
    "speech_start_seconds": DEFAULT_SPEECH_START_SECONDS,
    "whisper_model": "auto",
    "language": "pt",
}

LOOPBACK_KEYWORDS = (
    "blackhole",
    "loopback",
    "soundflower",
    "stereo mix",
    "mixagem estereo",
    "mixagem estéreo",
    "vb-cable",
    "cable output",
    "voicemeeter",
    "virtual audio",
    "monitor of",
    "wasapi",
)

FALLBACK_TEMPLATE = """---
curso: ""
modulo: ""
aula: ""
data: "{{date}}"
status: em-andamento
tags:
  - curso
  - anotacoes
---

# {{title}}

## Resumo Executivo
- Ponto principal 1
- Ponto principal 2
- Ponto principal 3

---

## Tópicos e Conceitos-Chave

### 1. [Nome do Tópico]
- Explicação objetiva do conceito.
- Exemplo prático ou aplicação direta.

### 2. [Nome do Tópico]
- Explicação objetiva do conceito.

---

## Ferramentas, Comandos e Referências Citadas
- **Ferramenta / Conceito:** Descrição curta de uso.

---

## Insights e Aplicações Práticas
- [ ] Ação ou experimento para testar nos projetos atuais

---

## Transcrição / Notas Brutas
> Cole ou vincule aqui o bloco transcrito pelo fluxo local, se necessário.
"""

SYSTEM_PROMPT_NOTES = """Voce e um redator tecnico especializado em estruturar anotacoes de aula em portugues do Brasil (PT-BR) para Obsidian.

Regras obrigatorias:
1. Siga EXATAMENTE a estrutura de secoes do arquivo "Template - Aula.md" fornecido:
   - Frontmatter YAML com: curso, modulo, aula, data, status, tags (curso, anotacoes)
   - Titulo H1: # <Titulo da Aula>
   - ## Resumo Executivo (3 a 5 bullets curtos e diretos)
   - Separador ---
   - ## Tópicos e Conceitos-Chave (subsecoes numeradas ### 1., ### 2., etc., cada uma com explicacao objetiva e exemplo pratico quando citado)
   - Separador ---
   - ## Ferramentas, Comandos e Referências Citadas (lista com **Nome:** descricao curta; se nada tiver sido citado ainda, escreva apenas "- Nenhuma ferramenta ou referencia citada ate o momento.")
   - Separador ---
   - ## Insights e Aplicações Práticas (itens acionaveis em formato checklist "- [ ] ...")
   - Separador ---
   - ## Transcrição / Notas Brutas (mantenha exatamente o bloco de vinculo fornecido pelo usuario)
2. Estilo editorial rigoroso:
   - Escreva em portugues claro, direto e tecnico, sem enrolacao.
   - NUNCA use travessoes (—) nem meia-risca (–) no texto. Use virgula, dois-pontos ou ponto final.
   - NUNCA use emojis.
   - NUNCA use cliches de IA ("no cenario atual", "e importante ressaltar", "vale destacar", "robusto", "desbloquear", "jornada", "nao e apenas X, mas Y", "em suma", "por fim", "crucial", "fundamental", "revolucionario", "mergulhar fundo").
   - Nao invente conceitos, comandos ou ferramentas que nao estejam na transcricao.
   - Quando receber blocos novos, integre e consolide o conhecimento nas secoes sem repetir pontos ja registrados.
3. Retorne SOMENTE o documento Markdown final, sem cercas de codigo externas (```markdown) e sem comentarios fora da nota.
"""


@dataclass
class AudioDevice:
    index: str
    name: str
    backend: str
    is_loopback: bool = False
    is_default: bool = False


@dataclass
class LessonPaths:
    vault_dir: Path
    courses_dir: Path
    template_path: Path
    course_dir: Path
    note_path: Path
    raw_dir: Path
    raw_path: Path
    raw_wikilink: str


@dataclass
class AutoLessonSession:
    curso: str
    modulo: str
    titulo: str
    aula_label: str
    date_str: str
    paths: LessonPaths
    block_count: int
    accumulated_transcript: str
    previous_note: Optional[str]
    prev_state_snapshot: dict[str, Any]


# ---------------------------------------------------------------------------
# Configuracao (.env + config.json) e helpers de sistema
# ---------------------------------------------------------------------------


def load_env_file(env_path: Path = DEFAULT_ENV_PATH) -> None:
    """Carrega variaveis de ambiente de .env sem sobrescrever variaveis ja definidas."""
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv

        load_dotenv(dotenv_path=env_path, override=False)
        return
    except Exception:
        pass

    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except OSError:
        pass


def load_app_config(config_path: Optional[str] = None) -> tuple[dict[str, Any], Path]:
    """Carrega config.json mesclando com valores padrao seguros."""
    cfg_file = Path(config_path).expanduser() if config_path else DEFAULT_CONFIG_PATH
    merged = dict(DEFAULT_CONFIG)
    if cfg_file.is_file():
        try:
            user_data = json.loads(cfg_file.read_text(encoding="utf-8"))
            if isinstance(user_data, dict):
                merged.update(user_data)
        except Exception as exc:
            print(f"[config] Aviso: falha ao ler {cfg_file} ({exc}). Usando padroes.", file=sys.stderr)
    return merged, cfg_file


def get_mac_ram_gb() -> Optional[int]:
    if platform.system() != "Darwin":
        return None
    try:
        res = subprocess.run(
            ["sysctl", "-n", "hw.memsize"],
            capture_output=True,
            text=True,
            check=False,
        )
        raw = res.stdout.strip()
        if raw.isdigit():
            return max(1, round(int(raw) / (1024 ** 3)))
    except Exception:
        pass
    return None


def recommended_ollama_model() -> str:
    ram_gb = get_mac_ram_gb()
    if ram_gb is not None and ram_gb < 14:
        return "qwen2.5:3b"
    return "qwen2.5:7b"


def normalize_nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def find_child_normalized(parent: Path, target_name: str) -> Path:
    """Resolve filho de pasta comparando NFC para evitar duplicatas NFD/NFC no macOS."""
    target_nfc = normalize_nfc(target_name).casefold()
    if parent.exists():
        try:
            for entry in parent.iterdir():
                if normalize_nfc(entry.name).casefold() == target_nfc:
                    return entry
        except OSError:
            pass
    return parent / normalize_nfc(target_name)


def sanitize_filename(name: str) -> str:
    cleaned = normalize_nfc(name).strip()
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if not cleaned:
        raise ValueError("Nome de curso ou titulo invalido apos sanitizacao.")
    return cleaned


def is_loopback_name(name: str) -> bool:
    lower = normalize_nfc(name).casefold()
    return any(keyword in lower for keyword in LOOPBACK_KEYWORDS)


def detect_obsidian_vault(explicit_vault: Optional[str], config: dict[str, Any]) -> Path:
    """Resolve o cofre Obsidian a partir de --vault, config.json, OBSIDIAN_VAULT_PATH ou obsidian.json."""
    candidates: list[Path] = []
    if explicit_vault:
        candidates.append(Path(explicit_vault).expanduser())

    cfg_vault = str(config.get("vault_path") or "").strip()
    if cfg_vault:
        candidates.append(Path(cfg_vault).expanduser())

    env_vault = (os.getenv("OBSIDIAN_VAULT_PATH") or "").strip()
    if env_vault:
        candidates.append(Path(env_vault).expanduser())

    # Fallback: verifica cofres abertos/registrados no Obsidian local
    obsidian_configs: list[Path] = []
    system = platform.system()
    if system == "Darwin":
        obsidian_configs.append(
            Path.home() / "Library" / "Application Support" / "obsidian" / "obsidian.json"
        )
    elif system == "Windows":
        appdata = os.getenv("APPDATA")
        if appdata:
            obsidian_configs.append(Path(appdata) / "obsidian" / "obsidian.json")
    else:
        obsidian_configs.append(Path.home() / ".config" / "obsidian" / "obsidian.json")

    for cfg in obsidian_configs:
        try:
            if not cfg.is_file():
                continue
            data = json.loads(cfg.read_text(encoding="utf-8"))
            vaults = list(data.get("vaults", {}).values())
            # Prioriza cofres abertos recentemente
            vaults.sort(key=lambda item: (bool(item.get("open")), int(item.get("ts") or 0)), reverse=True)
            for info in vaults:
                raw_path = info.get("path")
                if raw_path:
                    candidates.append(Path(raw_path).expanduser())
        except Exception:
            continue

    for candidate in candidates:
        try:
            if candidate.is_dir():
                return candidate
        except OSError:
            continue

    raise FileNotFoundError(
        "Cofre Obsidian nao encontrado. Defina 'vault_path' em config.json, "
        "passe --vault <caminho> ou defina OBSIDIAN_VAULT_PATH."
    )


def resolve_lesson_paths(
    vault_dir: Path,
    courses_dir_name: str,
    template_file_name: str,
    curso: str,
    titulo: str,
) -> LessonPaths:
    courses_dir = find_child_normalized(vault_dir, courses_dir_name)
    if not courses_dir.exists():
        courses_dir.mkdir(parents=True, exist_ok=True)

    template_path = find_child_normalized(courses_dir, template_file_name)
    safe_curso = sanitize_filename(curso)
    safe_titulo = sanitize_filename(titulo)

    if re.match(r"^aula\s*-\s*", safe_titulo, flags=re.IGNORECASE):
        note_stem = safe_titulo
    else:
        note_stem = f"Aula - {safe_titulo}"

    course_dir = find_child_normalized(courses_dir, safe_curso)
    raw_dir = find_child_normalized(course_dir, RAW_DIR_NAME)
    note_path = course_dir / f"{note_stem}.md"
    raw_stem = f"{note_stem} - Transcricao"
    raw_path = raw_dir / f"{raw_stem}.md"
    raw_wikilink = f"[[{RAW_DIR_NAME}/{raw_stem}]]"

    return LessonPaths(
        vault_dir=vault_dir,
        courses_dir=courses_dir,
        template_path=template_path,
        course_dir=course_dir,
        note_path=note_path,
        raw_dir=raw_dir,
        raw_path=raw_path,
        raw_wikilink=raw_wikilink,
    )


def load_template_text(template_path: Path) -> str:
    if template_path.is_file():
        return template_path.read_text(encoding="utf-8")
    local_tpl = PROJECT_ROOT / "templates" / "Template - Aula.md"
    if local_tpl.is_file():
        return local_tpl.read_text(encoding="utf-8")
    return FALLBACK_TEMPLATE


def format_yaml_str(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def build_frontmatter(
    *,
    curso: str,
    modulo: str,
    aula: str,
    date_str: str,
    status: str,
) -> str:
    lines = [
        "---",
        f"curso: {format_yaml_str(curso)}",
        f"modulo: {format_yaml_str(modulo)}",
        f"aula: {format_yaml_str(aula)}",
        f"data: {format_yaml_str(date_str)}",
        f"status: {status}",
        "tags:",
        "  - curso",
        "  - anotacoes",
        "---",
    ]
    return "\n".join(lines)


def sanitize_markdown_output(text: str) -> str:
    """Remove cercas de codigo externas e elimina travessoes/meia-risca no texto."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:markdown|md)?\s*\n", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\n```\s*$", "", cleaned)
    cleaned = re.sub(r"\s*[—–]\s*", ": ", cleaned)
    return cleaned.strip()


def enforce_note_structure(
    markdown_body: str,
    *,
    curso: str,
    modulo: str,
    aula: str,
    titulo: str,
    date_str: str,
    status: str,
    raw_wikilink: str,
    block_count: int,
) -> str:
    """Garante frontmatter YAML valido, ausencia de travessoes e link para transcricao bruta."""
    cleaned = sanitize_markdown_output(markdown_body)
    cleaned = re.sub(r"^---\s*\n.*?\n---\s*\n*", "", cleaned, count=1, flags=re.DOTALL).strip()

    if not cleaned.startswith("# "):
        cleaned = f"# {titulo}\n\n{cleaned}"

    raw_section_body = (
        f"> Transcrição bruta completa ({block_count} bloco(s) processado(s)): {raw_wikilink}"
    )

    pattern = re.compile(
        r"(##\s*Transcri[cç][aã]o\s*/\s*Notas\s*Brutas\s*\n)(.*)\Z",
        flags=re.IGNORECASE | re.DOTALL,
    )
    if pattern.search(cleaned):
        cleaned = pattern.sub(rf"\1{raw_section_body}", cleaned)
    else:
        cleaned = f"{cleaned}\n\n---\n\n## Transcrição / Notas Brutas\n{raw_section_body}"

    frontmatter = build_frontmatter(
        curso=curso,
        modulo=modulo,
        aula=aula,
        date_str=date_str,
        status=status,
    )
    return f"{frontmatter}\n\n{cleaned}\n"


def render_skeleton_note(
    *,
    curso: str,
    modulo: str,
    aula: str,
    titulo: str,
    date_str: str,
    status: str,
    raw_wikilink: str,
    block_count: int,
    fallback_notice: Optional[str] = None,
) -> str:
    notice = (
        f"- {fallback_notice}"
        if fallback_notice
        else "- Aguardando processamento do primeiro bloco de audio."
    )
    body = f"""# {titulo}

## Resumo Executivo
{notice}

---

## Tópicos e Conceitos-Chave

### 1. Em andamento
- Os conceitos principais serao consolidados automaticamente conforme os blocos forem transcritos.

---

## Ferramentas, Comandos e Referências Citadas
- Nenhuma ferramenta ou referencia citada ate o momento.

---

## Insights e Aplicações Práticas
- [ ] Revisar anotacoes ao final da aula

---

## Transcrição / Notas Brutas
> Transcrição bruta completa ({block_count} bloco(s) processado(s)): {raw_wikilink}
"""
    return enforce_note_structure(
        body,
        curso=curso,
        modulo=modulo,
        aula=aula,
        titulo=titulo,
        date_str=date_str,
        status=status,
        raw_wikilink=raw_wikilink,
        block_count=block_count,
    )


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.parent / f".{path.name}.tmp.{os.getpid()}"
    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Descoberta e captura de audio (ffmpeg e sounddevice)
# ---------------------------------------------------------------------------


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def has_sounddevice() -> bool:
    try:
        import sounddevice  # noqa: F401
        return True
    except Exception:
        return False


def choose_audio_backend(requested: str) -> str:
    if requested != "auto":
        return requested
    if platform.system() == "Darwin":
        if has_ffmpeg():
            return "ffmpeg"
        if has_sounddevice():
            return "sounddevice"
    else:
        if has_sounddevice():
            return "sounddevice"
        if has_ffmpeg():
            return "ffmpeg"
    raise RuntimeError(
        "Nenhum backend de captura de audio encontrado. Instale ffmpeg (brew install ffmpeg)."
    )


def list_ffmpeg_devices() -> list[AudioDevice]:
    system = platform.system()
    if system == "Darwin":
        cmd = ["ffmpeg", "-hide_banner", "-f", "avfoundation", "-list_devices", "true", "-i", ""]
    elif system == "Windows":
        cmd = ["ffmpeg", "-hide_banner", "-f", "dshow", "-list_devices", "true", "-i", "dummy"]
    else:
        return []

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    output = (proc.stderr or "") + "\n" + (proc.stdout or "")
    devices: list[AudioDevice] = []

    if system == "Darwin":
        in_audio = False
        for line in output.splitlines():
            if "AVFoundation audio devices:" in line:
                in_audio = True
                continue
            if "AVFoundation video devices:" in line:
                in_audio = False
                continue
            if not in_audio:
                continue
            m = re.search(r"\[(\d+)\]\s+(.+)$", line)
            if not m:
                continue
            idx = m.group(1)
            raw_name = m.group(2).strip()
            clean_name = re.sub(r"\s+\[(?:uid|serial):[^\]]+\]", "", raw_name).strip()
            devices.append(
                AudioDevice(
                    index=idx,
                    name=clean_name,
                    backend="ffmpeg",
                    is_loopback=is_loopback_name(clean_name),
                )
            )
    elif system == "Windows":
        in_audio = False
        for line in output.splitlines():
            if "DirectShow audio devices" in line:
                in_audio = True
                continue
            if "DirectShow video devices" in line:
                in_audio = False
                continue
            if "(audio)" in line or (in_audio and "Alternative name" not in line):
                m = re.search(r'"([^"]+)"', line)
                if m:
                    name = m.group(1).strip()
                    devices.append(
                        AudioDevice(
                            index=name,
                            name=name,
                            backend="ffmpeg",
                            is_loopback=is_loopback_name(name),
                        )
                    )
    return devices


def list_sounddevice_devices() -> list[AudioDevice]:
    import sounddevice as sd

    devices: list[AudioDevice] = []
    default_in = None
    try:
        default_pair = sd.default.device
        if isinstance(default_pair, (list, tuple)) and len(default_pair) >= 1:
            default_in = default_pair[0]
    except Exception:
        default_in = None

    for idx, info in enumerate(sd.query_devices()):
        if int(info.get("max_input_channels", 0)) <= 0:
            continue
        name = str(info.get("name", f"Device {idx}")).strip()
        devices.append(
            AudioDevice(
                index=str(idx),
                name=name,
                backend="sounddevice",
                is_loopback=is_loopback_name(name),
                is_default=(idx == default_in),
            )
        )
    return devices


def list_audio_devices(backend: str) -> list[AudioDevice]:
    if backend == "sounddevice":
        return list_sounddevice_devices()
    if backend == "ffmpeg":
        return list_ffmpeg_devices()
    raise ValueError(f"Backend de audio desconhecido: {backend}")


def print_devices(devices: list[AudioDevice], backend: str) -> None:
    print(f"\nDispositivos de entrada detectados (backend: {backend}):")
    if not devices:
        print("  Nenhum dispositivo de entrada encontrado.")
        return
    has_loopback = False
    for dev in devices:
        tags: list[str] = []
        if dev.is_loopback:
            tags.append("LOOPBACK RECOMENDADO")
            has_loopback = True
        if dev.is_default:
            tags.append("padrao")
        suffix = f"  [{', '.join(tags)}]" if tags else ""
        print(f"  [{dev.index}] {dev.name}{suffix}")

    if not has_loopback and platform.system() == "Darwin":
        print(
            "\nAviso: nenhum driver loopback (como BlackHole 2ch) foi detectado.\n"
            "Para capturar audio interno do sistema sem ruido de microfone no macOS:\n"
            "  1. Instale: brew install blackhole-2ch\n"
            "  2. Reinicie o audio: sudo killall coreaudiod\n"
            "  3. Rode: .venv/bin/python scripts/anotar_aula.py --setup-multi-output"
        )


def resolve_device(devices: list[AudioDevice], selector: Optional[str]) -> AudioDevice:
    if not devices:
        raise RuntimeError("Nenhum dispositivo de audio disponivel para captura.")

    if selector:
        sel_norm = normalize_nfc(selector).strip()
        for dev in devices:
            if dev.index == sel_norm:
                return dev
        sel_cf = sel_norm.casefold()
        for dev in devices:
            if normalize_nfc(dev.name).casefold() == sel_cf:
                return dev
        matches = [dev for dev in devices if sel_cf in normalize_nfc(dev.name).casefold()]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            names = ", ".join(f"[{d.index}] {d.name}" for d in matches)
            raise ValueError(f"Seletor '{selector}' ambiguo. Correspondencias: {names}")
        raise ValueError(
            f"Dispositivo '{selector}' nao encontrado. Execute --list-devices para ver as opcoes."
        )

    loopbacks = [d for d in devices if d.is_loopback]
    if len(loopbacks) == 1:
        return loopbacks[0]

    print_devices(devices, devices[0].backend)
    if not sys.stdin.isatty():
        raise ValueError(
            "Informe --device ou defina 'audio_device' em config.json."
        )
    choice = input("\nDigite o indice ou parte do nome do dispositivo para gravar: ").strip()
    if not choice:
        raise ValueError("Nenhum dispositivo selecionado.")
    return resolve_device(devices, choice)


class FFmpegContinuousRecorder:
    """Captura audio continuo com ffmpeg -f segment sem perder segundos entre blocos."""

    def __init__(
        self,
        device: AudioDevice,
        block_seconds: int,
        temp_dir: Path,
        chunk_queue: "queue.Queue[Optional[Path]]",
        stop_event: threading.Event,
    ) -> None:
        self.device = device
        self.block_seconds = block_seconds
        self.temp_dir = temp_dir
        self.chunk_queue = chunk_queue
        self.stop_event = stop_event
        self.proc: Optional[subprocess.Popen[bytes]] = None
        self._thread: Optional[threading.Thread] = None
        self._enqueued: set[Path] = set()
        self.error: Optional[Exception] = None

    def _build_command(self) -> list[str]:
        pattern = str(self.temp_dir / "chunk_%05d.wav")
        system = platform.system()
        if system == "Darwin":
            input_args = ["-f", "avfoundation", "-i", f":{self.device.index}"]
        elif system == "Windows":
            input_args = ["-f", "dshow", "-i", f"audio={self.device.index}"]
        else:
            input_args = ["-f", "pulse", "-i", self.device.index]

        return [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostats",
            *input_args,
            "-ac",
            str(CHANNELS),
            "-ar",
            str(SAMPLE_RATE),
            "-c:a",
            "pcm_s16le",
            "-f",
            "segment",
            "-segment_time",
            str(self.block_seconds),
            "-reset_timestamps",
            "1",
            pattern,
        ]

    def start(self) -> None:
        cmd = self._build_command()
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()

    def _list_chunks(self) -> list[Path]:
        return sorted(self.temp_dir.glob("chunk_*.wav"))

    def _watch_loop(self) -> None:
        assert self.proc is not None
        try:
            while not self.stop_event.is_set():
                if self.proc.poll() is not None:
                    stderr_text = ""
                    if self.proc.stderr:
                        stderr_text = self.proc.stderr.read().decode("utf-8", errors="replace").strip()
                    if not self.stop_event.is_set():
                        self.error = RuntimeError(
                            f"ffmpeg encerrou inesperadamente (codigo {self.proc.returncode}): {stderr_text}"
                        )
                    break

                chunks = self._list_chunks()
                for finished in chunks[:-1]:
                    if finished not in self._enqueued:
                        self._enqueued.add(finished)
                        self.chunk_queue.put(finished)

                time.sleep(0.5)
        finally:
            self._stop_ffmpeg()
            for remaining in self._list_chunks():
                if remaining not in self._enqueued and remaining.stat().st_size > 4096:
                    self._enqueued.add(remaining)
                    self.chunk_queue.put(remaining)
            self.chunk_queue.put(None)

    def _stop_ffmpeg(self) -> None:
        if self.proc is None or self.proc.poll() is not None:
            return
        try:
            if self.proc.stdin:
                self.proc.stdin.write(b"q\n")
                self.proc.stdin.flush()
            self.proc.wait(timeout=5)
        except Exception:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=3)
            except Exception:
                self.proc.kill()

    def join(self, timeout: Optional[float] = None) -> None:
        if self._thread:
            self._thread.join(timeout=timeout)


class SoundDeviceContinuousRecorder:
    """Captura audio continuo via sounddevice sem perder frames entre blocos."""

    def __init__(
        self,
        device: AudioDevice,
        block_seconds: int,
        temp_dir: Path,
        chunk_queue: "queue.Queue[Optional[Path]]",
        stop_event: threading.Event,
    ) -> None:
        self.device = device
        self.block_seconds = block_seconds
        self.temp_dir = temp_dir
        self.chunk_queue = chunk_queue
        self.stop_event = stop_event
        self._thread: Optional[threading.Thread] = None
        self.error: Optional[Exception] = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._record_loop, daemon=True)
        self._thread.start()

    def _write_wav(self, chunk_idx: int, pcm_bytes: bytes) -> Path:
        wav_path = self.temp_dir / f"chunk_{chunk_idx:05d}.wav"
        write_pcm16_wav(wav_path, pcm_bytes)
        return wav_path

    def _record_loop(self) -> None:
        import sounddevice as sd

        audio_q: "queue.Queue[bytes]" = queue.Queue()
        bytes_per_second = SAMPLE_RATE * CHANNELS * 2
        target_bytes = self.block_seconds * bytes_per_second
        min_final_bytes = 2 * bytes_per_second
        buffer = bytearray()
        chunk_idx = 0

        def callback(indata: Any, frames: int, time_info: Any, status: Any) -> None:
            if status:
                print(f"[audio] aviso: {status}", file=sys.stderr)
            audio_q.put(bytes(indata))

        try:
            with sd.RawInputStream(
                samplerate=SAMPLE_RATE,
                channels=CHANNELS,
                dtype="int16",
                device=int(self.device.index),
                callback=callback,
            ):
                while not self.stop_event.is_set():
                    try:
                        data = audio_q.get(timeout=0.5)
                    except queue.Empty:
                        continue
                    buffer.extend(data)
                    if len(buffer) >= target_bytes:
                        slice_bytes = bytes(buffer[:target_bytes])
                        del buffer[:target_bytes]
                        wav_path = self._write_wav(chunk_idx, slice_bytes)
                        chunk_idx += 1
                        self.chunk_queue.put(wav_path)
        except Exception as exc:
            self.error = exc
        finally:
            while not audio_q.empty():
                try:
                    buffer.extend(audio_q.get_nowait())
                except queue.Empty:
                    break
            if len(buffer) >= min_final_bytes:
                wav_path = self._write_wav(chunk_idx, bytes(buffer))
                self.chunk_queue.put(wav_path)
            self.chunk_queue.put(None)

    def join(self, timeout: Optional[float] = None) -> None:
        if self._thread:
            self._thread.join(timeout=timeout)


def split_audio_file_into_chunks(audio_file: Path, block_seconds: int, temp_dir: Path) -> list[Path]:
    """Divide arquivo de audio/video existente em blocos WAV de 16kHz mono para teste/offline."""
    if not has_ffmpeg():
        raise RuntimeError("ffmpeg e obrigatorio para processar --audio-file.")
    pattern = str(temp_dir / "chunk_%05d.wav")
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(audio_file),
        "-vn",
        "-ac",
        str(CHANNELS),
        "-ar",
        str(SAMPLE_RATE),
        "-c:a",
        "pcm_s16le",
        "-f",
        "segment",
        "-segment_time",
        str(block_seconds),
        "-reset_timestamps",
        "1",
        pattern,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Erro ao fatiar audio com ffmpeg: {res.stderr.strip()}")
    return sorted(temp_dir.glob("chunk_*.wav"))


# ---------------------------------------------------------------------------
# Transcricao local (faster-whisper com fallback leve em CPU)
# ---------------------------------------------------------------------------


def detect_cuda_gpu() -> bool:
    try:
        import ctranslate2

        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


class LocalTranscriber:
    def __init__(self, requested_model: str = "auto", language: str = "pt", beam_size: int = 5) -> None:
        self.language = language
        self.beam_size = beam_size
        self.has_gpu = detect_cuda_gpu()
        self.device = "cuda" if self.has_gpu else "cpu"
        self.compute_type = "float16" if self.has_gpu else "int8"
        self.model_name = self._resolve_initial_model(requested_model)
        self.model: Any = None

    def _resolve_initial_model(self, requested_model: str) -> str:
        if requested_model != "auto":
            return requested_model
        return "medium" if self.has_gpu else "small"

    def load(self) -> None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "faster-whisper nao instalado no ambiente atual. "
                "Instale com: .venv/bin/pip install -r requirements.txt"
            ) from exc

        candidates = [self.model_name]
        if not self.has_gpu:
            for fallback in ("small", "base"):
                if fallback not in candidates:
                    candidates.append(fallback)

        last_err: Optional[Exception] = None
        cpu_threads = max(2, min(8, (os.cpu_count() or 4)))

        for candidate in candidates:
            try:
                print(
                    f"[whisper] Carregando modelo '{candidate}' "
                    f"(device={self.device}, compute_type={self.compute_type})..."
                )
                self.model = WhisperModel(
                    candidate,
                    device=self.device,
                    compute_type=self.compute_type,
                    cpu_threads=cpu_threads,
                )
                self.model_name = candidate
                print(f"[whisper] Modelo '{candidate}' pronto.")
                return
            except Exception as exc:
                last_err = exc
                print(
                    f"[whisper] Falha ao carregar '{candidate}' ({exc}). Tentando fallback leve...",
                    file=sys.stderr,
                )

        raise RuntimeError(f"Nao foi possivel inicializar faster-whisper: {last_err}")

    def transcribe_chunk(self, wav_path: Path) -> str:
        if self.model is None:
            self.load()
        segments, _info = self.model.transcribe(
            str(wav_path),
            language=self.language,
            beam_size=self.beam_size,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
            condition_on_previous_text=True,
        )
        parts = [seg.text.strip() for seg in segments if seg.text and seg.text.strip()]
        return re.sub(r"\s+", " ", " ".join(parts)).strip()


# ---------------------------------------------------------------------------
# Estruturacao de notas via LLM (Ollama, Gemini Free, Groq Free ou none)
# ---------------------------------------------------------------------------


def probe_ollama_models(ollama_url: str, timeout: int = 3) -> list[str]:
    url = f"{ollama_url.rstrip('/')}/api/tags"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        return [m.get("name", "") for m in payload.get("models", []) if m.get("name")]
    except Exception:
        return []


def call_ollama_chat(
    *,
    ollama_url: str,
    model: str,
    system_prompt: str,
    user_content: str,
    temperature: float = 0.2,
    timeout: int = 180,
) -> str:
    url = f"{ollama_url.rstrip('/')}/api/chat"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "stream": False,
        "options": {"temperature": temperature},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Erro HTTP {exc.code} no Ollama ({url}): {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Falha de conexao com Ollama ({url}): {exc.reason}") from exc

    content = (result.get("message", {}).get("content") or "").strip()
    if not content:
        raise RuntimeError("Ollama retornou resposta vazia.")
    return content


def get_valid_env_secret(var_name: str) -> Optional[str]:
    token = (os.getenv(var_name) or "").strip()
    if not token:
        return None
    lower = token.lower()
    if any(
        marker in lower
        for marker in ("seu_token", "sua_chave", "your_token", "your_key", "placeholder", "changeme")
    ):
        return None
    return token


def call_gemini_generate(
    *,
    api_key: str,
    model: str,
    system_prompt: str,
    user_content: str,
    temperature: float = 0.2,
    timeout: int = 120,
) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_content}]}],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": 4096},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Erro HTTP {exc.code} na Gemini API: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Falha de conexao com Gemini API: {exc.reason}") from exc

    candidates = result.get("candidates") or []
    if not candidates:
        raise RuntimeError("Gemini API retornou resposta sem candidates.")
    parts = candidates[0].get("content", {}).get("parts") or []
    content = "".join(p.get("text", "") for p in parts).strip()
    if not content:
        raise RuntimeError("Gemini API retornou texto vazio.")
    return content


def call_groq_chat(
    *,
    api_key: str,
    model: str,
    system_prompt: str,
    user_content: str,
    temperature: float = 0.2,
    timeout: int = 120,
) -> str:
    url = "https://api.groq.com/openai/v1/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "temperature": temperature,
        "max_tokens": 4096,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "obsidian-aula-auto/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Erro HTTP {exc.code} na Groq API: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Falha de conexao com Groq API: {exc.reason}") from exc

    choices = result.get("choices") or []
    if not choices:
        raise RuntimeError("Groq API retornou resposta sem choices.")
    content = (choices[0].get("message", {}).get("content") or "").strip()
    if not content:
        raise RuntimeError("Groq API retornou texto vazio.")
    return content


class NoteStructurer:
    def __init__(
        self,
        *,
        provider: str,
        llm_model: Optional[str],
        ollama_url: str,
        template_text: str,
        timeout: int = 120,
    ) -> None:
        self.template_text = template_text
        self.ollama_url = ollama_url
        self.timeout = timeout
        self.provider, self.model = self._resolve_provider(provider, llm_model)

    def _resolve_provider(
        self, requested: str, llm_model: Optional[str]
    ) -> tuple[str, Optional[str]]:
        gemini_key = get_valid_env_secret("GEMINI_API_KEY")
        groq_key = get_valid_env_secret("GROQ_API_KEY")
        req_norm = (requested or "auto").strip().lower()
        clean_model = (llm_model or "").strip() or None

        if req_norm == "none":
            return "none", None

        if req_norm == "ollama":
            installed = probe_ollama_models(self.ollama_url)
            if not installed and not clean_model:
                rec = recommended_ollama_model()
                raise RuntimeError(
                    f"Ollama nao respondeu em {self.ollama_url} ou nao possui modelos instalados. "
                    f"Inicie com 'brew services start ollama' e rode 'ollama pull {rec}'."
                )
            model = clean_model or (installed[0] if installed else recommended_ollama_model())
            return "ollama", model

        if req_norm == "gemini":
            if not gemini_key:
                raise RuntimeError(
                    "Provedor 'gemini' exige GEMINI_API_KEY definido no arquivo .env."
                )
            model = clean_model or os.getenv("GEMINI_DEFAULT_MODEL", "gemini-2.5-flash")
            return "gemini", model

        if req_norm == "groq":
            if not groq_key:
                raise RuntimeError(
                    "Provedor 'groq' exige GROQ_API_KEY definido no arquivo .env."
                )
            model = clean_model or os.getenv("GROQ_DEFAULT_MODEL", "llama-3.3-70b-versatile")
            return "groq", model

        # Modo auto: Ollama local -> Gemini free -> Groq free -> none
        installed = probe_ollama_models(self.ollama_url)
        if installed:
            preferred = clean_model or next(
                (m for m in installed if any(k in m.lower() for k in ("qwen", "llama", "gemma", "mistral"))),
                installed[0],
            )
            return "ollama", preferred

        if gemini_key:
            model = clean_model or os.getenv("GEMINI_DEFAULT_MODEL", "gemini-2.5-flash")
            return "gemini", model

        if groq_key:
            model = clean_model or os.getenv("GROQ_DEFAULT_MODEL", "llama-3.3-70b-versatile")
            return "groq", model

        return "none", None

    def generate_note(
        self,
        *,
        curso: str,
        modulo: str,
        aula: str,
        titulo: str,
        date_str: str,
        status: str,
        raw_wikilink: str,
        block_count: int,
        accumulated_transcript: str,
        latest_block_text: str,
        previous_note: Optional[str],
    ) -> str:
        if self.provider == "none":
            return render_skeleton_note(
                curso=curso,
                modulo=modulo,
                aula=aula,
                titulo=titulo,
                date_str=date_str,
                status=status,
                raw_wikilink=raw_wikilink,
                block_count=block_count,
                fallback_notice=(
                    "Modo somente transcricao ativo (llm_provider: none). "
                    f"Transcricao bruta salva continuamente em {raw_wikilink}."
                ),
            )

        raw_link_line = (
            f"> Transcrição bruta completa ({block_count} bloco(s) processado(s)): {raw_wikilink}"
        )

        if len(accumulated_transcript) > MAX_FULL_TRANSCRIPT_CHARS and previous_note:
            recent_window = accumulated_transcript[-10000:]
            transcript_section = (
                "Nota estruturada atual (consolide e atualize preservando os topicos relevantes):\n\n"
                f"{previous_note}\n\n"
                "---\n\n"
                "Trecho recente da transcricao (incluindo o ultimo bloco):\n\n"
                f"{recent_window}\n\n"
                "---\n\n"
                f"Ultimo bloco transcrito:\n\n{latest_block_text}"
            )
        else:
            transcript_section = (
                "Transcricao acumulada da aula ate o momento:\n\n"
                f"{accumulated_transcript}"
            )

        user_prompt = (
            "Metadados da aula:\n"
            f"- curso: {curso}\n"
            f"- modulo: {modulo}\n"
            f"- aula: {aula}\n"
            f"- titulo: {titulo}\n"
            f"- data: {date_str}\n"
            f"- status: {status}\n"
            f"- bloco de vinculo obrigatorio para a ultima secao: {raw_link_line}\n\n"
            "Template oficial do cofre (siga exatamente esta estrutura):\n"
            "```markdown\n"
            f"{self.template_text.strip()}\n"
            "```\n\n"
            f"{transcript_section}\n\n"
            "Gere a versao atualizada e limpa das anotacoes em Markdown PT-BR, "
            "sem travessoes (—), sem cliches e sem enrolacao."
        )

        if self.provider == "ollama":
            raw_md = call_ollama_chat(
                ollama_url=self.ollama_url,
                model=self.model or recommended_ollama_model(),
                system_prompt=SYSTEM_PROMPT_NOTES,
                user_content=user_prompt,
                temperature=0.2,
                timeout=max(self.timeout, 180),
            )
        elif self.provider == "gemini":
            api_key = get_valid_env_secret("GEMINI_API_KEY") or ""
            raw_md = call_gemini_generate(
                api_key=api_key,
                model=self.model or "gemini-2.5-flash",
                system_prompt=SYSTEM_PROMPT_NOTES,
                user_content=user_prompt,
                temperature=0.2,
                timeout=self.timeout,
            )
        elif self.provider == "groq":
            api_key = get_valid_env_secret("GROQ_API_KEY") or ""
            raw_md = call_groq_chat(
                api_key=api_key,
                model=self.model or "llama-3.3-70b-versatile",
                system_prompt=SYSTEM_PROMPT_NOTES,
                user_content=user_prompt,
                temperature=0.2,
                timeout=self.timeout,
            )
        else:
            raise ValueError(f"Provedor LLM desconhecido: {self.provider}")

        return enforce_note_structure(
            raw_md,
            curso=curso,
            modulo=modulo,
            aula=aula,
            titulo=titulo,
            date_str=date_str,
            status=status,
            raw_wikilink=raw_wikilink,
            block_count=block_count,
        )


# ---------------------------------------------------------------------------
# Persistencia da transcricao bruta, estado e controle de processos
# ---------------------------------------------------------------------------


def append_raw_transcript(
    *,
    raw_path: Path,
    curso: str,
    titulo: str,
    date_str: str,
    block_index: int,
    start_label: str,
    end_label: str,
    text: str,
) -> None:
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    if not raw_path.exists():
        header = (
            f"# Transcrição Bruta: {titulo}\n\n"
            f"- Curso: {curso}\n"
            f"- Data: {date_str}\n\n"
            "---\n\n"
        )
        raw_path.write_text(header, encoding="utf-8")

    entry = f"### Bloco {block_index:02d} ({start_label} - {end_label})\n\n{text}\n\n"
    with raw_path.open("a", encoding="utf-8") as fh:
        fh.write(entry)


def load_existing_transcript(raw_path: Path) -> tuple[str, int]:
    if not raw_path.is_file():
        return "", 0
    content = raw_path.read_text(encoding="utf-8")
    blocks = re.findall(r"^### Bloco (\d+)", content, flags=re.MULTILINE)
    count = int(blocks[-1]) if blocks else 0
    parts = content.split("\n---\n", 1)
    body = parts[1].strip() if len(parts) == 2 else content.strip()
    return body, count


def load_last_session() -> dict[str, Any]:
    try:
        if STATE_FILE.is_file():
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def save_last_session(
    *,
    curso: str,
    modulo: str,
    titulo: str,
    block_count: int,
    note_path: Path,
    paused: bool = False,
) -> None:
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        payload = {
            "curso": curso,
            "modulo": modulo,
            "titulo": titulo,
            "block_count": block_count,
            "note_path": str(note_path),
            "paused": paused,
            "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
        }
        STATE_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except Exception:
        pass


def update_note_frontmatter_status(note_path: Path, new_status: str) -> bool:
    if not note_path.is_file():
        return False
    content = note_path.read_text(encoding="utf-8")
    match = re.match(r"^(---\s*\n)(.*?)(\n---\s*\n)", content, flags=re.DOTALL)
    if not match:
        return False
    fm_body = match.group(2)
    if re.search(r"^status:\s*\S+", fm_body, flags=re.MULTILINE):
        new_fm_body = re.sub(
            r"^status:\s*\S+",
            f"status: {new_status}",
            fm_body,
            count=1,
            flags=re.MULTILINE,
        )
    else:
        new_fm_body = f"{fm_body}\nstatus: {new_status}"
    updated = f"{match.group(1)}{new_fm_body}{match.group(3)}{content[match.end():]}"
    atomic_write_text(note_path, updated)
    return True


def find_running_pids() -> list[int]:
    """Localiza PIDs de instancias anteriores de anotar_aula.py (exceto o processo atual)."""
    my_pid = os.getpid()
    pids: set[int] = set()
    try:
        if PID_FILE.is_file():
            raw = PID_FILE.read_text(encoding="utf-8").strip()
            if raw.isdigit():
                pid = int(raw)
                if pid != my_pid:
                    try:
                        os.kill(pid, 0)
                        pids.add(pid)
                    except OSError:
                        pass
    except Exception:
        pass

    if platform.system() != "Windows":
        try:
            script_match = str(Path(__file__).resolve())
            res = subprocess.run(
                ["pgrep", "-f", script_match],
                capture_output=True,
                text=True,
                check=False,
            )
            for line in res.stdout.splitlines():
                line = line.strip()
                if line.isdigit():
                    pid = int(line)
                    if pid != my_pid:
                        pids.add(pid)
        except Exception:
            pass
    return sorted(pids)


def _wait_pids_exit(pids: list[int], wait_seconds: int) -> list[int]:
    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        alive = []
        for pid in pids:
            try:
                os.kill(pid, 0)
                alive.append(pid)
            except OSError:
                pass
        if not alive:
            return []
        time.sleep(0.5)

    still_alive = []
    for pid in pids:
        try:
            os.kill(pid, 0)
            still_alive.append(pid)
        except OSError:
            pass
    return still_alive


def pause_running_sessions(wait_seconds: int = 45) -> int:
    """Suspende a captura de audio da aula atual mantendo a nota aberta (status: em-andamento)."""
    pids = find_running_pids()
    if not pids:
        state = load_last_session()
        if state.get("paused"):
            print(f"[pausar] A aula '{state.get('titulo', '')}' ja esta pausada (status: em-andamento).")
            if state.get("note_path"):
                print(f"[pausar] Nota: {state['note_path']}")
            print("[pausar] Digite 'play' para retomar de onde parou.")
            return 0
        print("Nenhuma gravacao do anotar_aula.py em andamento para pausar.")
        return 0

    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        PAUSE_FLAG_FILE.write_text("pause\n", encoding="utf-8")
    except OSError:
        pass

    for pid in pids:
        try:
            os.kill(pid, signal.SIGINT)
            print(f"[pausar] Pausando PID {pid} e salvando trecho parcial sem encerrar a aula...")
        except OSError:
            pass

    still_alive = _wait_pids_exit(pids, wait_seconds)
    try:
        if PAUSE_FLAG_FILE.exists():
            PAUSE_FLAG_FILE.unlink()
    except OSError:
        pass

    if still_alive:
        print(
            f"[pausar] Aviso: PID(s) {still_alive} ainda finalizando apos {wait_seconds}s.",
            file=sys.stderr,
        )
        return 1

    try:
        if PID_FILE.exists():
            PID_FILE.unlink()
    except OSError:
        pass

    state = load_last_session()
    note_path_str = str(state.get("note_path") or "").strip()
    if note_path_str:
        note_p = Path(note_path_str)
        update_note_frontmatter_status(note_p, "em-andamento")
        save_last_session(
            curso=str(state.get("curso") or ""),
            modulo=str(state.get("modulo") or ""),
            titulo=str(state.get("titulo") or ""),
            block_count=int(state.get("block_count") or 0),
            note_path=note_p,
            paused=True,
        )
        print("[pausar] Gravacao pausada com seguranca (status mantido: em-andamento).")
        print(f"[pausar] Nota aberta: {note_path_str}")
        print("[pausar] Digite 'play' para retomar exatamente de onde parou.")
    else:
        print("[pausar] Gravacao pausada com seguranca.")
    return 0


def stop_running_sessions(
    wait_seconds: int = 45,
    quiet: bool = False,
    finalize_paused: bool = True,
) -> int:
    """Envia SIGINT limpo para gravacoes em andamento e aguarda fechamento do ultimo bloco."""
    try:
        if PAUSE_FLAG_FILE.exists():
            PAUSE_FLAG_FILE.unlink()
    except OSError:
        pass

    pids = find_running_pids()
    if not pids:
        try:
            if PID_FILE.exists():
                PID_FILE.unlink()
        except OSError:
            pass

        state = load_last_session()
        if finalize_paused and state.get("paused"):
            note_path_str = str(state.get("note_path") or "").strip()
            if note_path_str:
                note_p = Path(note_path_str)
                update_note_frontmatter_status(note_p, "concluida")
                save_last_session(
                    curso=str(state.get("curso") or ""),
                    modulo=str(state.get("modulo") or ""),
                    titulo=str(state.get("titulo") or ""),
                    block_count=int(state.get("block_count") or 0),
                    note_path=note_p,
                    paused=False,
                )
                if not quiet:
                    print("[encerrar] Aula pausada encerrada e salva com sucesso (status: concluida).")
                    print(f"[encerrar] Nota: {note_path_str}")
                return 0

        if not quiet:
            print("Nenhuma gravacao do anotar_aula.py em andamento.")
        return 0

    for pid in pids:
        try:
            os.kill(pid, signal.SIGINT)
            if not quiet:
                print(f"[encerrar] SIGINT enviado para PID {pid}. Aguardando fechamento do ultimo bloco...")
        except OSError:
            pass

    still_alive = _wait_pids_exit(pids, wait_seconds)
    if still_alive:
        print(
            f"[encerrar] Aviso: PID(s) {still_alive} ainda finalizando apos {wait_seconds}s.",
            file=sys.stderr,
        )
        return 1

    try:
        if PID_FILE.exists():
            PID_FILE.unlink()
    except OSError:
        pass

    if not quiet:
        state = load_last_session()
        note_path_str = state.get("note_path")
        if note_path_str and Path(note_path_str).is_file():
            head = Path(note_path_str).read_text(encoding="utf-8")[:400]
            status_match = re.search(r"^status:\s*(\S+)", head, flags=re.MULTILINE)
            status_val = status_match.group(1) if status_match else "desconhecido"
            print(f"[encerrar] Gravacao encerrada e salva com sucesso (status: {status_val}).")
            print(f"[encerrar] Nota: {note_path_str}")
        else:
            print("[encerrar] Gravacao encerrada com sucesso.")
    return 0


def next_lesson_number(vault_dir: Path, courses_dir_name: str, curso: str, last_titulo: str) -> int:
    """Calcula o proximo numero de aula com base na pasta do curso e no ultimo titulo."""
    max_num = 0
    m = re.match(r"^(?:aula\s*-\s*)?(\d+)\b", last_titulo.strip(), flags=re.IGNORECASE)
    if m:
        max_num = max(max_num, int(m.group(1)))
    try:
        courses_dir = find_child_normalized(vault_dir, courses_dir_name)
        course_dir = find_child_normalized(courses_dir, sanitize_filename(curso))
        if course_dir.is_dir():
            for entry in course_dir.iterdir():
                if entry.suffix.lower() != ".md":
                    continue
                mm = re.match(r"^aula\s*-\s*(\d+)\b", normalize_nfc(entry.stem), flags=re.IGNORECASE)
                if mm:
                    max_num = max(max_num, int(mm.group(1)))
    except Exception:
        pass
    return max_num + 1


def resolve_play_spec(play_spec: str, vault_dir: Path, courses_dir_name: str) -> tuple[str, str, str]:
    """Resolve 'play', 'play <titulo>' ou 'play <curso> | <modulo> | <titulo>'."""
    state = load_last_session()
    last_curso = str(state.get("curso") or "Curso Geral").strip()
    last_modulo = str(state.get("modulo") or "").strip()
    last_titulo = str(state.get("titulo") or "").strip()
    last_blocks = int(state.get("block_count") or 0)
    last_paused = bool(state.get("paused"))

    spec = (play_spec or "").strip()
    if not spec:
        if last_titulo and (last_paused or last_blocks == 0):
            return last_curso, last_modulo, last_titulo
        nxt = next_lesson_number(vault_dir, courses_dir_name, last_curso, last_titulo)
        return last_curso, last_modulo, f"{nxt:02d} - Aula {nxt:02d}"

    parts = [p.strip() for p in spec.split("|")]
    if len(parts) >= 3:
        curso = parts[0] or last_curso
        modulo = parts[1]
        titulo = parts[2]
    elif len(parts) == 2:
        curso = parts[0] or last_curso
        modulo = ""
        titulo = parts[1]
    else:
        curso = last_curso
        modulo = last_modulo
        titulo = parts[0]

    if titulo and not re.match(r"^(?:aula\s*-\s*)?\d+\b", titulo, flags=re.IGNORECASE):
        nxt = next_lesson_number(
            vault_dir,
            courses_dir_name,
            curso,
            last_titulo if curso == last_curso else "",
        )
        titulo = f"{nxt:02d} - {titulo}"

    return curso, modulo, titulo


def resolve_auto_course_module(auto_spec: str) -> tuple[str, str]:
    state = load_last_session()
    last_curso = str(state.get("curso") or "Curso Geral").strip()
    last_modulo = str(state.get("modulo") or "").strip()
    spec = (auto_spec or "").strip()
    if not spec:
        return last_curso, last_modulo
    parts = [p.strip() for p in spec.split("|")]
    if len(parts) >= 2:
        return (parts[0] or last_curso), parts[1]
    curso = parts[0] or last_curso
    modulo = last_modulo if curso == last_curso else ""
    return curso, modulo


def format_elapsed(seconds: int) -> str:
    hours, rem = divmod(max(0, seconds), 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def measure_pcm16_rms_db(pcm_bytes: bytes) -> float:
    """Calcula RMS em dBFS de um buffer PCM 16-bit signed mono com custo minimo de CPU."""
    usable = len(pcm_bytes) - (len(pcm_bytes) % 2)
    if usable < 4:
        return -96.0
    try:
        import numpy as np

        arr = np.frombuffer(pcm_bytes[:usable], dtype="<i2")
        if arr.size == 0:
            return -96.0
        sub = arr[::4].astype(np.float64)
        rms = float(np.sqrt(np.mean(sub * sub)))
    except Exception:
        samples = array.array("h")
        samples.frombytes(pcm_bytes[:usable])
        if sys.byteorder == "big":
            samples.byteswap()
        sub_samples = samples[::4]
        if not sub_samples:
            return -96.0
        rms = math.sqrt(sum(s * s for s in sub_samples) / len(sub_samples))
    if rms <= 0.0:
        return -96.0
    return 20.0 * math.log10(rms / 32768.0)


def write_pcm16_wav(wav_path: Path, pcm_bytes: bytes) -> Path:
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm_bytes)
    return wav_path


class LivePCMReader:
    """Le frames PCM 16kHz mono continuos em baixo consumo de CPU (ffmpeg ou sounddevice)."""

    def __init__(
        self,
        device: AudioDevice,
        backend: str,
        frame_seconds: float,
        stop_event: threading.Event,
    ) -> None:
        self.device = device
        self.backend = backend
        self.frame_seconds = frame_seconds
        self.frame_bytes = int(SAMPLE_RATE * CHANNELS * 2 * frame_seconds)
        self.stop_event = stop_event
        self._proc: Optional[subprocess.Popen[bytes]] = None
        self._sd_stream: Any = None
        self._sd_queue: "queue.Queue[bytes]" = queue.Queue()
        self._sd_buf = bytearray()

    def _build_ffmpeg_cmd(self) -> list[str]:
        system = platform.system()
        if system == "Darwin":
            input_args = ["-f", "avfoundation", "-i", f":{self.device.index}"]
        elif system == "Windows":
            input_args = ["-f", "dshow", "-i", f"audio={self.device.index}"]
        else:
            input_args = ["-f", "pulse", "-i", self.device.index]
        return [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostats",
            *input_args,
            "-ac",
            str(CHANNELS),
            "-ar",
            str(SAMPLE_RATE),
            "-c:a",
            "pcm_s16le",
            "-f",
            "s16le",
            "pipe:1",
        ]

    def start(self) -> None:
        if self.backend == "ffmpeg":
            self._proc = subprocess.Popen(
                self._build_ffmpeg_cmd(),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            return

        import sounddevice as sd

        def callback(indata: Any, frames: int, time_info: Any, status: Any) -> None:
            if status:
                print(f"[audio] aviso: {status}", file=sys.stderr)
            self._sd_queue.put(bytes(indata))

        self._sd_stream = sd.RawInputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype="int16",
            device=int(self.device.index),
            callback=callback,
        )
        self._sd_stream.start()

    def read_frame(self) -> Optional[bytes]:
        if self.stop_event.is_set():
            return None

        if self.backend == "ffmpeg":
            assert self._proc is not None and self._proc.stdout is not None
            buf = bytearray()
            while len(buf) < self.frame_bytes and not self.stop_event.is_set():
                chunk = self._proc.stdout.read(self.frame_bytes - len(buf))
                if not chunk:
                    if not self.stop_event.is_set():
                        err = ""
                        if self._proc.stderr:
                            err = self._proc.stderr.read().decode("utf-8", errors="replace").strip()
                        raise RuntimeError(
                            f"ffmpeg encerrou durante monitoramento automatico: {err or 'EOF inesperado'}"
                        )
                    return None
                buf.extend(chunk)
            return bytes(buf) if len(buf) == self.frame_bytes else None

        while len(self._sd_buf) < self.frame_bytes and not self.stop_event.is_set():
            try:
                data = self._sd_queue.get(timeout=0.5)
                self._sd_buf.extend(data)
            except queue.Empty:
                continue
        if len(self._sd_buf) < self.frame_bytes:
            return None
        frame = bytes(self._sd_buf[: self.frame_bytes])
        del self._sd_buf[: self.frame_bytes]
        return frame

    def stop(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            try:
                if self._proc.stdin:
                    self._proc.stdin.write(b"q\n")
                    self._proc.stdin.flush()
                self._proc.wait(timeout=3)
            except Exception:
                try:
                    self._proc.terminate()
                    self._proc.wait(timeout=2)
                except Exception:
                    try:
                        self._proc.kill()
                    except Exception:
                        pass
        if self._sd_stream is not None:
            try:
                self._sd_stream.stop()
                self._sd_stream.close()
            except Exception:
                pass
            self._sd_stream = None


# ---------------------------------------------------------------------------
# macOS Multi-Output (CoreAudio via Swift), teste de audio e diagnostico
# ---------------------------------------------------------------------------


SWIFT_MULTI_OUTPUT_SCRIPT = r'''
import Foundation
import CoreAudio

let args = CommandLine.arguments
let preferredPrimary = args.count > 1 ? args[1] : ""
let targetName = args.count > 2 ? args[2] : "Aula Multi-Output (BlackHole)"
let targetUID = "com.obsidian-aula-auto.multi-output-blackhole"

func getCFStringProp(_ id: AudioObjectID, _ selector: AudioObjectPropertySelector) -> String {
    var addr = AudioObjectPropertyAddress(
        mSelector: selector,
        mScope: kAudioObjectPropertyScopeGlobal,
        mElement: kAudioObjectPropertyElementMain
    )
    var raw: Unmanaged<CFString>?
    var size = UInt32(MemoryLayout<Unmanaged<CFString>?>.size)
    let status = withUnsafeMutablePointer(to: &raw) { ptr in
        AudioObjectGetPropertyData(id, &addr, 0, nil, &size, ptr)
    }
    guard status == noErr, let cf = raw?.takeRetainedValue() else { return "" }
    return cf as String
}

func hasOutputChannels(_ id: AudioDeviceID) -> Bool {
    var addr = AudioObjectPropertyAddress(
        mSelector: kAudioDevicePropertyStreamConfiguration,
        mScope: kAudioDevicePropertyScopeOutput,
        mElement: kAudioObjectPropertyElementMain
    )
    var size: UInt32 = 0
    guard AudioObjectGetPropertyDataSize(id, &addr, 0, nil, &size) == noErr, size > 0 else {
        return false
    }
    let ptr = UnsafeMutableRawPointer.allocate(
        byteCount: Int(size),
        alignment: MemoryLayout<AudioBufferList>.alignment
    )
    defer { ptr.deallocate() }
    guard AudioObjectGetPropertyData(id, &addr, 0, nil, &size, ptr) == noErr else {
        return false
    }
    let bufferList = UnsafeMutableAudioBufferListPointer(
        ptr.assumingMemoryBound(to: AudioBufferList.self)
    )
    return bufferList.reduce(0) { $0 + Int($1.mNumberChannels) } > 0
}

func getDefaultOutputDevice() -> AudioDeviceID {
    var addr = AudioObjectPropertyAddress(
        mSelector: kAudioHardwarePropertyDefaultOutputDevice,
        mScope: kAudioObjectPropertyScopeGlobal,
        mElement: kAudioObjectPropertyElementMain
    )
    var id = AudioDeviceID(0)
    var size = UInt32(MemoryLayout<AudioDeviceID>.size)
    _ = AudioObjectGetPropertyData(AudioObjectID(kAudioObjectSystemObject), &addr, 0, nil, &size, &id)
    return id
}

func setDefaultDevice(_ id: AudioDeviceID, _ selector: AudioObjectPropertySelector) -> OSStatus {
    var addr = AudioObjectPropertyAddress(
        mSelector: selector,
        mScope: kAudioObjectPropertyScopeGlobal,
        mElement: kAudioObjectPropertyElementMain
    )
    var devID = id
    let size = UInt32(MemoryLayout<AudioDeviceID>.size)
    return AudioObjectSetPropertyData(AudioObjectID(kAudioObjectSystemObject), &addr, 0, nil, size, &devID)
}

var addr = AudioObjectPropertyAddress(
    mSelector: kAudioHardwarePropertyDevices,
    mScope: kAudioObjectPropertyScopeGlobal,
    mElement: kAudioObjectPropertyElementMain
)
var size: UInt32 = 0
AudioObjectGetPropertyDataSize(AudioObjectID(kAudioObjectSystemObject), &addr, 0, nil, &size)
let count = Int(size) / MemoryLayout<AudioDeviceID>.size
var ids = [AudioDeviceID](repeating: 0, count: count)
AudioObjectGetPropertyData(AudioObjectID(kAudioObjectSystemObject), &addr, 0, nil, &size, &ids)

struct DevInfo {
    let id: AudioDeviceID
    let name: String
    let uid: String
}

let outputs: [DevInfo] = ids.compactMap { id in
    guard hasOutputChannels(id) else { return nil }
    return DevInfo(
        id: id,
        name: getCFStringProp(id, kAudioObjectPropertyName),
        uid: getCFStringProp(id, kAudioDevicePropertyDeviceUID)
    )
}

guard let blackHole = outputs.first(where: { $0.name.lowercased().contains("blackhole") }) else {
    fputs("ERROR:BLACKHOLE_NOT_FOUND\n", stderr)
    exit(2)
}

var aggID: AudioDeviceID = 0
if let existing = outputs.first(where: { $0.uid == targetUID || $0.name == targetName }) {
    aggID = existing.id
    print("EXISTING:\(existing.name)|\(existing.uid)")
} else {
    let defaultOutID = getDefaultOutputDevice()
    let primary: DevInfo? = {
        if !preferredPrimary.isEmpty,
           let matched = outputs.first(where: {
               $0.name.lowercased().contains(preferredPrimary.lowercased()) &&
               !$0.name.lowercased().contains("blackhole")
           }) {
            return matched
        }
        if let defDev = outputs.first(where: {
            $0.id == defaultOutID && !$0.name.lowercased().contains("blackhole")
        }) {
            return defDev
        }
        return outputs.first(where: { !$0.name.lowercased().contains("blackhole") })
    }()

    guard let prim = primary else {
        fputs("ERROR:PRIMARY_OUTPUT_NOT_FOUND\n", stderr)
        exit(3)
    }

    let desc: [String: Any] = [
        kAudioAggregateDeviceNameKey: targetName,
        kAudioAggregateDeviceUIDKey: targetUID,
        kAudioAggregateDeviceIsStackedKey: 1,
        kAudioAggregateDeviceMasterSubDeviceKey: prim.uid,
        kAudioAggregateDeviceSubDeviceListKey: [
            [kAudioSubDeviceUIDKey: prim.uid, kAudioSubDeviceDriftCompensationKey: 0],
            [kAudioSubDeviceUIDKey: blackHole.uid, kAudioSubDeviceDriftCompensationKey: 1],
        ],
    ]

    let createStatus = AudioHardwareCreateAggregateDevice(desc as CFDictionary, &aggID)
    if createStatus != noErr {
        fputs("ERROR:CREATE_FAILED:\(createStatus)\n", stderr)
        exit(4)
    }
    print("CREATED:\(targetName)|\(prim.name) + \(blackHole.name)")
    Thread.sleep(forTimeInterval: 0.4)
}

let s1 = setDefaultDevice(aggID, kAudioHardwarePropertyDefaultOutputDevice)
let s2 = setDefaultDevice(aggID, kAudioHardwarePropertyDefaultSystemOutputDevice)
if s1 != noErr {
    fputs("ERROR:SET_DEFAULT_FAILED:\(s1)\n", stderr)
    exit(5)
}
print("DEFAULT_SET:\(targetName) (systemStatus=\(s2))")
'''


def setup_mac_multi_output(primary_output: str = "") -> int:
    if platform.system() != "Darwin":
        print("Erro: --setup-multi-output e exclusivo para macOS.", file=sys.stderr)
        return 1
    if not shutil.which("swift"):
        print("Aviso: Swift nao encontrado para criar Saida Multipla via CoreAudio.", file=sys.stderr)
        print("Abrindo 'Configuracao de Audio e MIDI' para criacao manual...", file=sys.stderr)
        subprocess.run(["open", "/System/Applications/Utilities/Audio MIDI Setup.app"], check=False)
        return 1

    proc = subprocess.run(
        ["swift", "-", primary_output, "Aula Multi-Output (BlackHole)"],
        input=SWIFT_MULTI_OUTPUT_SCRIPT,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 0:
        for line in proc.stdout.strip().splitlines():
            print(f"[audio-mac] {line}")
        return 0

    err = (proc.stderr or proc.stdout).strip()
    if "BLACKHOLE_NOT_FOUND" in err:
        print(
            "BlackHole 2ch ainda nao esta carregado no CoreAudio.\n"
            "Finalize a instalacao com:\n"
            "  brew install blackhole-2ch\n"
            "  sudo killall coreaudiod\n"
            "Depois rode novamente: .venv/bin/python scripts/anotar_aula.py --setup-multi-output",
            file=sys.stderr,
        )
    else:
        print(f"Nao foi possivel criar/definir a Saida Multipla automaticamente ({err}).", file=sys.stderr)
        print("Abrindo 'Configuracao de Audio e MIDI' para ajuste manual...", file=sys.stderr)
        subprocess.run(
            ["open", "/System/Applications/Utilities/Audio MIDI Setup.app"],
            check=False,
        )
    return 1


def generate_test_tone_wav(path: Path, duration: float = 0.8, freq: float = 440.0) -> None:
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    amplitude = 9000
    frames = bytearray()
    for i in range(n_samples):
        val = int(amplitude * math.sin(2.0 * math.pi * freq * i / sample_rate))
        frames.extend(struct.pack("<h", val))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))


def measure_wav_levels(wav_path: Path) -> tuple[float, float]:
    with wave.open(str(wav_path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    if len(raw) < 4:
        return -96.0, -96.0
    n = len(raw) // 2
    samples = struct.unpack(f"<{n}h", raw[: n * 2])
    peak = max(abs(s) for s in samples)
    rms = math.sqrt(sum(s * s for s in samples) / n)
    peak_db = 20.0 * math.log10(peak / 32768.0) if peak > 0 else -96.0
    rms_db = 20.0 * math.log10(rms / 32768.0) if rms > 0 else -96.0
    return peak_db, rms_db


def run_audio_capture_test(args: argparse.Namespace) -> int:
    try:
        backend = choose_audio_backend(args.backend)
        devices = list_audio_devices(backend)
        device = resolve_device(devices, args.device)
    except Exception as exc:
        print(f"Erro ao selecionar dispositivo para teste: {exc}", file=sys.stderr)
        return 1

    print(f"[teste-audio] Capturando 3s de [{device.index}] {device.name} ({backend})...")
    temp_dir = Path(tempfile.mkdtemp(prefix="obsidian_aula_test_"))
    captured_wav = temp_dir / "capture.wav"
    tone_wav = temp_dir / "tone.wav"
    try:
        system = platform.system()
        if system == "Darwin":
            input_args = ["-f", "avfoundation", "-i", f":{device.index}"]
        elif system == "Windows":
            input_args = ["-f", "dshow", "-i", f"audio={device.index}"]
        else:
            input_args = ["-f", "pulse", "-i", device.index]

        rec_cmd = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            *input_args,
            "-t",
            "3",
            "-ac",
            str(CHANNELS),
            "-ar",
            str(SAMPLE_RATE),
            "-c:a",
            "pcm_s16le",
            str(captured_wav),
        ]
        player_proc: Optional[subprocess.Popen[bytes]] = None
        if system == "Darwin" and shutil.which("afplay"):
            generate_test_tone_wav(tone_wav, duration=4.5, freq=440.0)
            player_proc = subprocess.Popen(["afplay", str(tone_wav)])
            time.sleep(0.4)

        rec_proc = subprocess.Popen(rec_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        _, stderr_bytes = rec_proc.communicate(timeout=15)
        if player_proc is not None:
            player_proc.terminate()
            try:
                player_proc.wait(timeout=2)
            except Exception:
                player_proc.kill()
        if rec_proc.returncode != 0 or not captured_wav.is_file():
            err = (stderr_bytes or b"").decode("utf-8", errors="replace").strip()
            print(f"[teste-audio] Falha na captura: {err}", file=sys.stderr)
            return 1

        peak_db, rms_db = measure_wav_levels(captured_wav)
        print(f"[teste-audio] Pico: {peak_db:.1f} dBFS | RMS: {rms_db:.1f} dBFS")
        if peak_db > -45.0:
            print(
                f"[teste-audio] OK: sinal de audio detectado em '{device.name}'"
                + (" (loopback interno ativo)." if device.is_loopback else ".")
            )
            return 0
        print(
            f"[teste-audio] ALERTA: captura quase silenciosa em '{device.name}'.\n"
            "Verifique:\n"
            "  1. Se a saida de som do macOS esta em 'Aula Multi-Output (BlackHole)'.\n"
            "  2. Se o Terminal tem permissao em Ajustes do Sistema > Privacidade e Seguranca > Microfone.",
            file=sys.stderr,
        )
        return 1
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def run_environment_check(args: argparse.Namespace, config: dict[str, Any], cfg_file: Path) -> int:
    print("=== Diagnostico do ambiente (Obsidian Aula Auto) ===")
    print(f"Python:         {sys.version.split()[0]} ({sys.executable})")
    ram_gb = get_mac_ram_gb()
    ram_txt = f" | RAM: {ram_gb} GB (Ollama recomendado: {recommended_ollama_model()})" if ram_gb else ""
    print(f"SO / Arq.:      {platform.system()} / {platform.machine()}{ram_txt}")
    print(f"config.json:    {'OK' if cfg_file.is_file() else 'AUSENTE (copie config.example.json)'} ({cfg_file})")
    print(f"ffmpeg:         {shutil.which('ffmpeg') or 'NAO encontrado (brew install ffmpeg)'}")

    try:
        import faster_whisper  # noqa: F401

        fw_status = f"instalado (CUDA GPU: {'sim' if detect_cuda_gpu() else 'nao, usara CPU int8'})"
    except ImportError:
        fw_status = "NAO instalado (.venv/bin/pip install -r requirements.txt)"
    print(f"faster-whisper: {fw_status}")

    ollama_models = probe_ollama_models(args.ollama_url)
    gemini_set = bool(get_valid_env_secret("GEMINI_API_KEY"))
    groq_set = bool(get_valid_env_secret("GROQ_API_KEY"))
    print(
        f"LLM configurado:{' '}{args.llm}"
        + (f" ({args.llm_model})" if args.llm_model else "")
    )
    print(
        f"Ollama ({args.ollama_url}): "
        + (f"ativo ({', '.join(ollama_models[:5])})" if ollama_models else "nao detectado")
    )
    print(f"Gemini API (GEMINI_API_KEY): {'configurado' if gemini_set else 'nao configurado'}")
    print(f"Groq API (GROQ_API_KEY):     {'configurado' if groq_set else 'nao configurado'}")

    courses_dir_name = str(config.get("courses_dir") or "Cursos & Anotacoes")
    template_name = str(config.get("template_name") or "Template - Aula.md")
    try:
        vault = detect_obsidian_vault(args.vault, config)
        courses = find_child_normalized(vault, courses_dir_name)
        tpl = find_child_normalized(courses, template_name)
        obs_tpl = vault / ".obsidian" / "templates.json"
        print(f"Cofre Obsidian: {vault}")
        print(f"Pasta cursos:   {courses}")
        print(f"Template aula:  {'OK' if tpl.is_file() else 'AUSENTE'} ({tpl})")
        print(f"templates.json: {'OK' if obs_tpl.is_file() else 'AUSENTE'}")
    except Exception as exc:
        print(f"Cofre Obsidian: ERRO ({exc})")

    try:
        backend = choose_audio_backend(args.backend)
        devices = list_audio_devices(backend)
        print_devices(devices, backend)
    except Exception as exc:
        print(f"Dispositivos de audio: ERRO ({exc})")

    return 0


# ---------------------------------------------------------------------------
# Modo Automatico (--auto)
# ---------------------------------------------------------------------------


def run_auto_mode(args: argparse.Namespace, config: dict[str, Any]) -> int:
    """Monitora BlackHole em standby e inicia/encerra aulas automaticamente por deteccao de audio."""
    stop_running_sessions(quiet=False, finalize_paused=False)

    curso_auto, modulo_auto = resolve_auto_course_module(args.auto or "")
    curso = (args.curso or curso_auto).strip()
    modulo = (args.modulo if args.modulo else modulo_auto).strip()
    courses_dir_name = str(config.get("courses_dir") or "Cursos & Anotacoes")
    template_name = str(config.get("template_name") or "Template - Aula.md")

    if not args.allow_custom_block and not (
        MIN_BLOCK_SECONDS <= args.block_seconds <= MAX_BLOCK_SECONDS
    ):
        print(
            f"Erro: --block-seconds deve estar entre {MIN_BLOCK_SECONDS} e {MAX_BLOCK_SECONDS} segundos "
            "(ou passe --allow-custom-block para testes).",
            file=sys.stderr,
        )
        return 1

    if importlib.util.find_spec("faster_whisper") is None:
        print(
            "Erro: faster-whisper nao instalado. Instale com: .venv/bin/pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    if platform.system() == "Darwin" and args.device and "blackhole" in args.device.lower():
        setup_mac_multi_output(primary_output=args.primary_output)

    try:
        vault_dir = detect_obsidian_vault(args.vault, config)
        courses_dir = find_child_normalized(vault_dir, courses_dir_name)
        courses_dir.mkdir(parents=True, exist_ok=True)
        template_path = find_child_normalized(courses_dir, template_name)
        template_text = load_template_text(template_path)
    except Exception as exc:
        print(f"Erro ao configurar caminhos no Obsidian: {exc}", file=sys.stderr)
        return 1

    try:
        structurer = NoteStructurer(
            provider=args.llm,
            llm_model=args.llm_model,
            ollama_url=args.ollama_url,
            template_text=template_text,
        )
    except Exception as exc:
        print(f"Erro ao configurar LLM: {exc}", file=sys.stderr)
        return 1

    try:
        backend = choose_audio_backend(args.backend)
        devices = list_audio_devices(backend)
        selected_device = resolve_device(devices, args.device)
    except Exception as exc:
        print(f"Erro ao selecionar dispositivo de audio: {exc}", file=sys.stderr)
        return 1

    transcriber = LocalTranscriber(
        requested_model=args.whisper_model,
        language=args.language,
        beam_size=args.beam_size,
    )

    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass

    silence_end = max(5.0, float(args.silence_end))
    threshold_db = float(args.silence_threshold_db)
    speech_trigger = max(1.0, float(args.speech_start_seconds))
    frame_sec = AUTO_FRAME_SECONDS
    bytes_per_sec = SAMPLE_RATE * CHANNELS * 2
    target_block_bytes = args.block_seconds * bytes_per_sec
    min_chunk_bytes = int(2.0 * bytes_per_sec)

    print("\n=== Modo Automatico de Anotacao de Aulas ===")
    print(f"Curso atual:    {curso}")
    if modulo:
        print(f"Modulo atual:   {modulo}")
    print(f"Cofre Obsidian: {vault_dir}")
    print(f"Dispositivo:    [{selected_device.index}] {selected_device.name} ({backend})")
    print(f"LLM:            {structurer.provider}" + (f" ({structurer.model})" if structurer.model else ""))
    print(f"Bloco de audio: {args.block_seconds}s")
    print(
        f"Deteccao:       fala >= {speech_trigger:.1f}s (limiar {threshold_db:.1f} dBFS) | "
        f"fim apos silencio >= {silence_end:.0f}s"
    )
    print(
        f"Standby ativo: monitorando [{selected_device.index}] {selected_device.name}. "
        "De play na aula quando quiser (Ctrl+C ou 'encerrar' para sair).\n"
    )

    temp_dir = Path(tempfile.mkdtemp(prefix="obsidian_aula_auto_"))
    work_queue: "queue.Queue[tuple[str, Optional[AutoLessonSession], Any]]" = queue.Queue()
    stop_event = threading.Event()
    reader = LivePCMReader(
        device=selected_device,
        backend=backend,
        frame_seconds=frame_sec,
        stop_event=stop_event,
    )
    ctrl_c_hits = 0

    def handle_signal(signum: int, frame: Any) -> None:
        nonlocal ctrl_c_hits
        ctrl_c_hits += 1
        if ctrl_c_hits == 1:
            print(
                "\n[auto] Encerrando modo automatico e finalizando pendentes... "
                "(Ctrl+C novamente para abortar imediato)",
                file=sys.stderr,
            )
            stop_event.set()
            reader.stop()
        else:
            print("\n[auto] Interrupcao forcada.", file=sys.stderr)
            raise KeyboardInterrupt

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    last_created_titulo = ""

    def worker_loop() -> None:
        nonlocal last_created_titulo
        while True:
            kind, session, payload = work_queue.get()
            if kind == "shutdown":
                break
            if kind == "chunk":
                assert session is not None
                wav_path: Path = payload
                try:
                    start_sec = session.block_count * args.block_seconds
                    end_sec = start_sec + args.block_seconds
                    start_label = format_elapsed(start_sec)
                    end_label = format_elapsed(end_sec)
                    print(
                        f"[auto][{session.titulo} | bloco {session.block_count + 1:02d}] "
                        f"Transcrevendo ({start_label} - {end_label})..."
                    )
                    t0 = time.monotonic()
                    block_text = transcriber.transcribe_chunk(wav_path)
                    elapsed_stt = time.monotonic() - t0
                    if not block_text:
                        print(
                            f"[auto][{session.titulo}] Silencio ou audio sem fala ({elapsed_stt:.1f}s). Pulando."
                        )
                        continue

                    session.block_count += 1
                    append_raw_transcript(
                        raw_path=session.paths.raw_path,
                        curso=session.curso,
                        titulo=session.titulo,
                        date_str=session.date_str,
                        block_index=session.block_count,
                        start_label=start_label,
                        end_label=end_label,
                        text=block_text,
                    )
                    snippet = f"[Bloco {session.block_count:02d} | {start_label}-{end_label}] {block_text}"
                    session.accumulated_transcript = (
                        f"{session.accumulated_transcript}\n\n{snippet}".strip()
                        if session.accumulated_transcript
                        else snippet
                    )
                    print(
                        f"[auto][{session.titulo} | bloco {session.block_count:02d}] "
                        f"Transcrito em {elapsed_stt:.1f}s ({len(block_text)} chars). Atualizando nota..."
                    )
                    try:
                        t1 = time.monotonic()
                        updated_note = structurer.generate_note(
                            curso=session.curso,
                            modulo=session.modulo,
                            aula=session.aula_label,
                            titulo=session.titulo,
                            date_str=session.date_str,
                            status="em-andamento",
                            raw_wikilink=session.paths.raw_wikilink,
                            block_count=session.block_count,
                            accumulated_transcript=session.accumulated_transcript,
                            latest_block_text=block_text,
                            previous_note=session.previous_note,
                        )
                        atomic_write_text(session.paths.note_path, updated_note)
                        session.previous_note = updated_note
                        save_last_session(
                            curso=session.curso,
                            modulo=session.modulo,
                            titulo=session.titulo,
                            block_count=session.block_count,
                            note_path=session.paths.note_path,
                            paused=False,
                        )
                        print(
                            f"[auto][{session.titulo} | bloco {session.block_count:02d}] "
                            f"Nota atualizada em {time.monotonic() - t1:.1f}s -> {session.paths.note_path.name}"
                        )
                    except Exception as llm_exc:
                        print(
                            f"[auto][{session.titulo} | bloco {session.block_count:02d}] "
                            f"Aviso: falha ao estruturar via LLM ({llm_exc}). Transcricao bruta preservada.",
                            file=sys.stderr,
                        )
                except Exception as exc:
                    print(f"[auto] Erro ao processar bloco de audio: {exc}", file=sys.stderr)
                finally:
                    try:
                        if wav_path.exists():
                            wav_path.unlink()
                    except OSError:
                        pass
            elif kind == "finish":
                assert session is not None
                is_paused = bool(payload)
                if session.block_count == 0:
                    try:
                        if session.paths.note_path.is_file():
                            session.paths.note_path.unlink()
                    except OSError:
                        pass
                    if session.prev_state_snapshot:
                        try:
                            STATE_FILE.write_text(
                                json.dumps(session.prev_state_snapshot, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8",
                            )
                        except OSError:
                            pass
                    if last_created_titulo == session.titulo:
                        last_created_titulo = ""
                    print(
                        f"[auto] Nenhuma fala transcrita em '{session.titulo}'; "
                        "rascunho vazio removido. Voltando para standby."
                    )
                    continue

                if is_paused:
                    update_note_frontmatter_status(session.paths.note_path, "em-andamento")
                    save_last_session(
                        curso=session.curso,
                        modulo=session.modulo,
                        titulo=session.titulo,
                        block_count=session.block_count,
                        note_path=session.paths.note_path,
                        paused=True,
                    )
                    print(
                        f"[auto] Aula '{session.titulo}' pausada ({session.block_count} bloco(s), status: em-andamento)."
                    )
                    print(f"[auto] Nota aberta: {session.paths.note_path}")
                else:
                    if session.previous_note:
                        final_note = enforce_note_structure(
                            session.previous_note,
                            curso=session.curso,
                            modulo=session.modulo,
                            aula=session.aula_label,
                            titulo=session.titulo,
                            date_str=session.date_str,
                            status="concluida",
                            raw_wikilink=session.paths.raw_wikilink,
                            block_count=session.block_count,
                        )
                        atomic_write_text(session.paths.note_path, final_note)
                    else:
                        update_note_frontmatter_status(session.paths.note_path, "concluida")
                    save_last_session(
                        curso=session.curso,
                        modulo=session.modulo,
                        titulo=session.titulo,
                        block_count=session.block_count,
                        note_path=session.paths.note_path,
                        paused=False,
                    )
                    print(
                        f"[auto] Aula '{session.titulo}' encerrada com sucesso "
                        f"({session.block_count} bloco(s), status: concluida)."
                    )
                    print(f"[auto] Nota Obsidian: {session.paths.note_path}")
                    if not stop_event.is_set():
                        print("[auto] Standby ativo: aguardando proximo video...\n")

    worker = threading.Thread(target=worker_loop, daemon=True)
    worker.start()

    chunk_counter = 0
    state = "STANDBY"
    pre_roll: "deque[bytes]" = deque(maxlen=2)
    trigger_buffer = bytearray()
    active_streak = 0.0
    quiet_gap = 0.0

    current_session: Optional[AutoLessonSession] = None
    lesson_buffer = bytearray()
    active_bytes_in_buffer = 0
    silence_streak = 0.0
    pause_logged = False

    def start_new_lesson() -> AutoLessonSession:
        nonlocal last_created_titulo
        prev_snapshot = load_last_session()
        prev_title = last_created_titulo
        if not prev_title and str(prev_snapshot.get("curso") or "").strip() == curso:
            prev_title = str(prev_snapshot.get("titulo") or "").strip()
        nxt = next_lesson_number(vault_dir, courses_dir_name, curso, prev_title)
        titulo = f"{nxt:02d} - Aula {nxt:02d}"
        last_created_titulo = titulo
        paths = resolve_lesson_paths(vault_dir, courses_dir_name, template_name, curso, titulo)
        paths.course_dir.mkdir(parents=True, exist_ok=True)
        paths.raw_dir.mkdir(parents=True, exist_ok=True)
        date_str = dt.date.today().isoformat()
        initial_note = render_skeleton_note(
            curso=curso,
            modulo=modulo,
            aula=titulo,
            titulo=titulo,
            date_str=date_str,
            status="em-andamento",
            raw_wikilink=paths.raw_wikilink,
            block_count=0,
        )
        atomic_write_text(paths.note_path, initial_note)
        save_last_session(
            curso=curso,
            modulo=modulo,
            titulo=titulo,
            block_count=0,
            note_path=paths.note_path,
            paused=False,
        )
        print(f"[auto] Fala continua detectada (>= {speech_trigger:.1f}s). Iniciando nova aula: {titulo}")
        print(f"[auto] Nota Obsidian: {paths.note_path}")
        return AutoLessonSession(
            curso=curso,
            modulo=modulo,
            titulo=titulo,
            aula_label=titulo,
            date_str=date_str,
            paths=paths,
            block_count=0,
            accumulated_transcript="",
            previous_note=initial_note,
            prev_state_snapshot=prev_snapshot,
        )

    def flush_buffer_to_worker(session: AutoLessonSession) -> None:
        nonlocal chunk_counter, active_bytes_in_buffer
        if active_bytes_in_buffer < min_chunk_bytes or len(lesson_buffer) < min_chunk_bytes:
            lesson_buffer.clear()
            active_bytes_in_buffer = 0
            return
        chunk_counter += 1
        wav_path = temp_dir / f"auto_chunk_{chunk_counter:05d}.wav"
        write_pcm16_wav(wav_path, bytes(lesson_buffer))
        lesson_buffer.clear()
        active_bytes_in_buffer = 0
        work_queue.put(("chunk", session, wav_path))

    try:
        reader.start()
        while not stop_event.is_set():
            frame = reader.read_frame()
            if frame is None:
                break
            rms_db = measure_pcm16_rms_db(frame)
            is_active = rms_db >= threshold_db

            if state == "STANDBY":
                if is_active:
                    if active_streak == 0.0:
                        trigger_buffer.clear()
                        for prev_f in pre_roll:
                            trigger_buffer.extend(prev_f)
                    trigger_buffer.extend(frame)
                    active_streak += frame_sec
                    quiet_gap = 0.0

                    if active_streak >= speech_trigger:
                        current_session = start_new_lesson()
                        lesson_buffer = bytearray(trigger_buffer)
                        active_bytes_in_buffer = len(trigger_buffer)
                        trigger_buffer.clear()
                        pre_roll.clear()
                        active_streak = 0.0
                        quiet_gap = 0.0
                        silence_streak = 0.0
                        pause_logged = False
                        state = "RECORDING"
                else:
                    if active_streak > 0.0:
                        quiet_gap += frame_sec
                        if quiet_gap <= 1.0:
                            trigger_buffer.extend(frame)
                        else:
                            active_streak = 0.0
                            quiet_gap = 0.0
                            trigger_buffer.clear()
                    pre_roll.append(frame)
            else:
                assert current_session is not None
                if is_active:
                    if pause_logged:
                        print(
                            f"[auto] Audio retomado apos pausa curta ({silence_streak:.0f}s). "
                            f"Continuando '{current_session.titulo}'."
                        )
                        pause_logged = False
                    silence_streak = 0.0
                    lesson_buffer.extend(frame)
                    active_bytes_in_buffer += len(frame)
                else:
                    silence_streak += frame_sec
                    if silence_streak <= AUTO_BRIDGE_SILENCE_SECONDS:
                        lesson_buffer.extend(frame)
                    elif not pause_logged and silence_streak >= min(10.0, silence_end / 2.0):
                        print(
                            f"[auto] Pausa detectada ({int(silence_streak)}s/{int(silence_end)}s). "
                            "Mantendo aula aberta sem transcrever silencio..."
                        )
                        pause_logged = True

                if len(lesson_buffer) >= target_block_bytes and active_bytes_in_buffer >= min_chunk_bytes:
                    flush_buffer_to_worker(current_session)

                if silence_streak >= silence_end:
                    print(
                        f"[auto] Silencio atingiu {int(silence_end)}s. "
                        f"Encerrando '{current_session.titulo}' e processando bloco final..."
                    )
                    flush_buffer_to_worker(current_session)
                    work_queue.put(("finish", current_session, False))
                    current_session = None
                    silence_streak = 0.0
                    pause_logged = False
                    pre_roll.clear()
                    trigger_buffer.clear()
                    active_streak = 0.0
                    quiet_gap = 0.0
                    state = "STANDBY"

        paused_shutdown = PAUSE_FLAG_FILE.exists()
        if paused_shutdown:
            try:
                PAUSE_FLAG_FILE.unlink()
            except OSError:
                pass
        if current_session is not None:
            flush_buffer_to_worker(current_session)
            work_queue.put(("finish", current_session, paused_shutdown))
            current_session = None
        work_queue.put(("shutdown", None, None))
        worker.join()
        print("[auto] Modo automatico encerrado com seguranca.")
        return 0
    except KeyboardInterrupt:
        print("\n[auto] Interrompido pelo usuario.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"[auto] Erro durante modo automatico: {exc}", file=sys.stderr)
        return 1
    finally:
        stop_event.set()
        reader.stop()
        work_queue.put(("shutdown", None, None))
        worker.join(timeout=15)
        shutil.rmtree(temp_dir, ignore_errors=True)
        try:
            if PID_FILE.is_file() and PID_FILE.read_text(encoding="utf-8").strip() == str(os.getpid()):
                PID_FILE.unlink()
        except OSError:
            pass


# ---------------------------------------------------------------------------
# CLI e modo manual (--play / --curso --titulo)
# ---------------------------------------------------------------------------


def parse_args(config: dict[str, Any]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Obsidian Aula Auto: captura audio interno de aulas, transcreve localmente "
            "com faster-whisper e atualiza anotacoes estruturadas no Obsidian."
        )
    )
    parser.add_argument("--config", default=None, help="Caminho alternativo para config.json.")
    parser.add_argument("--curso", help="Nome do curso (subpasta dentro da pasta de cursos).")
    parser.add_argument("--titulo", help="Titulo da aula (gera 'Aula - <Titulo>.md').")
    parser.add_argument("--modulo", default="", help="Modulo da aula (frontmatter YAML).")
    parser.add_argument("--aula", default="", help="Identificador/numero da aula (padrao: titulo).")
    parser.add_argument(
        "--device",
        default=str(config.get("audio_device") or "BlackHole"),
        help="Indice ou parte do nome do dispositivo de audio (padrao do config.json).",
    )
    parser.add_argument(
        "--backend",
        choices=("auto", "ffmpeg", "sounddevice"),
        default="auto",
        help="Backend de captura de audio (padrao: auto).",
    )
    parser.add_argument(
        "--block-seconds",
        type=int,
        default=int(config.get("block_seconds") or DEFAULT_BLOCK_SECONDS),
        help=f"Duracao de cada bloco em segundos ({MIN_BLOCK_SECONDS} a {MAX_BLOCK_SECONDS}).",
    )
    parser.add_argument(
        "--allow-custom-block",
        action="store_true",
        help="Permite duracao de bloco fora de 60-120s (util para testes rapidos).",
    )
    parser.add_argument(
        "--whisper-model",
        default=str(config.get("whisper_model") or "auto"),
        help="Modelo faster-whisper: auto, tiny, base, small, medium, large-v3.",
    )
    parser.add_argument(
        "--language",
        default=str(config.get("language") or "pt"),
        help="Idioma da transcricao (padrao: pt).",
    )
    parser.add_argument("--beam-size", type=int, default=5, help="Beam size do Whisper (padrao: 5).")
    parser.add_argument(
        "--llm",
        choices=("auto", "ollama", "gemini", "groq", "none"),
        default=str(config.get("llm_provider") or "ollama"),
        help="Provedor LLM: ollama, gemini, groq, none ou auto.",
    )
    parser.add_argument(
        "--llm-model",
        default=str(config.get("llm_model") or "") or None,
        help="Modelo LLM especifico (ex.: qwen2.5:7b, qwen2.5:3b, gemini-2.5-flash, llama-3.3-70b-versatile).",
    )
    parser.add_argument(
        "--ollama-url",
        default=os.getenv("OLLAMA_HOST") or str(config.get("ollama_url") or "http://localhost:11434"),
        help="URL base do servidor Ollama local.",
    )
    parser.add_argument(
        "--vault",
        default=None,
        help="Caminho manual do cofre Obsidian (sobrescreve vault_path do config.json).",
    )
    parser.add_argument(
        "--audio-file",
        default=None,
        help="Modo offline: processa um arquivo de audio/video existente em blocos.",
    )
    parser.add_argument(
        "--finish-status",
        default="concluida",
        choices=("em-andamento", "concluida", "revisao"),
        help="Status final no frontmatter YAML ao encerrar a sessao (padrao: concluida).",
    )
    parser.add_argument("--list-devices", action="store_true", help="Lista dispositivos de audio e encerra.")
    parser.add_argument("--check", action="store_true", help="Verifica ambiente, Obsidian, LLM e audio.")
    parser.add_argument(
        "--setup-multi-output",
        action="store_true",
        help="(macOS) Cria e ativa automaticamente 'Aula Multi-Output (BlackHole)' no CoreAudio.",
    )
    parser.add_argument(
        "--primary-output",
        default=str(config.get("primary_output") or ""),
        help="Saida principal a combinar com BlackHole 2ch (vazio = detecta saida atual do Mac).",
    )
    parser.add_argument(
        "--test-audio",
        action="store_true",
        help="Faz teste de captura de 3 segundos e mede o nivel de sinal (dBFS).",
    )
    parser.add_argument(
        "--auto",
        nargs="?",
        const="",
        default=None,
        help="Modo automatico em standby no BlackHole 2ch. Aceita opcionalmente '<curso>' ou '<curso> | <modulo>'.",
    )
    parser.add_argument(
        "--silence-end",
        type=float,
        default=float(config.get("silence_end_seconds") or DEFAULT_SILENCE_END_SECONDS),
        help="Segundos de silencio para encerrar a aula no modo --auto (padrao: 45s).",
    )
    parser.add_argument(
        "--silence-threshold-db",
        type=float,
        default=float(config.get("silence_threshold_db") or DEFAULT_SILENCE_THRESHOLD_DB),
        help="Limiar RMS em dBFS para detectar fala no modo --auto (padrao: -45.0 dBFS).",
    )
    parser.add_argument(
        "--speech-start-seconds",
        type=float,
        default=float(config.get("speech_start_seconds") or DEFAULT_SPEECH_START_SECONDS),
        help="Segundos de audio continuo para iniciar aula no --auto (padrao: 3.0s).",
    )
    parser.add_argument(
        "--play",
        nargs="?",
        const="",
        default=None,
        help="Atalho rapido manual: inicia nova aula ou retoma aula pausada.",
    )
    parser.add_argument(
        "--pause",
        action="store_true",
        help="Suspende a captura da aula atual mantendo status em-andamento.",
    )
    parser.add_argument(
        "--stop",
        action="store_true",
        help="Encerra gravacao ou standby salvando ultimo bloco e marcando concluida.",
    )
    return parser.parse_args()


def main() -> int:
    load_env_file()
    # Permite --config antes de montar defaults do argparse
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--config", default=None)
    pre_args, _ = pre.parse_known_args()
    config, cfg_file = load_app_config(pre_args.config)
    args = parse_args(config)

    courses_dir_name = str(config.get("courses_dir") or "Cursos & Anotacoes")
    template_name = str(config.get("template_name") or "Template - Aula.md")

    if args.pause:
        return pause_running_sessions()

    if args.stop:
        return stop_running_sessions()

    if args.setup_multi_output:
        return setup_mac_multi_output(primary_output=args.primary_output)

    if args.test_audio:
        return run_audio_capture_test(args)

    if args.check:
        return run_environment_check(args, config, cfg_file)

    if args.list_devices:
        try:
            backend = choose_audio_backend(args.backend)
            devices = list_audio_devices(backend)
            print_devices(devices, backend)
            return 0
        except Exception as exc:
            print(f"Erro ao listar dispositivos: {exc}", file=sys.stderr)
            return 1

    if args.auto is not None:
        return run_auto_mode(args, config)

    if args.play is not None:
        has_explicit_spec = bool((args.play or "").strip())
        stop_running_sessions(quiet=False, finalize_paused=has_explicit_spec)
        try:
            vault_dir_tmp = detect_obsidian_vault(args.vault, config)
            curso_p, modulo_p, titulo_p = resolve_play_spec(args.play, vault_dir_tmp, courses_dir_name)
        except Exception as exc:
            print(f"Erro ao resolver atalho --play: {exc}", file=sys.stderr)
            return 1
        args.curso = args.curso or curso_p
        args.modulo = args.modulo or modulo_p
        args.titulo = args.titulo or titulo_p
        if platform.system() == "Darwin" and args.device and "blackhole" in args.device.lower():
            setup_mac_multi_output(primary_output=args.primary_output)
        args.finish_status = "concluida"

    if not args.curso or not args.titulo:
        print(
            "Erro: informe --auto, --play ou --curso e --titulo "
            "(use --check para diagnostico).",
            file=sys.stderr,
        )
        return 1

    if not args.allow_custom_block and not (
        MIN_BLOCK_SECONDS <= args.block_seconds <= MAX_BLOCK_SECONDS
    ):
        print(
            f"Erro: --block-seconds deve estar entre {MIN_BLOCK_SECONDS} e {MAX_BLOCK_SECONDS} segundos "
            "(ou passe --allow-custom-block para testes).",
            file=sys.stderr,
        )
        return 1

    try:
        vault_dir = detect_obsidian_vault(args.vault, config)
        paths = resolve_lesson_paths(
            vault_dir,
            courses_dir_name,
            template_name,
            args.curso,
            args.titulo,
        )
        template_text = load_template_text(paths.template_path)
    except Exception as exc:
        print(f"Erro ao configurar caminhos no Obsidian: {exc}", file=sys.stderr)
        return 1

    date_str = dt.date.today().isoformat()
    aula_label = args.aula.strip() or args.titulo.strip()

    try:
        structurer = NoteStructurer(
            provider=args.llm,
            llm_model=args.llm_model,
            ollama_url=args.ollama_url,
            template_text=template_text,
        )
    except Exception as exc:
        print(f"Erro ao configurar LLM: {exc}", file=sys.stderr)
        return 1

    transcriber = LocalTranscriber(
        requested_model=args.whisper_model,
        language=args.language,
        beam_size=args.beam_size,
    )

    selected_device: Optional[AudioDevice] = None
    backend = ""
    if not args.audio_file:
        try:
            backend = choose_audio_backend(args.backend)
            devices = list_audio_devices(backend)
            selected_device = resolve_device(devices, args.device)
        except Exception as exc:
            print(f"Erro ao selecionar dispositivo de audio: {exc}", file=sys.stderr)
            return 1

    try:
        transcriber.load()
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    paths.course_dir.mkdir(parents=True, exist_ok=True)
    paths.raw_dir.mkdir(parents=True, exist_ok=True)

    accumulated_transcript, block_count = load_existing_transcript(paths.raw_path)
    previous_note: Optional[str] = (
        paths.note_path.read_text(encoding="utf-8") if paths.note_path.is_file() else None
    )

    if not paths.note_path.exists():
        initial_note = render_skeleton_note(
            curso=args.curso.strip(),
            modulo=args.modulo.strip(),
            aula=aula_label,
            titulo=args.titulo.strip(),
            date_str=date_str,
            status="em-andamento",
            raw_wikilink=paths.raw_wikilink,
            block_count=block_count,
        )
        atomic_write_text(paths.note_path, initial_note)
        previous_note = initial_note

    save_last_session(
        curso=args.curso.strip(),
        modulo=args.modulo.strip(),
        titulo=args.titulo.strip(),
        block_count=block_count,
        note_path=paths.note_path,
        paused=False,
    )
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass

    print("\n=== Sessao de Anotacao de Aula ===")
    print(f"Curso:          {args.curso}")
    print(f"Aula:           {args.titulo}")
    print(f"Nota Obsidian:  {paths.note_path}")
    print(f"Transcricao:    {paths.raw_path}")
    print(f"Whisper:        {transcriber.model_name} ({transcriber.device}/{transcriber.compute_type})")
    print(f"LLM:            {structurer.provider}" + (f" ({structurer.model})" if structurer.model else ""))
    print(f"Bloco de audio: {args.block_seconds}s")
    if selected_device:
        print(f"Dispositivo:    [{selected_device.index}] {selected_device.name} ({backend})")
        print("Gravando continuamente... Pressione Ctrl+C para finalizar com seguranca.\n")
    else:
        print(f"Arquivo fonte:  {args.audio_file}\n")

    temp_dir = Path(tempfile.mkdtemp(prefix="obsidian_aula_"))
    chunk_queue: "queue.Queue[Optional[Path]]" = queue.Queue()
    stop_event = threading.Event()
    ctrl_c_hits = 0

    def handle_signal(signum: int, frame: Any) -> None:
        nonlocal ctrl_c_hits
        ctrl_c_hits += 1
        if ctrl_c_hits == 1:
            print(
                "\n[sessao] Encerrando captura e processando o bloco final... "
                "(Ctrl+C novamente para abortar imediato)",
                file=sys.stderr,
            )
            stop_event.set()
        else:
            print("\n[sessao] Interrupcao forcada.", file=sys.stderr)
            raise KeyboardInterrupt

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    recorder: Any = None
    try:
        if args.audio_file:
            audio_src = Path(args.audio_file).expanduser()
            if not audio_src.is_file():
                raise FileNotFoundError(f"Arquivo de audio nao encontrado: {audio_src}")
            for chunk in split_audio_file_into_chunks(audio_src, args.block_seconds, temp_dir):
                chunk_queue.put(chunk)
            chunk_queue.put(None)
        else:
            assert selected_device is not None
            if backend == "ffmpeg":
                recorder = FFmpegContinuousRecorder(
                    device=selected_device,
                    block_seconds=args.block_seconds,
                    temp_dir=temp_dir,
                    chunk_queue=chunk_queue,
                    stop_event=stop_event,
                )
            else:
                recorder = SoundDeviceContinuousRecorder(
                    device=selected_device,
                    block_seconds=args.block_seconds,
                    temp_dir=temp_dir,
                    chunk_queue=chunk_queue,
                    stop_event=stop_event,
                )
            recorder.start()

        while True:
            try:
                chunk_path = chunk_queue.get(timeout=0.5)
            except queue.Empty:
                if recorder is not None and recorder.error is not None:
                    raise recorder.error
                continue

            if chunk_path is None:
                break

            try:
                start_sec = block_count * args.block_seconds
                end_sec = start_sec + args.block_seconds
                start_label = format_elapsed(start_sec)
                end_label = format_elapsed(end_sec)

                print(f"[bloco {block_count + 1:02d}] Transcrevendo ({start_label} - {end_label})...")
                t0 = time.monotonic()
                block_text = transcriber.transcribe_chunk(chunk_path)
                elapsed_stt = time.monotonic() - t0

                if not block_text:
                    print(
                        f"[bloco {block_count + 1:02d}] Silencio detectado ({elapsed_stt:.1f}s). Pulando atualizacao."
                    )
                    continue

                block_count += 1
                append_raw_transcript(
                    raw_path=paths.raw_path,
                    curso=args.curso.strip(),
                    titulo=args.titulo.strip(),
                    date_str=date_str,
                    block_index=block_count,
                    start_label=start_label,
                    end_label=end_label,
                    text=block_text,
                )

                snippet = f"[Bloco {block_count:02d} | {start_label}-{end_label}] {block_text}"
                accumulated_transcript = (
                    f"{accumulated_transcript}\n\n{snippet}".strip()
                    if accumulated_transcript
                    else snippet
                )
                print(
                    f"[bloco {block_count:02d}] Transcrito em {elapsed_stt:.1f}s "
                    f"({len(block_text)} chars). Atualizando nota..."
                )

                try:
                    t1 = time.monotonic()
                    updated_note = structurer.generate_note(
                        curso=args.curso.strip(),
                        modulo=args.modulo.strip(),
                        aula=aula_label,
                        titulo=args.titulo.strip(),
                        date_str=date_str,
                        status="em-andamento",
                        raw_wikilink=paths.raw_wikilink,
                        block_count=block_count,
                        accumulated_transcript=accumulated_transcript,
                        latest_block_text=block_text,
                        previous_note=previous_note,
                    )
                    atomic_write_text(paths.note_path, updated_note)
                    previous_note = updated_note
                    save_last_session(
                        curso=args.curso.strip(),
                        modulo=args.modulo.strip(),
                        titulo=args.titulo.strip(),
                        block_count=block_count,
                        note_path=paths.note_path,
                    )
                    print(
                        f"[bloco {block_count:02d}] Nota atualizada em {time.monotonic() - t1:.1f}s "
                        f"-> {paths.note_path.name}"
                    )
                except Exception as llm_exc:
                    print(
                        f"[bloco {block_count:02d}] Aviso: falha ao estruturar via LLM ({llm_exc}). "
                        "A transcricao bruta foi preservada em _transcricoes/.",
                        file=sys.stderr,
                    )
            finally:
                try:
                    if chunk_path.exists():
                        chunk_path.unlink()
                except OSError:
                    pass

        if recorder is not None:
            recorder.join(timeout=10)
            if recorder.error is not None:
                raise recorder.error

        paused_shutdown = PAUSE_FLAG_FILE.exists()
        if paused_shutdown:
            try:
                PAUSE_FLAG_FILE.unlink()
            except OSError:
                pass
            if previous_note:
                update_note_frontmatter_status(paths.note_path, "em-andamento")
            save_last_session(
                curso=args.curso.strip(),
                modulo=args.modulo.strip(),
                titulo=args.titulo.strip(),
                block_count=block_count,
                note_path=paths.note_path,
                paused=True,
            )
            print(f"\nSessao pausada com seguranca (status: em-andamento). {block_count} bloco(s) registrado(s).")
            print(f"Nota aberta: {paths.note_path}")
            print(f"Transcricao bruta: {paths.raw_path}")
            return 0

        if previous_note and args.finish_status != "em-andamento":
            final_note = enforce_note_structure(
                previous_note,
                curso=args.curso.strip(),
                modulo=args.modulo.strip(),
                aula=aula_label,
                titulo=args.titulo.strip(),
                date_str=date_str,
                status=args.finish_status,
                raw_wikilink=paths.raw_wikilink,
                block_count=block_count,
            )
            atomic_write_text(paths.note_path, final_note)

        save_last_session(
            curso=args.curso.strip(),
            modulo=args.modulo.strip(),
            titulo=args.titulo.strip(),
            block_count=block_count,
            note_path=paths.note_path,
            paused=False,
        )

        print(f"\nSessao finalizada com sucesso. {block_count} bloco(s) registrado(s).")
        print(f"Nota: {paths.note_path}")
        print(f"Transcricao bruta: {paths.raw_path}")
        return 0

    except KeyboardInterrupt:
        print("\nSessao interrompida pelo usuario.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"Erro durante a sessao: {exc}", file=sys.stderr)
        return 1
    finally:
        stop_event.set()
        if recorder is not None:
            recorder.join(timeout=5)
        shutil.rmtree(temp_dir, ignore_errors=True)
        try:
            if PID_FILE.is_file() and PID_FILE.read_text(encoding="utf-8").strip() == str(os.getpid()):
                PID_FILE.unlink()
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
