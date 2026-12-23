#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""type-atelier · 轨道 B：把字形构建成可安装的 TTF / WOFF / WOFF2。

用法:
    python build_font.py font.json --out-dir dist
    python build_font.py --check

输入字形支持:
    *.png / *.jpg   —— 位图描摹（normalize: "em" 或 "crop"）
    *.svg           —— 读取 <path d="..."> 轮廓（viewBox 高度 = 1 em）
字段说明见 references/font-build.md。
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

DEFAULTS = {
    "family": "Untitled Font",
    "style": "Regular",
    "version": "1.000",
    "designer": "",
    "license": "",
    "copyright": "",
    "upm": 1000,
    "ascender": 880,
    "descender": -120,
    "line_gap": 0,
    "baseline": 0.88,          # em 模式：基线在画布高度的位置（从顶部算的比例）
    "normalize": "em",         # em: 画布即 em 方阵；crop: 紧裁后按字类归位
    "sidebearing": 40,
    "space_advance": 300,
    "cap_height": 700,
    "x_height": 480,
    "ascender_height": 740,
    "descender_depth": 200,
    "other_height": 480,
    "cjk_top": 800,
    "cjk_bottom": -80,
    "trace": {"epsilon": None, "min_area": 6},
}

X_HEIGHT_CHARS = set("acemnorsuvwxz")
ASCENDER_CHARS = set("bdfhiklt")
DESCENDER_CHARS = set("gjpqy")


# ----------------------------------------------------------------------------
# 依赖检查
# ----------------------------------------------------------------------------
def check_deps():
    status = {}
    for mod in ("fontTools", "PIL", "numpy", "cv2", "brotli"):
        try:
            m = __import__(mod)
            status[mod] = getattr(m, "__version__", "ok")
        except Exception as exc:  # pragma: no cover - 环境相关
            status[mod] = "MISSING: %s" % exc
    status["ok_for_png"] = all(not str(status[k]).startswith("MISSING") for k in ("fontTools", "PIL", "numpy", "cv2"))
    status["woff2"] = not str(status["brotli"]).startswith("MISSING")
    return status


# ----------------------------------------------------------------------------
# 工具函数
# ----------------------------------------------------------------------------
def glyph_name_for(ch: str) -> str:
    from fontTools.agl import AGL2UV

    uv = ord(ch)
    for name, code in AGL2UV.items():
        if code == uv:
            return name
    if uv <= 0xFFFF:
        return "uni%04X" % uv
    return "u%X" % uv


def ps_name_for(cfg: dict) -> str:
    explicit = cfg.get("ps_name")
    if explicit:
        return re.sub(r"[^A-Za-z0-9-]", "", explicit)
    raw = (str(cfg["family"]) + "-" + str(cfg["style"]))
    cleaned = re.sub(r"[^A-Za-z0-9-]", "", raw)
    return cleaned or "FontDesignFont"


def signed_area(points) -> float:
    s = 0.0
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2.0


def zone_for(ch: str, cfg: dict, g: dict):
    """crop 模式：返回 (bottom, top)，字体单位。"""
    explicit_top = g.get("top")
    explicit_bottom = g.get("bottom")
    if explicit_top is not None and explicit_bottom is not None:
        return float(explicit_bottom), float(explicit_top)
    o = ord(ch)
    if o > 0x2E80:  # CJK 及更宽的字符
        top, bottom = cfg["cjk_top"], cfg["cjk_bottom"]
    elif ("A" <= ch <= "Z") or ("0" <= ch <= "9"):
        top, bottom = cfg["cap_height"], 0.0
    elif ch in ASCENDER_CHARS:
        top, bottom = cfg["ascender_height"], 0.0
    elif ch in DESCENDER_CHARS:
        top, bottom = cfg["x_height"], -float(cfg["descender_depth"])
    elif ch in X_HEIGHT_CHARS:
        top, bottom = cfg["x_height"], 0.0
    else:
        top, bottom = cfg["other_height"], 0.0
    if explicit_top is not None:
        top = explicit_top
    if explicit_bottom is not None:
        bottom = explicit_bottom
    return float(bottom), float(top)


