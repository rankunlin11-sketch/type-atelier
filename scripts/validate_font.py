#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""type-atelier · 轨道 B 校验：表结构、字名、覆盖、度量 + 真实渲染。

用法:
    python validate_font.py dist/Family-Regular.ttf --expect "A-Za-z0-9" --json-out report.json
退出码 0 = 全部通过；1 = 有错误。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def expand_expect(spec: str):
    out = []
    i = 0
    while i < len(spec):
        if i + 2 < len(spec) and spec[i + 1] == "-" and ord(spec[i]) < ord(spec[i + 2]):
            out.extend(chr(c) for c in range(ord(spec[i]), ord(spec[i + 2]) + 1))
            i += 3
        else:
            out.append(spec[i])
            i += 1
    seen, res = set(), []
    for c in out:
        if c not in seen:
            seen.add(c)
            res.append(c)
    return res


def validate(path: Path, expect_chars):
    errors, warnings, checks = [], [], []

    def ok(cond, msg):
        if cond:
            checks.append(msg)
        else:
            errors.append(msg)
        return cond

    from fontTools.ttLib import TTFont
    from fontTools.pens.boundsPen import BoundsPen
    from PIL import Image, ImageDraw, ImageFont

    font = TTFont(str(path))
    required = ["cmap", "head", "hhea", "hmtx", "maxp", "name", "OS/2", "post", "glyf", "loca"]
    ok(all(t in font for t in required), "required tables present: " + ",".join(required))
    upm = font["head"].unitsPerEm
    order = font.getGlyphOrder()
    cmap = font.getBestCmap() or {}
    gs = font.getGlyphSet()
    names = {nid: font["name"].getDebugName(nid) for nid in (1, 2, 4, 6)}

    ok(bool(names.get(1)), "name ID 1 family present")
    ok(bool(names.get(2)), "name ID 2 style present")
    ok(bool(names.get(6)), "name ID 6 PostScript name present")
    ok(bool(cmap), "cmap non-empty (%d mappings)" % len(cmap))
    ok(upm in (1000, 1024, 2048, 4096), "unitsPerEm = %d" % upm)

    # 度量与轮廓
    empty_or_zero = []
    neg = []
    bounds_report = {}
    for name in order:
        adv, lsb = font["hmtx"][name]
        bp = BoundsPen(gs)
        try:
            gs[name].draw(bp)
            b = bp.bounds
        except Exception:
            b = None
        bounds_report[name] = None if b is None else [round(v, 1) for v in b]
        if name != ".notdef" and b is None and adv <= 0:
            empty_or_zero.append(name)
        if adv < 0:
            neg.append(name)
    ok(not empty_or_zero, "no zero-advance empty glyphs (%d checked)" % len(order))
    ok(not neg, "no negative advances")

    # 覆盖
    missing = [c for c in expect_chars if ord(c) not in cmap]
    ok(not missing, "expected characters covered (%d/%d)" % (len(expect_chars) - len(missing), len(expect_chars)))
    if missing:
        warnings.append("missing chars: " + " ".join("U+%04X" % ord(c) for c in missing[:40]))

    # 真实渲染
    render_fail = []
    px = 64
    fnt = ImageFont.truetype(str(path), px)
    for c in expect_chars:
        if ord(c) not in cmap or c == " ":
            continue
        try:
            im = Image.new("L", (px * 2, px * 2), 0)
            d = ImageDraw.Draw(im)
            d.text((px // 2, px // 2), c, font=fnt, fill=255)
            if im.getbbox() is None:
                render_fail.append("U+%04X" % ord(c))
        except Exception:
            render_fail.append("U+%04X" % ord(c))
    ok(not render_fail, "every expected glyph renders ink at %dpx" % px)
    if render_fail:
        warnings.append("render failures: " + " ".join(render_fail[:40]))

    asc, desc = font["hhea"].ascent, font["hhea"].descent
    result = {
        "font": path.name,
        "ok": not errors,
        "checks_passed": len(checks),
        "errors": errors,
        "warnings": warnings,
        "family": names.get(1), "style": names.get(2), "full_name": names.get(4), "ps_name": names.get(6),
        "units_per_em": upm, "ascender": asc, "descender": desc,
        "os2_x_height": getattr(font["OS/2"], "sxHeight", None),
        "os2_cap_height": getattr(font["OS/2"], "sCapHeight", None),
        "glyph_count": len(order), "cmap_count": len(cmap),
        "expected_count": len(expect_chars), "missing": ["U+%04X" % ord(c) for c in missing],
        "sample_bounds": {k: bounds_report[k] for k in list(bounds_report)[:8]},
    }
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("font", type=Path)
    ap.add_argument("--expect", default="", help="需要覆盖的字符；支持 A-Z、a-z、0-9 这类区间写法")
    ap.add_argument("--json-out", type=Path, default=None)
    args = ap.parse_args(argv)
    chars = expand_expect(args.expect) if args.expect else []
    result = validate(args.font, chars)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.json_out:
        args.json_out.write_text(text, encoding="utf-8")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())