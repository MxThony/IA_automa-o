#!/usr/bin/env python3
"""Exportador oficial de Branding (HTML Standalone + PDF Alta + PDF Low).

A partir de um arquivo HTML de Apresentacao de Marca, Brandbook ou Guide Visual,
gera automaticamente os 3 entregaveis na pasta de saida:
  1. <nome>-standalone.html : arquivo unico 100% offline (CSS, JS, SVGs, fontes
                              e imagens otimizadas em base64; links externos
                              com target="_blank" rel="noopener noreferrer").
  2. <nome>-alta.pdf        : renderizacao vetorial via Playwright/Chromium
                              (print_background=True, 16:9 1920x1080 ou @page)
                              preservando texto vetorial e links <a href>.
  3. <nome>-low.pdf         : versao leve (~144 DPI JPEG otimizado) via
                              Ghostscript (-dPDFSETTINGS=/ebook), mantendo
                              texto vetorial nitido e todos os hiperlinks
                              clicaveis intactos (com fallback via pypdf).

Exemplos:
  python3 scripts/exportar_branding.py projeto/brandbook.html --output-dir projeto/entregaveis
  python3 scripts/exportar_branding.py projeto/slides.html --mode 16x9 --dpi-low 144
  python3 scripts/exportar_branding.py projeto/guide.html --only-standalone
"""

from __future__ import annotations

import argparse
import base64
import io
import mimetypes
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

RASTER_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
FONT_MIME = {
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
}


def format_mb(num_bytes: int) -> str:
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def is_external_or_special(ref: str) -> bool:
    stripped = ref.strip()
    if not stripped:
        return True
    lower = stripped.lower()
    return lower.startswith(
        ("http://", "https://", "data:", "mailto:", "tel:", "javascript:", "#", "//")
    )


def resolve_local_asset(ref: str, base_dir: Path) -> Path | None:
    if is_external_or_special(ref):
        return None
    clean = unquote(ref.split("#", 1)[0].split("?", 1)[0]).strip()
    if not clean:
        return None
    candidate = (base_dir / clean).resolve()
    return candidate if candidate.is_file() else None


