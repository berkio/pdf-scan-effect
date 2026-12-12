# pdf-scan-effect

A lightweight Python CLI and module that turns a clean digital PDF into a document that looks like it went through a physical flatbed scanner — **without bloating file sizes 7×**.

> **Want to use it in the browser (plus Word `.docx`, phone photo perspective auto-crop, physical bindings, PDF/A & OCR)?**
> Try the free web version (no signup): **[pdf2scan.online/en/](https://pdf2scan.online/en/)**
> - [Make a PDF Look Scanned Online](https://pdf2scan.online/make-pdf-look-scanned)
> - [Convert Phone Photo to Scanned PDF (Auto-Crop)](https://pdf2scan.online/photo-to-scanned-pdf)
> - [Convert Word (DOCX) to Scanned PDF](https://pdf2scan.online/word-to-scanned-pdf)
> - [REST API for Business Integrations](https://pdf2scan.online/developers)

## Why low-frequency paper shading?

Naive "scanner simulators" add random per-pixel Gaussian noise across every page. That destroys image compressibility and turns a 200 KB contract into a 15 MB PDF.

`pdf-scan-effect` models what a real flatbed scanner actually produces:
1. **Rasterization** at 200–300 DPI via `PyMuPDF` (`fitz`), flattening vector text and embedded signature images into one unified page layer.
2. **Low-frequency illumination unevenness** (bicubic off-white shading map + sparse dust specks) that looks authentic while keeping JPEG/PDF output compact.
3. **Subtle flatbed skew (`±0.25°..0.85°`)** with realistic grey lid edge margins.
4. **Colour, Grayscale, or 1-bit Photocopy (B&W)** presets.

## Quick Start

```bash
pip install PyMuPDF Pillow
python pdf_scan_effect.py contract.pdf contract_scanned.pdf --mode color --dpi 220
```

### Options

```text
--mode {color,gray,bw}   Preserve blue stamps/signatures (color), shades (gray), or photocopy (bw)
--dpi 220                Render resolution (200-300 recommended)
--no-noise               Disable paper tone & dust specks
--no-tilt                Keep pages perfectly straight
--quality 82             JPEG page compression quality (50-95)
```

## License

The code in this repository is MIT-licensed. Dependencies retain their own licenses.
PyMuPDF / MuPDF is available under AGPLv3 or a commercial license from Artifex;
review its terms before redistributing or deploying an application that uses it.
See https://pymupdf.io/licensing.

Rasterization does not preserve cryptographic PDF signatures; keep the signed original.
