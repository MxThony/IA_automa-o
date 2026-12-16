#!/usr/bin/env python3
"""
Prepara inventário técnico, grades leves de frames e áudios MP3 de vídeos brutos
para decupagem rápida antes da edição via FFmpeg/Whisper.

Uso:
  python prepara_brutos.py "Assets/01_Videos_Brutos" "Assets/_preview_gemini"
"""
import glob
import json
import os
import re
import subprocess
import sys


def ffprobe_info(path: str) -> dict:
    cmd = [
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_format", "-show_streams", path
    ]
    data = json.loads(subprocess.check_output(cmd).decode("utf-8", errors="ignore"))
    dur = float(data.get("format", {}).get("duration", 0.0))
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)

    pix_fmt = v.get("pix_fmt", "")
    color_tr = v.get("color_transfer", "")
    is_hlg_10bit = ("10" in pix_fmt) or ("arib-std-b67" in color_tr) or ("smpte2084" in color_tr)

    return {
        "file": os.path.basename(path),
        "duration_s": round(dur, 2),
        "width": v.get("width"),
        "height": v.get("height"),
        "r_frame_rate": v.get("r_frame_rate"),
        "avg_frame_rate": v.get("avg_frame_rate"),
        "pix_fmt": pix_fmt,
        "color_transfer": color_tr,
        "is_hlg_or_10bit": is_hlg_10bit,
        "has_audio": a is not None,
    }


def detect_volume(path: str) -> dict:
    res = subprocess.run(
        ["ffmpeg", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True
    )
    mean_m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", res.stderr)
    max_m = re.search(r"max_volume:\s*([-\d.]+)\s*dB", res.stderr)
    return {
        "mean_volume_db": float(mean_m.group(1)) if mean_m else None,
        "max_volume_db": float(max_m.group(1)) if max_m else None,
    }


def make_preview(path: str, out_dir: str, info: dict) -> None:
    base = os.path.splitext(info["file"])[0]
    dur = max(info["duration_s"], 0.5)
    t1, t2, t3 = round(dur * 0.12, 2), round(dur * 0.50, 2), round(dur * 0.88, 2)

    # 3-frame strip leve (960px largura total)
    out_jpg = os.path.join(out_dir, f"{base}_frames.jpg")
    tmp_imgs = []
    for idx, t in enumerate((t1, t2, t3)):
        tmp = os.path.join(out_dir, f"_tmp_{base}_{idx}.jpg")
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(t), "-i", path, "-frames:v", "1", "-vf", "scale=320:-2", tmp],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        if os.path.exists(tmp):
            tmp_imgs.append(tmp)

    if len(tmp_imgs) == 3:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", tmp_imgs[0], "-i", tmp_imgs[1], "-i", tmp_imgs[2],
                "-filter_complex", "hstack=inputs=3",
                out_jpg
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    for tmp in tmp_imgs:
        try:
            os.remove(tmp)
        except OSError:
            pass

    if info["has_audio"]:
        out_mp3 = os.path.join(out_dir, f"{base}.mp3")
        subprocess.run(
            ["ffmpeg", "-y", "-i", path, "-vn", "-ar", "16000", "-ac", "1", "-b:a", "32k", out_mp3],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )


def main():
    in_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join("Assets", "01_Videos_Brutos")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join("Assets", "_preview_gemini")
    os.makedirs(out_dir, exist_ok=True)

    exts = ("*.mp4", "*.mov", "*.MP4", "*.MOV", "*.mkv")
    videos = sorted(p for ext in exts for p in glob.glob(os.path.join(in_dir, ext)))
    if not videos:
        print(f"Nenhum vídeo encontrado em: {in_dir}")
        sys.exit(1)

    inventario = []
    for vp in videos:
        info = ffprobe_info(vp)
        if info["has_audio"]:
            info.update(detect_volume(vp))
        make_preview(vp, out_dir, info)
        inventario.append(info)
        print(f"[OK] {info['file']} | {info['duration_s']}s | {info['width']}x{info['height']} | 10bit/HLG={info['is_hlg_or_10bit']} | mean={info.get('mean_volume_db')}dB")

    inv_path = os.path.join(out_dir, "inventario.json")
    with open(inv_path, "w", encoding="utf-8") as f:
        json.dump(inventario, f, ensure_ascii=False, indent=2)
    print(f"\nInventário salvo em: {inv_path}")


if __name__ == "__main__":
    main()