def encode_file_to_data_uri(
    asset_path: Path,
    *,
    max_width: int,
    img_format: str,
    quality: int,
) -> str:
    ext = asset_path.suffix.lower()

    if ext == ".svg":
        raw = asset_path.read_bytes()
        b64 = base64.b64encode(raw).decode("ascii")
        return f"data:image/svg+xml;base64,{b64}"

    if ext in FONT_MIME:
        raw = asset_path.read_bytes()
        b64 = base64.b64encode(raw).decode("ascii")
        return f"data:{FONT_MIME[ext]};base64,{b64}"

    if ext in RASTER_EXTS:
        try:
            from PIL import Image, ImageOps

            with Image.open(asset_path) as img:
                img = ImageOps.exif_transpose(img)
                if max_width > 0 and img.width > max_width:
                    ratio = max_width / float(img.width)
                    new_h = max(1, int(img.height * ratio))
                    img = img.resize((max_width, new_h), Image.Resampling.LANCZOS)

                has_alpha = "A" in img.getbands() or img.mode in ("RGBA", "LA", "P")
                buf = io.BytesIO()
                if img_format == "webp":
                    out_img = img.convert("RGBA" if has_alpha else "RGB")
                    out_img.save(buf, format="WEBP", quality=quality, method=6)
                    mime = "image/webp"
                elif img_format == "jpg" and not has_alpha:
                    out_img = img.convert("RGB")
                    out_img.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
                    mime = "image/jpeg"
                else:
                    # Preserva transparencia caso formato seja jpg mas imagem tenha canal alfa
                    out_img = img.convert("RGBA") if has_alpha else img.convert("RGB")
                    out_img.save(buf, format="PNG", optimize=True)
                    mime = "image/png"
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")
                return f"data:{mime};base64,{b64}"
        except ImportError:
            pass

    mime, _ = mimetypes.guess_type(str(asset_path))
    mime = mime or "application/octet-stream"
    b64 = base64.b64encode(asset_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def inline_css_urls(
    css_text: str,
    css_base_dir: Path,
    *,
    max_width: int,
    img_format: str,
    quality: int,
) -> str:
    url_re = re.compile(r"url\(\s*(['\"]?)([^)'\"]+)\1\s*\)")

    def repl(match: re.Match[str]) -> str:
        ref = match.group(2)
        asset = resolve_local_asset(ref, css_base_dir)
        if asset is None:
            return match.group(0)
        uri = encode_file_to_data_uri(
            asset,
            max_width=max_width,
            img_format=img_format,
            quality=quality,
        )
        return f'url("{uri}")'

    return url_re.sub(repl, css_text)


def enforce_external_links_new_tab(html: str) -> str:
    anchor_re = re.compile(r"<a\b([^>]*?)\bhref\s*=\s*(['\"])(https?://[^'\"]+)\2([^>]*)>", re.I)

    def repl(match: re.Match[str]) -> str:
        before, quote, href, after = match.groups()
        attrs = f"{before} href={quote}{href}{quote}{after}"
        if not re.search(r"\btarget\s*=", attrs, re.I):
            attrs += ' target="_blank"'
        if not re.search(r"\brel\s*=", attrs, re.I):
            attrs += ' rel="noopener noreferrer"'
        return f"<a{attrs}>"

    return anchor_re.sub(repl, html)


def build_standalone_html(
    input_html: Path,
    output_html: Path,
    *,
    max_width: int,
    img_format: str,
    quality: int,
    enforce_new_tab: bool,
) -> Path:
    base_dir = input_html.parent
    html = input_html.read_text(encoding="utf-8")

    # 1. Inline external local stylesheets <link rel="stylesheet" href="...">
    link_css_re = re.compile(
        r"<link\b[^>]*rel\s*=\s*['\"]stylesheet['\"][^>]*href\s*=\s*['\"]([^'\"]+)['\"][^>]*/?>|"
        r"<link\b[^>]*href\s*=\s*['\"]([^'\"]+)['\"][^>]*rel\s*=\s*['\"]stylesheet['\"][^>]*/?>",
        re.I,
    )

    def repl_css_link(match: re.Match[str]) -> str:
        href = match.group(1) or match.group(2) or ""
        css_path = resolve_local_asset(href, base_dir)
        if css_path is None:
            return match.group(0)
        css_body = css_path.read_text(encoding="utf-8")
        css_body = inline_css_urls(
            css_body,
            css_path.parent,
            max_width=max_width,
            img_format=img_format,
            quality=quality,
        )
        return f"<style>\n/* Inlined from {href} */\n{css_body}\n</style>"

    html = link_css_re.sub(repl_css_link, html)

    # 2. Inline url(...) inside existing <style> blocks
    style_block_re = re.compile(r"(<style\b[^>]*>)(.*?)(</style>)", re.I | re.S)

    def repl_style_block(match: re.Match[str]) -> str:
        open_tag, body, close_tag = match.groups()
        inlined = inline_css_urls(
            body,
            base_dir,
            max_width=max_width,
            img_format=img_format,
            quality=quality,
        )
        return f"{open_tag}{inlined}{close_tag}"

    html = style_block_re.sub(repl_style_block, html)

    # 3. Inline local <script src="..."></script>
    script_re = re.compile(
        r"<script\b([^>]*?)\bsrc\s*=\s*(['\"])([^'\"]+)\2([^>]*)>\s*</script>",
        re.I | re.S,
    )

    def repl_script(match: re.Match[str]) -> str:
        before, _, src, after = match.groups()
        js_path = resolve_local_asset(src, base_dir)
        if js_path is None:
            return match.group(0)
        js_body = js_path.read_text(encoding="utf-8").replace("</script>", "<\\/script>")
        extra_attrs = (before + after).strip()
        attr_str = f" {extra_attrs}" if extra_attrs else ""
        return f"<script{attr_str}>\n/* Inlined from {src} */\n{js_body}\n</script>"

    html = script_re.sub(repl_script, html)

    # 4. Inline local <img src="..."> (otimizado com Pillow para rasters)
    img_re = re.compile(r"(<img\b[^>]*?\bsrc\s*=\s*)(['\"])([^'\"]+)\2", re.I)

    def repl_img(match: re.Match[str]) -> str:
        prefix, quote, src = match.groups()
        asset = resolve_local_asset(src, base_dir)
        if asset is None:
            return match.group(0)
        uri = encode_file_to_data_uri(
            asset,
            max_width=max_width,
            img_format=img_format,
            quality=quality,
        )
        return f"{prefix}{quote}{uri}{quote}"

    html = img_re.sub(repl_img, html)

    # 5. Inline style="background-image: url(...)"
    inline_style_re = re.compile(r"(style\s*=\s*)(['\"])(.*?)\2", re.I | re.S)

    def repl_inline_style(match: re.Match[str]) -> str:
        prefix, quote, val = match.groups()
        if "url(" not in val.lower():
            return match.group(0)
        updated = inline_css_urls(
            val,
            base_dir,
            max_width=max_width,
            img_format=img_format,
            quality=quality,
        )
        return f"{prefix}{quote}{updated}{quote}"

    html = inline_style_re.sub(repl_inline_style, html)

    # 6. Garante target="_blank" rel="noopener noreferrer" em links externos
    if enforce_new_tab:
        html = enforce_external_links_new_tab(html)

    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(html, encoding="utf-8")
    print(f"[1/3 standalone] {output_html} ({format_mb(output_html.stat().st_size)})")
    return output_html


def render_pdf_alta(
    standalone_html: Path,
    output_pdf: Path,
    *,
    mode: str,
    width_px: int,
    height_px: int,
    wait_ms: int,
) -> Path:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Playwright nao esta instalado. Instale com:\n"
            "  pip install playwright && python3 -m playwright install chromium"
        ) from exc

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    file_url = standalone_html.resolve().as_uri()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width_px, "height": height_px})
        page.goto(file_url, wait_until="networkidle")
        page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
        if wait_ms > 0:
            page.wait_for_timeout(wait_ms)

        pdf_kwargs: dict = {
            "path": str(output_pdf),
            "print_background": True,
            "margin": {"top": "0", "right": "0", "bottom": "0", "left": "0"},
        }
        if mode == "css-page":
            pdf_kwargs["prefer_css_page_size"] = True
        else:
            # 16:9 exato em pixels (Chromium usa 96 CSS px = 1in)
            pdf_kwargs["width"] = f"{width_px}px"
            pdf_kwargs["height"] = f"{height_px}px"
            pdf_kwargs["prefer_css_page_size"] = False

        page.pdf(**pdf_kwargs)
        browser.close()

    link_count = count_pdf_links(output_pdf)
    links_note = f" | links clicaveis: {link_count}" if link_count is not None else ""
    print(f"[2/3 pdf-alta]   {output_pdf} ({format_mb(output_pdf.stat().st_size)}{links_note})")
    return output_pdf