# ----------------------------------------------------------------------------
# 位图 → 轮廓
# ----------------------------------------------------------------------------
def load_mask(path: Path):
    import numpy as np
    import cv2
    from PIL import Image

    im = Image.open(path)
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        rgba = im.convert("RGBA")
        alpha = np.array(rgba)[:, :, 3]
        if int(alpha.min()) < 250:
            return (alpha >= 128).astype(np.uint8) * 255
        im = rgba
    if im.mode != "L":
        im = im.convert("L")
    g = np.array(im)
    tval, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    border = np.concatenate([g[0, :], g[-1, :], g[:, 0], g[:, -1]])
    if float(np.median(border)) < 128:
        mask = (g > tval).astype(np.uint8) * 255   # 深底浅字
    else:
        mask = (g < tval).astype(np.uint8) * 255   # 浅底深字
    return mask


def trace_mask(mask, epsilon: float, min_area: float):
    """返回 [{'points': [(x_px, y_px), ...], 'hole': bool}]，像素坐标（y 向下）。"""
    import cv2

    contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hierarchy is None:
        return []
    hier = hierarchy[0]
    out = []
    for i, cnt in enumerate(contours):
        if cv2.contourArea(cnt) < min_area:
            continue
        approx = cv2.approxPolyDP(cnt, epsilon, True).reshape(-1, 2)
        if len(approx) < 3:
            continue
        out.append({"points": [(float(x), float(y)) for x, y in approx], "hole": hier[i][3] != -1})
    return out


def contours_to_glyph(contours_font):
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    pen = TTGlyphPen(None)
    for c in contours_font:
        pts = [(round(x), round(y)) for x, y in c["points"]]
        # 去掉四舍五入后的重复点
        cleaned = []
        for p in pts:
            if not cleaned or p != cleaned[-1]:
                cleaned.append(p)
        if len(cleaned) > 1 and cleaned[0] == cleaned[-1]:
            cleaned.pop()
        if len(cleaned) < 3:
            continue
        area = signed_area(cleaned)
        want_hole = c["hole"]
        if (want_hole and area < 0) or ((not want_hole) and area > 0):
            cleaned = cleaned[::-1]
        pen.moveTo(cleaned[0])
        for p in cleaned[1:]:
            pen.lineTo(p)
        pen.closePath()
    return pen.glyph()


def raster_glyph(path: Path, cfg: dict, g: dict, ch: str):
    import numpy as np

    mask = load_mask(path)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        raise ValueError("字形图片没有可见笔画（全透明或全白）：%s" % path)
    H, W = mask.shape
    eps_cfg = (cfg.get("trace") or {}).get("epsilon")
    epsilon = float(eps_cfg) if eps_cfg is not None else max(0.8, 0.0012 * max(H, W))
    min_area = float((cfg.get("trace") or {}).get("min_area", 6))
    raw = trace_mask(mask, epsilon, min_area)
    if not raw:
        raise ValueError("描摹后没有轮廓（线条过细或图片过小）：%s" % path)

    mode = (g.get("normalize") or cfg["normalize"]).lower()
    if mode == "em":
        s = cfg["upm"] / float(H)
        base_px = cfg["baseline"] * H
        contours_font = [
            {"points": [(x * s, (base_px - y) * s) for x, y in c["points"]], "hole": c["hole"]}
            for c in raw
        ]
    elif mode == "crop":
        x0, x1 = float(xs.min()), float(xs.max())
        y0, y1 = float(ys.min()), float(ys.max())
        bottom, top = zone_for(ch, cfg, g)
        s = (top - bottom) / max(1.0, (y1 - y0))
        contours_font = [
            {"points": [((x - x0) * s, bottom + (y1 - y) * s) for x, y in c["points"]], "hole": c["hole"]}
            for c in raw
        ]
    else:
        raise ValueError("未知 normalize 模式（应为 em 或 crop）：%s" % mode)

    fx = [p[0] for c in contours_font for p in c["points"]]
    fy = [p[1] for c in contours_font for p in c["points"]]
    xmin, xmax = min(fx), max(fx)
    lsb = float(g.get("lsb", cfg["sidebearing"]))
    dx = lsb - xmin
    contours_font = [
        {"points": [(x + dx, y) for x, y in c["points"]], "hole": c["hole"]} for c in contours_font
    ]
    advance = g.get("advance")
    if advance is None:
        advance = int(round(xmax + dx + lsb))
    glyph = contours_to_glyph(contours_font)
    bbox = (int(round(xmin + dx)), int(round(min(fy))), int(round(xmax + dx)), int(round(max(fy))))
    return glyph, int(advance), int(round(lsb)), bbox, mode


