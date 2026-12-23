#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""type-atelier · 轨道 B 样张：用刚构建的字体渲染一张 PNG 样张。

用法:
    python make_specimen.py dist/Family-Regular.ttf --out dist/specimen.png
    python make_specimen.py dist/Family-Regular.ttf --out dist/specimen.png --text "春茶 2026"

说明: 标题、标签等版式文字用系统 UI 字体绘制（中文可读），只有展示内容用被展示的字体本身。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BG = (250, 248, 243)
INK = (24, 24, 24)
SUB = (108, 108, 104)
LINE = (219, 214, 204)
ACCENT = (36, 92, 78)

UI_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
]


def _ui_font_path():
    for p in UI_CANDIDATES:
        if Path(p).exists():
            return p
    return None


def _wrap(draw, text, font, max_w):
    """按宽度折行；拉丁优先按词，其它按字符。"""
    if not text:
        return [""]
    lines = []
    tokens = text.split(" ") if " " in text else list(text)
    joiner = " " if " " in text else ""
    cur = ""
    for tok in tokens:
        cand = tok if not cur else cur + joiner + tok
        if draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = tok
            while draw.textlength(cur, font=font) > max_w and len(cur) > 1:
                cut = len(cur)
                while cut > 1 and draw.textlength(cur[:cut], font=font) > max_w:
                    cut -= 1
                lines.append(cur[:cut])
                cur = cur[cut:]
    if cur:
        lines.append(cur)
    return lines


def make_specimen(font_path: Path, out_path: Path, text: str | None = None, width: int = 1600):
    from fontTools.ttLib import TTFont
    from PIL import Image, ImageDraw, ImageFont

    tt = TTFont(str(font_path))
    cmap = tt.getBestCmap() or {}
    family = tt["name"].getDebugName(1) or font_path.stem
    style = tt["name"].getDebugName(2) or "Regular"
    upm = tt["head"].unitsPerEm
    asc = tt["hhea"].ascent
    desc = tt["hhea"].descent

    chars = [chr(c) for c in sorted(cmap)]
    printable = [c for c in chars if c != " "]

    def has(s):
        return all(ord(c) in cmap for c in s if c != " ")

    pangram = "The quick brown fox jumps over the lazy dog"
    if text is None:
        default = pangram if has(pangram) else "".join(printable[:28])
    else:
        default = text
    display = "".join(c for c in default if (ord(c) in cmap or c == " "))
    if not display.strip():
        display = "".join(printable[:28])

    ui_path = _ui_font_path()

    def ui(px):
        if ui_path:
            return ImageFont.truetype(ui_path, px)
        try:
            return ImageFont.load_default(size=px)
        except TypeError:  # 老版本 Pillow
            return ImageFont.load_default()

    M = 96
    W = width
    img = Image.new("RGB", (W, 6000), BG)
    d = ImageDraw.Draw(img)
    y = M

    def font(px):
        return ImageFont.truetype(str(font_path), px)

    # ---- header (UI 字体)
    d.text((M, y), "FONT SPECIMEN  ·  type-atelier", font=ui(22), fill=ACCENT)
    y += 44
    fam_size = 104 if len(family) <= 18 else 76
    d.text((M, y), family, font=ui(fam_size), fill=INK)
    y += int(fam_size * 1.38) + 10
    meta = "Style %s   ·   UPM %d   ·   %d glyphs   ·   ascent %d / descent %d" % (
        style, upm, len(cmap), asc, desc)
    d.text((M, y), meta, font=ui(24), fill=SUB)
    y += 52
    d.line([(M, y), (W - M, y)], fill=INK, width=3)
    y += 40

    # ---- display line (被展示字体)
    f_big = font(96)
    for ln in _wrap(d, display, f_big, W - 2 * M)[:3]:
        d.text((M, y), ln, font=f_big, fill=INK)
        y += 118
    y += 18
    d.line([(M, y), (W - M, y)], fill=LINE, width=2)
    y += 40

    # ---- alphabet rows
    def row(label, s, px=56):
        nonlocal y
        f = font(px)
        d.text((M, y + px - 24), label, font=ui(20), fill=SUB)
        d.text((M + 118, y), s, font=f, fill=INK)
        y += px + 26

    upper = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    lower = "abcdefghijklmnopqrstuvwxyz"
    digits = "0123456789"
    if has(upper):
        row("UPPER", upper)
    if has(lower):
        row("LOWER", lower)
    if has(digits):
        row("DIGITS", digits)
    punct = "".join(c for c in printable if not c.isalnum() and ord(c) < 0x2E80)
    if punct:
        row("SYMBOLS", punct[:40], px=44)
    y += 10
    d.line([(M, y), (W - M, y)], fill=LINE, width=2)
    y += 40

    # ---- waterfall
    d.text((M, y), "WATERFALL", font=ui(22), fill=ACCENT)
    y += 44
    for px in (72, 54, 40, 30, 22, 16):
        f = font(px)
        lines = _wrap(d, display, f, W - 2 * M)
        d.text((M, y), lines[0], font=f, fill=INK)
        y += int(px * 1.45)
    y += 16
    d.line([(M, y), (W - M, y)], fill=LINE, width=2)
    y += 40

    # ---- glyph grid
    d.text((M, y), "GLYPH SET  ·  %d characters" % len(cmap), font=ui(22), fill=ACCENT)
    y += 46
    cell = 112
    cols = max(1, (W - 2 * M) // cell)
    f_cell = font(58)
    f_tag = ui(14)
    for i, c in enumerate(chars):
        r, col = divmod(i, cols)
        x = M + col * cell
        yy = y + r * cell
        d.rectangle([x + 4, yy + 4, x + cell - 6, yy + cell - 6], outline=LINE, width=2)
        if c != " ":
            bb = d.textbbox((0, 0), c, font=f_cell)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            d.text((x + (cell - tw) // 2 - bb[0], yy + (cell - th) // 2 - bb[1] - 4), c, font=f_cell, fill=INK)
        d.text((x + 10, yy + cell - 28), "U+%04X" % ord(c), font=f_tag, fill=SUB)
    rows = (len(chars) + cols - 1) // cols
    y += rows * cell + 24

    # ---- footer
    d.line([(M, y), (W - M, y)], fill=INK, width=3)
    y += 22
    d.text((M, y), "Generated by type-atelier · make_specimen.py · %s %s" % (family, style),
           font=ui(20), fill=SUB)
    y += 50

    img = img.crop((0, 0, W, min(y + M // 2, img.height)))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out_path))
    return {"specimen": str(out_path), "width": W, "height": img.height, "glyphs": len(cmap), "ui_font": ui_path}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("font", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--text", default=None)
    ap.add_argument("--width", type=int, default=1600)
    args = ap.parse_args(argv)
    info = make_specimen(args.font, args.out, args.text, args.width)
    print(json.dumps(info, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())