def count_pdf_links(pdf_path: Path) -> int | None:
    try:
        from pypdf import PdfReader
    except ImportError:
        return None
    try:
        reader = PdfReader(str(pdf_path))
        total = 0
        for page in reader.pages:
            annots = page.get("/Annots") or []
            for annot_ref in annots:
                annot = annot_ref.get_object()
                if annot.get("/Subtype") == "/Link":
                    action = annot.get("/A")
                    if action and "/URI" in action:
                        total += 1
        return total
    except Exception:
        return None


def compress_pdf_low_ghostscript(
    alta_pdf: Path,
    low_pdf: Path,
    *,
    gs_bin: str,
    dpi_low: int,
) -> None:
    cmd = [
        gs_bin,
        "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.4",
        "-dPDFSETTINGS=/ebook",
        "-dNOPAUSE",
        "-dQUIET",
        "-dBATCH",
        "-dEmbedAllFonts=true",
        "-dSubsetFonts=true",
        "-dCompressFonts=true",
        "-dDownsampleColorImages=true",
        "-dColorImageDownsampleType=/Bicubic",
        f"-dColorImageResolution={dpi_low}",
        "-dAutoFilterColorImages=false",
        "-dColorImageFilter=/DCTEncode",
        "-dDownsampleGrayImages=true",
        "-dGrayImageDownsampleType=/Bicubic",
        f"-dGrayImageResolution={dpi_low}",
        "-dAutoFilterGrayImages=false",
        "-dGrayImageFilter=/DCTEncode",
        "-dDownsampleMonoImages=true",
        "-dMonoImageDownsampleType=/Bicubic",
        "-dMonoImageResolution=200",
        f"-sOutputFile={low_pdf}",
        str(alta_pdf),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Ghostscript falhou: {res.stderr.strip()}")


def compress_pdf_low_fallback_pypdf(alta_pdf: Path, low_pdf: Path, *, jpeg_quality: int) -> None:
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError as exc:
        raise RuntimeError(
            "Ghostscript ('gs') nao encontrado e 'pypdf' nao esta instalado.\n"
            "Instale o Ghostscript no macOS com: brew install ghostscript\n"
            "Ou instale o fallback Python com: pip install pypdf Pillow"
        ) from exc

    print(
        "Aviso: Ghostscript ('gs') nao encontrado no PATH. Usando fallback em pypdf/Pillow.\n"
        "Para melhor compressao mantendo texto vetorial e links intactos, instale com: "
        "brew install ghostscript",
        file=sys.stderr,
    )

    reader = PdfReader(str(alta_pdf))
    writer = PdfWriter()
    writer.append(reader)

    for page in writer.pages:
        try:
            for img in page.images:
                try:
                    img.replace(img.image, quality=jpeg_quality)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            page.compress_content_streams(level=9)
        except Exception:
            pass

    writer.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    with open(low_pdf, "wb") as fh:
        writer.write(fh)


def generate_pdf_low(
    alta_pdf: Path,
    low_pdf: Path,
    *,
    dpi_low: int,
    fallback_quality: int,
) -> Path:
    low_pdf.parent.mkdir(parents=True, exist_ok=True)
    gs_bin = shutil.which("gs")

    if gs_bin:
        compress_pdf_low_ghostscript(alta_pdf, low_pdf, gs_bin=gs_bin, dpi_low=dpi_low)
        engine = f"ghostscript {dpi_low}dpi"
    else:
        compress_pdf_low_fallback_pypdf(alta_pdf, low_pdf, jpeg_quality=fallback_quality)
        engine = "fallback pypdf/Pillow"

    before = alta_pdf.stat().st_size
    after = low_pdf.stat().st_size
    saved_pct = (1 - after / before) * 100 if before else 0.0
    link_count = count_pdf_links(low_pdf)
    links_note = f" | links clicaveis: {link_count}" if link_count is not None else ""
    print(
        f"[3/3 pdf-low]    {low_pdf} ({format_mb(after)}, {saved_pct:+.1f}% vs alta, "
        f"{engine}{links_note})"
    )
    return low_pdf


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera HTML standalone + PDF Alta (Playwright) + PDF Low (Ghostscript) com links preservados."
    )
    parser.add_argument("input_html", help="Caminho do arquivo HTML de apresentacao, brandbook ou guide.")
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Pasta de saida dos 3 entregaveis (padrao: mesma pasta do HTML de entrada).",
    )
    parser.add_argument(
        "--name",
        default=None,
        help="Prefixo base dos arquivos gerados (padrao: nome do HTML sem extensao).",
    )
    parser.add_argument(
        "--mode",
        choices=["16x9", "css-page"],
        default="16x9",
        help="Modo de pagina do PDF Alta: '16x9' (1920x1080) ou 'css-page' (respeita @page do CSS/Paged.js).",
    )
    parser.add_argument("--width", type=int, default=1920, help="Largura em px no modo 16x9 (padrao: 1920).")
    parser.add_argument("--height", type=int, default=1080, help="Altura em px no modo 16x9 (padrao: 1080).")
    parser.add_argument("--wait-ms", type=int, default=400, help="Espera extra (ms) antes de imprimir PDF.")
    parser.add_argument("--max-image-width", type=int, default=1920, help="Largura maxima das imagens embutidas.")
    parser.add_argument("--image-format", choices=["webp", "jpg"], default="webp", help="Formato das imagens base64.")
    parser.add_argument("--image-quality", type=int, default=84, help="Qualidade das imagens no standalone (1-95).")
    parser.add_argument("--dpi-low", type=int, default=144, help="Resolucao DPI das imagens no PDF Low (padrao: 144).")
    parser.add_argument(
        "--no-enforce-new-tab",
        action="store_true",
        help="Nao injeta target='_blank' rel='noopener noreferrer' automaticamente em links externos.",
    )
    parser.add_argument(
        "--only-standalone",
        action="store_true",
        help="Gera apenas o arquivo *-standalone.html e pula a exportacao de PDFs.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_html = Path(args.input_html).resolve()
    if not input_html.is_file():
        print(f"Erro: arquivo HTML nao encontrado: {input_html}", file=sys.stderr)
        return 1

    output_dir = Path(args.output_dir).resolve() if args.output_dir else input_html.parent
    base_name = args.name or input_html.stem

    standalone_path = output_dir / f"{base_name}-standalone.html"
    alta_pdf_path = output_dir / f"{base_name}-alta.pdf"
    low_pdf_path = output_dir / f"{base_name}-low.pdf"

    try:
        build_standalone_html(
            input_html,
            standalone_path,
            max_width=args.max_image_width,
            img_format=args.image_format,
            quality=args.image_quality,
            enforce_new_tab=not args.no_enforce_new_tab,
        )
        if args.only_standalone:
            return 0

        render_pdf_alta(
            standalone_path,
            alta_pdf_path,
            mode=args.mode,
            width_px=args.width,
            height_px=args.height,
            wait_ms=args.wait_ms,
        )
        generate_pdf_low(
            alta_pdf_path,
            low_pdf_path,
            dpi_low=args.dpi_low,
            fallback_quality=72,
        )
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