# ----------------------------------------------------------------------------
# SVG → 轮廓
# ----------------------------------------------------------------------------
def svg_glyph(path: Path, cfg: dict, g: dict):
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.svgLib.path import parse_path

    text = path.read_text(encoding="utf-8")
    root = ET.fromstring(text)
    vb = root.attrib.get("viewBox")
    if vb:
        nums = [float(v) for v in re.split(r"[,\s]+", vb.strip())]
        vy, vh = nums[1], nums[3]
    else:
        vy, vh = 0.0, float(cfg["upm"])
    ds = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag == "path" and el.attrib.get("d"):
            ds.append(el.attrib["d"])
    if not ds:
        raise ValueError("SVG 里没有可用的 <path d=...>：%s" % path)

    s = cfg["upm"] / vh
    base_font = cfg["baseline"] * cfg["upm"]

    # 第一遍：取边界
    bp = BoundsPen(None)
    for d in ds:
        parse_path(d, TransformPen(bp, (s, 0, 0, -s, 0, base_font - vy * s)))
    bounds = bp.bounds
    if not bounds:
        raise ValueError("SVG 路径没有轮廓：%s" % path)
    xmin, xmax = bounds[0], bounds[2]
    lsb = float(g.get("lsb", cfg["sidebearing"]))
    dx = lsb - xmin
    advance = g.get("advance")
    if advance is None:
        advance = int(round((xmax - xmin) + 2 * lsb))

    # 第二遍：画轮廓（三次贝塞尔 → 二次）
    ttpen = TTGlyphPen(None)
    cu2qu = Cu2QuPen(ttpen, max_err=1.0, reverse_direction=True)
    for d in ds:
        parse_path(d, TransformPen(cu2qu, (s, 0, 0, -s, dx, base_font - vy * s)))
    glyph = ttpen.glyph()
    bbox = (int(round(xmin + dx)), int(round(bounds[1])), int(round(xmax + dx)), int(round(bounds[3])))
    return glyph, int(advance), int(round(lsb)), bbox, "svg"


# ----------------------------------------------------------------------------
# .notdef
# ----------------------------------------------------------------------------
def build_notdef():
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    pen = TTGlyphPen(None)
    w, h = 500, 700
    t = 60
    outer = [(0, 0), (0, h), (w, h), (w, 0)]            # 顺时针（y 向上）
    inner = [(t, t), (w - t, t), (w - t, h - t), (t, h - t)]  # 逆时针
    for pts in (outer, inner):
        pen.moveTo(pts[0])
        for p in pts[1:]:
            pen.lineTo(p)
        pen.closePath()
    return pen.glyph()


