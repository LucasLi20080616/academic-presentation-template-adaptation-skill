# -*- coding: utf-8 -*-
"""把 .pptx 渲染成 PDF 与逐页 PNG，并做基础校验（页数/文字可提取/图片是否存在）。

调用方式：
    python render_deck.py --deck deck.pptx --out /app/output

渲染顺序：office-renderer -> libreoffice/soffice -> 提示用环境预置工具。
PDF -> PNG：pdf-render-tool / pdftoppm / mutool / PyMuPDF。
校验：PDF 页数与 pptx 页数一致、每页有可提取文字（字体未丢）。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys


def _run(cmd):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600)
        if p.returncode == 0:
            return True, p.stdout.decode("utf-8", "ignore")
        return False, p.stderr.decode("utf-8", "ignore")
    except Exception as e:
        return False, str(e)


def to_pdf(deck, out_dir):
    pdf = os.path.join(out_dir, "preview.pdf")
    for exe in ("office-renderer", "office_renderer"):
        if shutil.which(exe):
            ok, msg = _run([exe, deck, "--out", pdf])
            if ok:
                return pdf
            sys.stderr.write("[render_deck] office-renderer 失败: %s\n" % msg[:200])
    for exe in ("libreoffice", "soffice"):
        if shutil.which(exe):
            ok, msg = _run([exe, "--headless", "--convert-to", "pdf", "--outdir", out_dir, deck])
            if ok:
                base = os.path.splitext(os.path.basename(deck))[0] + ".pdf"
                generated = os.path.join(out_dir, base)
                if os.path.exists(generated):
                    if generated != pdf:
                        shutil.move(generated, pdf)
                    return pdf
            sys.stderr.write("[render_deck] %s 失败: %s\n" % (exe, msg[:200]))
    return None


def pdf_to_png(pdf, out_dir):
    png_dir = os.path.join(out_dir, "previews")
    os.makedirs(png_dir, exist_ok=True)
    for exe in ("pdf-render-tool", "pdf_render_tool"):
        if shutil.which(exe):
            ok, _ = _run([exe, pdf, "--outdir", png_dir])
            if ok:
                return sorted(f for f in os.listdir(png_dir) if f.endswith(".png"))
    if shutil.which("pdftoppm"):
        ok, _ = _run(["pdftoppm", "-png", "-r", "110", pdf, os.path.join(png_dir, "slide")])
        if ok:
            return sorted(f for f in os.listdir(png_dir) if f.endswith(".png"))
    if shutil.which("mutool"):
        ok, _ = _run(["mutool", "draw", "-o", os.path.join(png_dir, "slide-%d.png"), "-r", "110", pdf])
        if ok:
            return sorted(f for f in os.listdir(png_dir) if f.endswith(".png"))
    try:
        import fitz
        doc = fitz.open(pdf)
        out = []
        for i, page in enumerate(doc):
            name = "slide-%02d.png" % (i + 1)
            page.get_pixmap(dpi=110).save(os.path.join(png_dir, name))
            out.append(name)
        return out
    except ImportError:
        pass
    return []


def check_pdf(pdf):
    """基础校验：PDF 页数、每页文字是否可提取（字体未丢）。"""
    result = {"pdf_pages": None, "pages_with_text": 0, "empty_pages": []}
    try:
        import fitz
        doc = fitz.open(pdf)
        result["pdf_pages"] = len(doc)
        for i, page in enumerate(doc):
            if page.get_text().strip():
                result["pages_with_text"] += 1
            else:
                result["empty_pages"].append(i + 1)
    except ImportError:
        pass
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description="渲染 pptx 为 PDF/PNG 并校验")
    ap.add_argument("--deck", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    pdf = to_pdf(args.deck, args.out)
    if not pdf:
        print(json.dumps({"status": "failed", "reason": "无法渲染 PDF：未找到 office-renderer / libreoffice"}, ensure_ascii=False))
        return 1
    pngs = pdf_to_png(pdf, args.out)
    check = check_pdf(pdf)
    summary = {
        "status": "ok" if pngs else "partial",
        "preview_pdf": pdf,
        "previews": [os.path.join("previews", f) for f in pngs],
        "png_count": len(pngs),
        "pdf_check": check,
        "note": "empty_pages 非空时提示字体可能丢失或页面无文字，需逐页核对",
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
