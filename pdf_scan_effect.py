#!/usr/bin/env python3
"""pdf-scan-effect: Realistic flatbed scanner look for digital PDFs in pure Python.

Applies what a physical flatbed scanner actually adds — rasterization, subtle random page
skew (<= 1.0 deg), faint scanner lid edge shading, and low-frequency off-white paper
unevenness with sparse dust specks (without 7x high-frequency PNG grain bloat).

Need Word (.docx), phone photo perspective deskew, bindings, or batch processing in browser?
Hosted web app & REST API: https://pdf2scan.online/en/
"""
from __future__ import annotations

import argparse
import io
import math
import random
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image, ImageChops, ImageEnhance, ImageFilter


def apply_paper_tone_and_dust(img: Image.Image, rng: random.Random) -> Image.Image:
    """Adds low-frequency off-white lighting unevenness and rare dust specks."""
    w, h = img.size
    # Low-frequency illumination map (16x22 upscaled bicubically -> zero file-size explosion)
    gw, gh = 16, 22
    grid = Image.new("L", (gw, gh))
    grid.putdata([rng.randint(241, 253) for _ in range(gw * gh)])
    shade = grid.resize((w, h), Image.BICUBIC)

    # Sparse microscopic dust specks
    dust = shade.load()
    for _ in range(max(6, (w * h) // 350_000)):
        dx = rng.randint(8, max(9, w - 9))
        dy = rng.randint(8, max(9, h - 9))
        dust[dx, dy] = rng.randint(175, 215)

    shade_rgb = Image.merge("RGB", (shade, shade, shade))
    return ImageChops.multiply(img.convert("RGB"), shade_rgb)


def scan_page_image(
    img: Image.Image,
    *,
    mode: str = "color",
    noise: bool = True,
    tilt: bool = True,
    max_angle: float = 0.85,
    rng: random.Random | None = None,
) -> Image.Image:
    rng = rng or random.Random()
    out = img.convert("RGB")

    if mode == "bw":
        gray = out.convert("L")
        gray = ImageEnhance.Contrast(gray).enhance(1.45)
        out = gray.point(lambda p: 255 if p > 188 else 0, mode="1").convert("RGB")
    else:
        if noise:
            out = apply_paper_tone_and_dust(out, rng)
        if mode == "gray":
            out = out.convert("L").convert("RGB")

    # Mild sensor softness
    out = out.filter(ImageFilter.GaussianBlur(radius=0.35))

    if tilt:
        angle = rng.uniform(-abs(max_angle), abs(max_angle))
        if abs(angle) < 0.18:
            angle = math.copysign(0.25, angle or 1.0)
        # Subtle grey flatbed lid background along rotated edges
        background = (230, 231, 234) if mode == "color" else (231, 231, 231)
        out = out.rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=background)

    return out


def convert_pdf_to_scanned(
    src_pdf: str | Path,
    dst_pdf: str | Path,
    *,
    dpi: int = 220,
    mode: str = "color",
    noise: bool = True,
    tilt: bool = True,
    jpeg_quality: int = 82,
    seed: int | None = None,
) -> int:
    rng = random.Random(seed)
    src = fitz.open(str(src_pdf))
    out_doc = fitz.open()

    for page in src:
        pix = page.get_pixmap(dpi=dpi, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        scanned = scan_page_image(img, mode=mode, noise=noise, tilt=tilt, rng=rng)

        buf = io.BytesIO()
        scanned.save(buf, format="JPEG", quality=jpeg_quality, optimize=True)
        img_bytes = buf.getvalue()

        new_page = out_doc.new_page(width=page.rect.width, height=page.rect.height)
        new_page.insert_image(page.rect, stream=img_bytes)

    out_doc.save(str(dst_pdf), deflate=True)
    count = len(out_doc)
    out_doc.close()
    src.close()
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a digital PDF look like a realistic flatbed scan.")
    parser.add_argument("input", help="Input PDF path")
    parser.add_argument("output", help="Output scanned PDF path")
    parser.add_argument("--mode", choices=["color", "gray", "bw"], default="color", help="Scan colour mode")
    parser.add_argument("--dpi", type=int, default=220, help="Rasterization DPI (default: 220)")
    parser.add_argument("--no-noise", action="store_true", help="Disable off-white paper shading & dust")
    parser.add_argument("--no-tilt", action="store_true", help="Keep pages completely straight")
    parser.add_argument("--quality", type=int, default=82, help="JPEG compression quality (50-95)")
    parser.add_argument("--seed", type=int, default=None, help="Optional RNG seed for reproducible output")
    args = parser.parse_args()

    pages = convert_pdf_to_scanned(
        args.input,
        args.output,
        dpi=args.dpi,
        mode=args.mode,
        noise=not args.no_noise,
        tilt=not args.no_tilt,
        jpeg_quality=args.quality,
        seed=args.seed,
    )
    print(f"Done: {pages} page(s) saved to {args.output}")


if __name__ == "__main__":
    main()