# ----------------------------------------------------------------------------
# 主构建
# ----------------------------------------------------------------------------
def build(cfg_path: Path, out_dir: Path | None, formats):
    cfg = dict(DEFAULTS)
    cfg.update(json.loads(cfg_path.read_text(encoding="utf-8")))
    base = cfg_path.parent
    gdir = Path(cfg.get("glyph_dir", "."))
    if not gdir.is_absolute():
        gdir = base / gdir
    out_dir = Path(out_dir) if out_dir else (base / "dist")
    out_dir.mkdir(parents=True, exist_ok=True)

    glyph_defs = list(cfg.get("glyphs") or [])
    chars = [g["char"] for g in glyph_defs]
    if any(len(c) != 1 for c in chars):
        raise ValueError("glyphs[].char 必须是单个字符")
    if len(set(chars)) != len(chars):
        raise ValueError("glyphs 里有重复字符")
    if " " not in chars:
        glyph_defs.append({"char": " ", "empty": True})

    upm = int(cfg["upm"])
    glyph_order, cmap, metrics, glyf = [".notdef"], {}, {}, {}
    report_items, warnings = [], []

    nd = build_notdef()
    glyf[".notdef"] = nd
    metrics[".notdef"] = (500, 40)

    for g in glyph_defs:
        ch = g["char"]
        name = glyph_name_for(ch)
        if name in glyph_order:
            warnings.append("字形名冲突，已跳过 %r (%s)" % (ch, name))
            continue
        glyph_order.append(name)
        cmap[ord(ch)] = name
        if g.get("empty") or not g.get("file"):
            adv = int(g.get("advance", cfg["space_advance"] if ch == " " else 0))
            from fontTools.pens.ttGlyphPen import TTGlyphPen
            glyf[name] = TTGlyphPen(None).glyph()
            metrics[name] = (adv, 0)
            report_items.append({"char": ch, "glyph": name, "advance": adv, "lsb": 0, "bbox": None, "mode": "empty"})
            continue
        fpath = Path(g["file"])
        if not fpath.is_absolute():
            fpath = gdir / fpath
        if not fpath.is_file():
            raise FileNotFoundError("找不到字形文件：%s" % fpath)
        ext = fpath.suffix.lower()
        if ext == ".svg":
            glyph, adv, lsb, bbox, mode = svg_glyph(fpath, cfg, g)
        elif ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"):
            glyph, adv, lsb, bbox, mode = raster_glyph(fpath, cfg, g, ch)
        else:
            raise ValueError("不支持的格式：%s" % fpath.name)
        glyf[name] = glyph
        metrics[name] = (adv, lsb)
        report_items.append({"char": ch, "glyph": name, "file": fpath.name, "advance": adv, "lsb": lsb,
                             "bbox": list(bbox), "mode": mode})

    from fontTools.fontBuilder import FontBuilder

    family = cfg["family"]
    style = cfg["style"]
    ps = ps_name_for(cfg)
    version = str(cfg["version"])
    fb = FontBuilder(upm, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyf)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=int(cfg["ascender"]), descent=int(cfg["descender"]), lineGap=int(cfg.get("line_gap", 0)))
    name_strings = {
        "familyName": family,
        "styleName": style,
        "uniqueFontIdentifier": "%s;NONE;%s" % (version, ps),
        "fullName": ("%s %s" % (family, style)).strip(),
        "version": "Version %s" % version,
        "psName": ps,
    }
    for key, src in (("copyright", "copyright"), ("designer", "designer"), ("licenseDescription", "license")):
        if cfg.get(src):
            name_strings[key] = str(cfg[src])
    fb.setupNameTable(name_strings)
    fs_selection = 0x40 if style.lower() == "regular" else 0x00
    fb.setupOS2(
        version=4,
        sTypoAscender=int(cfg["ascender"]),
        sTypoDescender=int(cfg["descender"]),
        sTypoLineGap=int(cfg.get("line_gap", 0)),
        usWinAscent=int(cfg["ascender"]),
        usWinDescent=abs(int(cfg["descender"])),
        sxHeight=int(cfg["x_height"]),
        sCapHeight=int(cfg["cap_height"]),
        achVendID="NONE",
        fsType=0,
        fsSelection=fs_selection,
        usWeightClass=int(cfg.get("weight_class", 400)),
        usWidthClass=5,
        usDefaultChar=0,
        usBreakChar=32,
    )
    fb.setupPost()

    stem = "%s-%s" % (re.sub(r"\s+", "", str(cfg.get("file_stem", family))), style)
    outputs = {}
    formats = [f.strip().lower() for f in formats if f.strip()]
    ttf_path = out_dir / (stem + ".ttf")
    fb.save(str(ttf_path))
    outputs["ttf"] = ttf_path.name
    for fmt in formats:
        if fmt == "ttf":
            continue
        try:
            from fontTools.ttLib import TTFont
            f = TTFont(str(ttf_path))
            f.flavor = fmt
            out_path = out_dir / (stem + "." + fmt)
            f.save(str(out_path))
            outputs[fmt] = out_path.name
        except Exception as exc:  # brotli 缺失等
            warnings.append("%s 导出失败（%s）：%s" % (fmt, type(exc).__name__, exc))

    report = {
        "family": family, "style": style, "ps_name": ps, "version": version,
        "upm": upm, "ascender": int(cfg["ascender"]), "descender": int(cfg["descender"]),
        "normalize": cfg["normalize"], "glyph_count": len(glyph_order),
        "outputs": outputs, "warnings": warnings, "glyphs": report_items,
    }
    (out_dir / "build-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report, out_dir


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", nargs="?", type=Path, help="font.json 路径")
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--formats", default="ttf,woff,woff2")
    ap.add_argument("--check", action="store_true", help="只检查依赖与可用性")
    args = ap.parse_args(argv)
    if args.check:
        print(json.dumps(check_deps(), ensure_ascii=False, indent=2))
        return 0
    if not args.config:
        ap.error("缺少 font.json 路径（或用 --check）")
    report, out_dir = build(args.config, args.out_dir, args.formats.split(","))
    print(json.dumps({"ok": True, "out_dir": str(out_dir), "glyph_count": report["glyph_count"],
                      "outputs": report["outputs"], "warnings": report["warnings"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())