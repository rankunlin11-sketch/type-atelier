#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""type-atelier · 把一张网格字形表切成单字 PNG（交给 build_font.py 的 glyphs）。

用法:
    python slice_sheet.py sheet.png --grid 6x5 --order "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123" --out glyphs
    python slice_sheet.py sheet.png --grid 6x5 --order-file chars.txt --out glyphs --inset 0.04

约定:
    - 网格按行优先：第 1 行从左到右对应 order 的前 cols 个字符，依此类推。
    - order 里的空白字符会被忽略；重复字符只保留第一次。
    - --inset 是每格四边各裁掉的比例（如 0.04 = 4%），用于去掉格线或小标签。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sheet", type=Path)
    ap.add_argument("--grid", required=True, help="COLSxROWS，例如 6x5")
    ap.add_argument("--order", default=None, help="按阅读顺序排列的字符")
    ap.add_argument("--order-file", type=Path, default=None, help="同上，从文本文件读（忽略换行与空白）")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--inset", type=float, default=0.0)
    args = ap.parse_args(argv)

    from PIL import Image

    m = re.match(r"^\s*(\d+)\s*[xX×]\s*(\d+)\s*$", args.grid)
    if not m:
        ap.error("--grid 需要 COLSxROWS 格式，例如 6x5")
    cols, rows = int(m.group(1)), int(m.group(2))
    if args.order_file:
        raw = args.order_file.read_text(encoding="utf-8")
    elif args.order is not None:
        raw = args.order
    else:
        ap.error("需要 --order 或 --order-file")
    chars, seen = [], set()
    for c in raw:
        if c.isspace():
            continue
        if c not in seen:
            seen.add(c)
            chars.append(c)
    if not chars:
        ap.error("order 里没有字符")
    if len(chars) > cols * rows:
        ap.error("字符数 %d 超过网格容量 %d（%dx%d）" % (len(chars), cols * rows, cols, rows))

    im = Image.open(args.sheet).convert("RGBA")
    W, H = im.size
    cw, ch = W / cols, H / rows
    args.out.mkdir(parents=True, exist_ok=True)
    ix, iy = cw * args.inset, ch * args.inset
    items = []
    for i, c in enumerate(chars):
        r, k = divmod(i, cols)
        box = (int(round(k * cw + ix)), int(round(r * ch + iy)),
               int(round((k + 1) * cw - ix)), int(round((r + 1) * ch - iy)))
        name = "U+%04X.png" % ord(c) if ord(c) <= 0xFFFF else "U+%X.png" % ord(c)
        im.crop(box).save(str(args.out / name))
        items.append({"char": c, "file": name})
    (args.out / "glyphs.json").write_text(json.dumps({"glyphs": items}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "cells": len(items), "out": str(args.out), "cell": [round(cw), round(ch)]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())