#!/usr/bin/env python3
"""Comprime imagens (WebP/JPG via Pillow) e videos (H.264 via FFmpeg).

Mantem os arquivos originais intactos e gera versoes leves para economizar
armazenamento, banda e tokens em analises multimodais.

Exemplos:
  python3 scripts/otimizar_midia.py foto.png --format webp --max-width 1600 --quality 82
  python3 scripts/otimizar_midia.py repertorio/videos/clipe.mp4 --video-height 720 --crf 28
  python3 scripts/otimizar_midia.py ./brutos --output-dir ./otimizados
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".webm"}


def format_mb(num_bytes: int) -> str:
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def optimize_image(
    src: Path,
    dst: Path,
    *,
    img_format: str,
    max_width: int,
    quality: int,
    dry_run: bool,
) -> tuple[int, int]:
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise RuntimeError(
            "Pillow nao esta instalado. Instale com: pip install Pillow"
        ) from exc

    before = src.stat().st_size
    if dry_run:
        print(f"[dry-run] Imagem: {src} ({format_mb(before)}) -> {dst}")
        return before, before

    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as img:
        img = ImageOps.exif_transpose(img)
        if max_width > 0 and img.width > max_width:
            ratio = max_width / float(img.width)
            new_height = max(1, int(img.height * ratio))
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

        if img_format == "jpg":
            if img.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                converted = img.convert("RGBA")
                background.paste(converted, mask=converted.split()[-1])
                img = background
            elif img.mode != "RGB":
                img = img.convert("RGB")
            img.save(dst, format="JPEG", quality=quality, optimize=True, progressive=True)
        else:
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
            img.save(dst, format="WEBP", quality=quality, method=6)

    after = dst.stat().st_size
    saved_pct = (1 - after / before) * 100 if before else 0.0
    print(f"[imagem] {src.name} -> {dst} | {format_mb(before)} -> {format_mb(after)} ({saved_pct:+.1f}%)")
    return before, after


def optimize_video(
    src: Path,
    dst: Path,
    *,
    video_height: int,
    crf: int,
    preset: str,
    audio_bitrate: str,
    dry_run: bool,
) -> tuple[int, int]:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("FFmpeg nao encontrado no PATH. Instale com: brew install ffmpeg")

    before = src.stat().st_size
    vf = f"scale=-2:'min({video_height},ih)'" if video_height > 0 else "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    cmd = [
        ffmpeg_bin,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(src),
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        preset,
        "-crf",
        str(crf),
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        audio_bitrate,
        str(dst),
    ]
    if dry_run:
        print(f"[dry-run] Video: {' '.join(cmd)}")
        return before, before

    dst.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg falhou em {src.name}: {result.stderr.strip()}")

    after = dst.stat().st_size
    saved_pct = (1 - after / before) * 100 if before else 0.0
    print(f"[video]  {src.name} -> {dst} | {format_mb(before)} -> {format_mb(after)} ({saved_pct:+.1f}%)")
    return before, after


def collect_targets(input_path: Path, recursive: bool) -> list[Path]:
    if input_path.is_file():
        return [input_path]
    if input_path.is_dir():
        iterator = input_path.rglob("*") if recursive else input_path.glob("*")
        return sorted(
            p for p in iterator if p.is_file() and p.suffix.lower() in (IMAGE_EXTS | VIDEO_EXTS)
        )
    raise FileNotFoundError(f"Caminho nao encontrado: {input_path}")


def resolve_output_path(src: Path, output_dir: Path | None, new_ext: str) -> Path:
    if output_dir is not None:
        return output_dir / f"{src.stem}{new_ext}"
    return src.with_name(f"{src.stem}_opt{new_ext}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Comprime imagens (WebP/JPG) e videos (FFmpeg).")
    parser.add_argument("input", help="Arquivo ou diretorio com midias para otimizar.")
    parser.add_argument("--output-dir", default=None, help="Diretorio de saida (padrao: salva com sufixo _opt).")
    parser.add_argument("--recursive", action="store_true", help="Percorre subpastas quando input for diretorio.")
    parser.add_argument("--format", choices=["webp", "jpg"], default="webp", help="Formato de saida para imagens.")
    parser.add_argument("--max-width", type=int, default=1600, help="Largura maxima de imagens em px (0 = manter).")
    parser.add_argument("--quality", type=int, default=82, help="Qualidade de imagem 1-95 (padrao: 82).")
    parser.add_argument("--video-height", type=int, default=720, help="Altura maxima de video em px (padrao: 720).")
    parser.add_argument("--crf", type=int, default=28, help="CRF H.264 para video (menor = melhor qualidade; padrao: 28).")
    parser.add_argument("--preset", default="medium", help="Preset x264 do FFmpeg (padrao: medium).")
    parser.add_argument("--audio-bitrate", default="96k", help="Bitrate de audio AAC (padrao: 96k).")
    parser.add_argument("--dry-run", action="store_true", help="Mostra o que seria processado sem alterar nada.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)
    output_dir = Path(args.output_dir) if args.output_dir else None

    try:
        targets = collect_targets(input_path, args.recursive)
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    if not targets:
        print("Nenhuma imagem ou video suportado encontrado.", file=sys.stderr)
        return 1

    total_before = 0
    total_after = 0
    errors = 0

    for src in targets:
        ext = src.suffix.lower()
        try:
            if ext in IMAGE_EXTS:
                out_ext = ".jpg" if args.format == "jpg" else ".webp"
                dst = resolve_output_path(src, output_dir, out_ext)
                b, a = optimize_image(
                    src,
                    dst,
                    img_format=args.format,
                    max_width=args.max_width,
                    quality=args.quality,
                    dry_run=args.dry_run,
                )
            elif ext in VIDEO_EXTS:
                dst = resolve_output_path(src, output_dir, ".mp4")
                b, a = optimize_video(
                    src,
                    dst,
                    video_height=args.video_height,
                    crf=args.crf,
                    preset=args.preset,
                    audio_bitrate=args.audio_bitrate,
                    dry_run=args.dry_run,
                )
            else:
                continue
            total_before += b
            total_after += a
        except Exception as exc:
            errors += 1
            print(f"Erro em {src}: {exc}", file=sys.stderr)

    if total_before > 0 and not args.dry_run:
        saved_pct = (1 - total_after / total_before) * 100
        print(
            f"Resumo: {len(targets) - errors}/{len(targets)} arquivos | "
            f"{format_mb(total_before)} -> {format_mb(total_after)} ({saved_pct:+.1f}%)"
        )

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
