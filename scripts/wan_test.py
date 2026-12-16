#!/usr/bin/env python3
"""Cliente CLI Free-First para Wan 2.2 Animate via HuggingFace ZeroGPU.

Usa o Space publico `alexnasa/Wan2.2-Animate-ZEROGPU` via gradio_client para
transferir movimento/expressoes de um video de referencia para uma imagem-alvo
(ex.: troca de roupa e cenario via modo 'Pose Retarget'), com suporte a corte
em blocos sincronizados + concatenacao sem perder sincronia com o audio original.

Exemplo:
  .venv/bin/python scripts/wan_test.py --mode animate \
    --video input.mp4 --image ref.jpg --output out.mp4
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any, Optional

import requests

DEFAULT_SPACE = "alexnasa/Wan2.2-Animate-ZEROGPU"
DEFAULT_SPACE_HOST = "https://alexnasa-wan2-2-animate-zerogpu.hf.space"


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Comando falhou ({' '.join(cmd[:4])}): {res.stderr.strip()}")
    return res


def probe_duration(video_path: Path) -> float:
    res = run_cmd(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ]
    )
    return float(res.stdout.strip())


def normalize_video_orientation(src: Path, dst: Path, fps: int = 30) -> None:
    """Re-codifica aplicando rotacao dos metadados nos pixels reais (evita video deitado no Gradio)."""
    run_cmd(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(src),
            "-vf",
            "scale=trunc(iw/2)*2:trunc(ih/2)*2",
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(dst),
        ]
    )


def slice_video_blocks(src: Path, out_dir: Path, num_blocks: int, total_dur: float) -> list[tuple[Path, float]]:
    block_dur = total_dur / num_blocks
    blocks: list[tuple[Path, float]] = []
    for idx in range(num_blocks):
        start = idx * block_dur
        dur = (total_dur - start) if idx == num_blocks - 1 else block_dur
        out_path = out_dir / f"block_{idx + 1:02d}.mp4"
        run_cmd(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                f"{start:.4f}",
                "-i",
                str(src),
                "-t",
                f"{dur:.4f}",
                "-c:v",
                "libx264",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-an",
                str(out_path),
            ]
        )
        blocks.append((out_path, dur))
    return blocks


def resolve_space_host(space: str) -> str:
    if space.startswith("http://") or space.startswith("https://"):
        return space.rstrip("/")
    if space == DEFAULT_SPACE:
        return DEFAULT_SPACE_HOST
    resp = requests.get(f"https://huggingface.co/api/spaces/{space}", timeout=15)
    resp.raise_for_status()
    host = resp.json().get("host")
    if not host:
        raise RuntimeError(f"Space '{space}' sem host ativo.")
    return str(host).rstrip("/")


def gradio5_upload(host: str, file_path: Path, headers: dict[str, str]) -> dict[str, Any]:
    url = f"{host}/gradio_api/upload"
    with file_path.open("rb") as fh:
        resp = requests.post(
            url,
            files={"files": (file_path.name, fh)},
            headers=headers,
            timeout=120,
        )
    resp.raise_for_status()
    uploaded = resp.json()
    if not isinstance(uploaded, list) or not uploaded:
        raise RuntimeError(f"Upload Gradio falhou para {file_path.name}: {uploaded!r}")
    remote_path = uploaded[0]
    return {
        "path": remote_path,
        "orig_name": file_path.name,
        "meta": {"_type": "gradio.FileData"},
    }


def extract_video_url_from_gradio(host: str, result: Any) -> str:
    """Extrai a URL do video principal retornado por /gradio_api/call/animate_scene."""
    first = result[0] if isinstance(result, (list, tuple)) and result else result
    if isinstance(first, dict):
        vid = first.get("video") or first
        if isinstance(vid, dict):
            if vid.get("url"):
                return str(vid["url"])
            if vid.get("path"):
                return f"{host}/gradio_api/file={vid['path']}"
        if isinstance(vid, str) and vid:
            return vid if vid.startswith("http") else f"{host}/gradio_api/file={vid}"
    if isinstance(first, str) and first:
        return first if first.startswith("http") else f"{host}/gradio_api/file={first}"
    raise RuntimeError(f"Nao foi possivel extrair URL de video da resposta Gradio: {result!r}")


def find_animate_fn_index(host: str, headers: dict[str, str]) -> int:
    cfg = requests.get(f"{host}/config", headers=headers, timeout=20).json()
    for idx, dep in enumerate(cfg.get("dependencies", [])):
        if dep.get("api_name") == "animate_scene":
            return idx
    raise RuntimeError(f"Endpoint 'animate_scene' nao encontrado em {host}/config.")


def call_wan_animate(
    *,
    host: str,
    hf_token: Optional[str],
    video_path: Path,
    image_path: Path,
    max_duration_s: int,
    rc_mode: str,
    resolution: str,
    dest_path: Path,
    fn_index: Optional[int] = None,
) -> Path:
    headers: dict[str, str] = {}
    if hf_token:
        headers["Authorization"] = f"Bearer {hf_token}"

    if fn_index is None:
        fn_index = find_animate_fn_index(host, headers)

    max_dur = max(2, min(20, int(max_duration_s)))
    print(
        f"[wan2.2] Upload {video_path.name} + {image_path.name} "
        f"(max_duration_s={max_dur}, mode='{rc_mode}', res='{resolution}')..."
    )
    vid_filedata = gradio5_upload(host, video_path, headers)
    img_filedata = gradio5_upload(host, image_path, headers)

    session_hash = uuid.uuid4().hex[:12]
    join_payload = {
        "data": [
            vid_filedata,
            max_dur,
            img_filedata,
            rc_mode,
            resolution,
            None,  # prompt_state opcional
        ],
        "fn_index": fn_index,
        "session_hash": session_hash,
    }
    join_resp = requests.post(
        f"{host}/gradio_api/queue/join",
        json=join_payload,
        headers=headers,
        timeout=60,
    )
    join_resp.raise_for_status()
    event_id = join_resp.json().get("event_id")
    print(f"[wan2.2] Na fila ZeroGPU (event_id={event_id}, fn_index={fn_index}). Aguardando...")

    completed_data: Any = None
    last_log = ""
    with requests.get(
        f"{host}/gradio_api/queue/data?session_hash={session_hash}",
        headers=headers,
        stream=True,
        timeout=600,
    ) as sse_resp:
        sse_resp.raise_for_status()
        for raw_line in sse_resp.iter_lines(decode_unicode=True):
            if not raw_line or not raw_line.startswith("data:"):
                continue
            try:
                evt = json.loads(raw_line.split(":", 1)[1].strip())
            except Exception:
                continue
            msg = evt.get("msg")
            if msg == "estimation":
                rank = evt.get("rank")
                qsize = evt.get("queue_size")
                eta = evt.get("rank_eta")
                eta_str = f"{eta:.0f}s" if isinstance(eta, (int, float)) else "?"
                line = f"[wan2.2] Fila: posicao {rank}/{qsize} (ETA ~{eta_str})"
                if line != last_log:
                    print(line)
                    last_log = line
            elif msg == "log":
                log_txt = f"{evt.get('title') or 'log'}: {evt.get('log')}"
                if log_txt != last_log:
                    print(f"[wan2.2] {log_txt}")
                    last_log = log_txt
            elif msg == "progress":
                prog = evt.get("progress_data") or []
                if prog:
                    p0 = prog[0]
                    desc = p0.get("desc") or ""
                    idx_p = p0.get("index")
                    len_p = p0.get("length")
                    if desc or idx_p is not None:
                        line = f"[wan2.2] Progresso: {desc} {idx_p}/{len_p}"
                        if line != last_log:
                            print(line)
                            last_log = line
            elif msg == "process_completed":
                if not evt.get("success", False):
                    out = evt.get("output") or {}
                    err_msg = out.get("error") or evt.get("title") or json.dumps(evt, ensure_ascii=False)
                    raise RuntimeError(f"ZeroGPU retornou erro: {err_msg}")
                completed_data = (evt.get("output") or {}).get("data")
                break
            elif msg == "unexpected_error":
                raise RuntimeError(f"Erro inesperado na fila Gradio: {evt.get('message') or evt}")

    if completed_data is None:
        raise RuntimeError("Conexao SSE encerrada antes de 'process_completed'.")

    video_url = extract_video_url_from_gradio(host, completed_data)
    print(f"[wan2.2] Baixando resultado: {video_url}")
    with requests.get(video_url, headers=headers, stream=True, timeout=180) as dl:
        dl.raise_for_status()
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        with dest_path.open("wb") as out_fh:
            for chunk in dl.iter_content(chunk_size=1024 * 256):
                if chunk:
                    out_fh.write(chunk)
    return dest_path


def sync_and_concat_clips(
    *,
    clips_with_target_dur: list[tuple[Path, float]],
    out_video: Path,
    target_fps: int = 30,
) -> None:
    """Ajusta duracao de cada bloco gerado para sincronia exata e concatena em um MP4."""
    tmp_dir = out_video.parent / "_wan_norm"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    norm_paths: list[Path] = []
    try:
        for idx, (clip_path, target_dur) in enumerate(clips_with_target_dur, 1):
            actual_dur = probe_duration(clip_path)
            pts_factor = (target_dur / actual_dur) if actual_dur > 0.1 else 1.0
            norm_path = tmp_dir / f"norm_{idx:02d}.mp4"
            run_cmd(
                [
                    "ffmpeg",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-y",
                    "-i",
                    str(clip_path),
                    "-vf",
                    f"setpts={pts_factor:.6f}*PTS,scale=1080:1920:flags=lanczos",
                    "-r",
                    str(target_fps),
                    "-t",
                    f"{target_dur:.4f}",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "18",
                    "-pix_fmt",
                    "yuv420p",
                    "-an",
                    str(norm_path),
                ]
            )
            norm_paths.append(norm_path)

        if len(norm_paths) == 1:
            shutil.copy2(norm_paths[0], out_video)
            return

        concat_list = tmp_dir / "concat.txt"
        concat_list.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in norm_paths) + "\n",
            encoding="utf-8",
        )
        run_cmd(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-c:v",
                "libx264",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-an",
                str(out_video),
            ]
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Teste Free-First do Wan 2.2 Animate via ZeroGPU.")
    parser.add_argument("--mode", choices=("animate",), default="animate", help="Modo de execucao.")
    parser.add_argument("--video", required=True, help="Video bruto de referencia de movimento.")
    parser.add_argument("--image", required=True, help="Imagem-alvo (ex.: ref_praia.jpg).")
    parser.add_argument("--output", required=True, help="Caminho do MP4 de saida (sem audio mixado).")
    parser.add_argument("--space", default=DEFAULT_SPACE, help=f"HuggingFace Space (padrao: {DEFAULT_SPACE}).")
    parser.add_argument(
        "--rc-mode",
        choices=("Pose Retarget", "Character Swap"),
        default="Pose Retarget",
        help="Pose Retarget anima imagem+fundo novos; Character Swap mantem fundo do video original.",
    )
    parser.add_argument(
        "--resolution",
        choices=("Low Res", "Medium Res"),
        default="Low Res",
        help="Resolucao no Space ZeroGPU (Low Res consome metade da cota ZeroGPU).",
    )
    parser.add_argument(
        "--blocks",
        type=int,
        default=3,
        help="Numero de blocos sincronizados para fatiar o video (padrao: 3; use 1 para passe unico).",
    )
    parser.add_argument(
        "--save-blocks-dir",
        default=None,
        help="Pasta opcional para salvar cada bloco intermediario gerado.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    video_src = Path(args.video).expanduser().resolve()
    image_src = Path(args.image).expanduser().resolve()
    out_path = Path(args.output).expanduser().resolve()

    if not video_src.is_file():
        print(f"Erro: video nao encontrado: {video_src}", file=sys.stderr)
        return 1
    if not image_src.is_file():
        print(f"Erro: imagem nao encontrada: {image_src}", file=sys.stderr)
        return 1

    hf_token = os.getenv("HF_TOKEN") or None
    total_dur = probe_duration(video_src)
    host = resolve_space_host(args.space)
    print(f"[wan2.2] Video entrada: {video_src.name} ({total_dur:.2f}s) | Ref: {image_src.name}")
    print(f"[wan2.2] Space ZeroGPU: {args.space} ({host})")

    tmp_root = Path(tempfile.mkdtemp(prefix="wan_animate_"))
    save_blocks_dir = Path(args.save_blocks_dir).expanduser().resolve() if args.save_blocks_dir else None
    if save_blocks_dir:
        save_blocks_dir.mkdir(parents=True, exist_ok=True)

    try:
        norm_src = tmp_root / "normalized_input.mp4"
        normalize_video_orientation(video_src, norm_src, fps=30)

        num_blocks = max(1, int(args.blocks))
        if num_blocks == 1:
            slices = [(norm_src, total_dur)]
        else:
            slices = slice_video_blocks(norm_src, tmp_root, num_blocks, total_dur)

        fn_index = find_animate_fn_index(host, {"Authorization": f"Bearer {hf_token}"} if hf_token else {})
        generated: list[tuple[Path, float]] = []
        for idx, (blk_path, blk_dur) in enumerate(slices, 1):
            req_dur = min(20, max(2, math.ceil(blk_dur)))
            print(f"[wan2.2] === Bloco {idx}/{len(slices)} ({blk_dur:.2f}s) ===")
            local_copy = (
                (save_blocks_dir / f"wan_block_{idx:02d}.mp4")
                if save_blocks_dir
                else (tmp_root / f"wan_block_{idx:02d}.mp4")
            )
            if save_blocks_dir and local_copy.is_file() and local_copy.stat().st_size > 10000:
                print(f"[wan2.2] Reaproveitando bloco ja gerado: {local_copy}")
            else:
                call_wan_animate(
                    host=host,
                    hf_token=hf_token,
                    video_path=blk_path,
                    image_path=image_src,
                    max_duration_s=req_dur,
                    rc_mode=args.rc_mode,
                    resolution=args.resolution,
                    dest_path=local_copy,
                    fn_index=fn_index,
                )
            gen_dur = probe_duration(local_copy)
            print(f"[wan2.2] Bloco {idx} concluido: {local_copy} ({gen_dur:.2f}s)")
            generated.append((local_copy, blk_dur))

        out_path.parent.mkdir(parents=True, exist_ok=True)
        sync_and_concat_clips(clips_with_target_dur=generated, out_video=out_path, target_fps=30)
        final_dur = probe_duration(out_path)
        print(f"[wan2.2] Video concatenado e sincronizado salvo em: {out_path} ({final_dur:.2f}s)")
        return 0
    except Exception as exc:
        print(f"[wan2.2] FALHA na geracao ZeroGPU: {exc}", file=sys.stderr)
        return 2
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
