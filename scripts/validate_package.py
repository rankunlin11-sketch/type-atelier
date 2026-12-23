#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""type-atelier 技能包自检：案例库完整性 + 新增资源 + 示例字体产物 + 链接/语法。

用法:
    python validate_package.py            # 默认校验本 skill 根目录
    python validate_package.py --root <dir>

只做静态检查，不重新生成字体。示例字体是否“真的可用”以 validate_font.py 的渲染结果和
examples/demo-pixel/dist/validate-report.json 为准；本脚本只核对该报告存在且 ok=true。
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

VERSION = "1.0"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate(root: Path, archive: Path | None = None, source: Path | None = None):
    checks = []

    def check(ok, message):
        if not ok:
            raise ValueError(message)
        checks.append(message)

    root = root.resolve()
    root = root.resolve()
    md = root / "SKILL.md"
    check(md.is_file(), "SKILL.md exists")
    sk = md.read_text(encoding="utf-8")
    check(sk.startswith("---\n") and re.search(r"^name:\s*type-atelier\s*$", sk, re.M) is not None,
          "SKILL.md frontmatter name is type-atelier")
    check(re.search(r"^description:\s*\S+", sk, re.M) is not None, "SKILL.md has description")

    for required in ("references/font-build.md", "references/font-critique.md", "references/transfer.md",
                     "references/execution.md", "references/cases.md", "references/styles.md",
                     "scripts/build_font.py", "scripts/make_specimen.py", "scripts/validate_font.py",
                     "scripts/slice_sheet.py", "portable-prompt.md", "manifest.json", "provenance.json"):
        check((root / required).is_file(), "required file: " + required)

    # ---------------- 16 案例库 ----------------
    m = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    expected = [f"C{i:03d}" for i in range(1, 18) if i != 12]
    actual = [c["id"] for c in m["cases"]]
    check(m["case_count"] == 16 and actual == expected, "16 unique cases with original numbering")
    check(sorted(p.name for p in (root / "cases").iterdir()) == expected, "Case directories match registry")
    check(sorted(p.stem for p in (root / "assets").iterdir()) == expected, "16 images match case registry")
    bodies = []
    source_text = source.read_text(encoding="utf-8") if source else None
    for c in m["cases"]:
        for field in ["prompt", "profile", "audit", "image"]:
            p = (root / c[field]).resolve()
            check(root in p.parents and p.is_file(), f'{c["id"]} {field} exists')
        text = (root / c["prompt"]).read_text(encoding="utf-8")
        body = text.split("<!-- EXCERPT START -->\n", 1)[1].split("\n<!-- EXCERPT END -->", 1)[0]
        a = json.loads((root / c["audit"]).read_text(encoding="utf-8"))
        check(digest(body.encode()) == c["excerpt_sha256"] == a["excerpt_sha256"]
              and len(body) == c["excerpt_characters"], f'{c["id"]} excerpt hash matches')
        cursor = 0
        previous_end = -1
        for i, seg in enumerate(a["segments"]):
            sep = "" if i == 0 else seg["separator_before"]
            check(body[cursor:cursor + len(sep)] == sep, f'{c["id"]} segment separator {i}')
            cursor += len(sep)
            n = seg["end"] - seg["start"]
            s = body[cursor:cursor + n]
            check(seg["start"] >= previous_end and n > 0 and digest(s.encode()) == seg["sha256"],
                  f'{c["id"]} retained segment {i} intact and ordered')
            if source_text is not None:
                check(s == source_text[seg["start"]:seg["end"]], f'{c["id"]} source segment {i} verbatim')
            previous_end = seg["end"]
            cursor += n
        check(cursor == len(body), f'{c["id"]} all excerpt characters accounted for')
        check(not re.search(r"2\s*版|3\s*[:：]\s*4|摄影|胶片|失焦|FRAGMENTS OF POETRY|MIDSUMMER CHAPTER|篆刻印章", body),
              f'{c["id"]} removed non-typography directives absent')
        bodies.append(body)
    check(len(set(bodies)) == 16, "16 distinct typography excerpts")

    styles = json.loads((root / "references/styles.json").read_text(encoding="utf-8"))
    expected_styles = ["S001-A", "S001-B", "S001-C", "S002", "S003-A", "S003-B", "S004", "S005", "S006", "S007", "S008"]
    check(styles["style_count"] == 11 and [s["id"] for s in styles["styles"]] == expected_styles,
          "11 style IDs preserved")
    pairs = [(cid, s["id"]) for s in styles["styles"] for cid in s["cases"]]
    check(collections.Counter(cid for cid, _ in pairs) == collections.Counter(expected),
          "All cases assigned exactly once in primary style index")
    check(dict(pairs) == {c["id"]: c["style"] for c in m["cases"]}, "Style and case machine indices agree")
    human_case_table = (root / "references/cases.md").read_text(encoding="utf-8")
    human_style_table = (root / "references/styles.md").read_text(encoding="utf-8")
    case_rows = re.findall(r"^\| (C\d{3}) \|", human_case_table, re.M)
    style_rows = re.findall(r"^\| (S\d{3}(?:-[A-Z])?) \|", human_style_table, re.M)
    check(case_rows == expected and style_rows == expected_styles, "Human indices agree with machine indices")
    for c in m["cases"]:
        row = next(line for line in human_case_table.splitlines() if line.startswith("| " + c["id"] + " |"))
        check(f'| {c["style"]} |' in row and c["prompt"] in row and c["image"] in row,
              f'{c["id"]} human case row agrees')
    for s in styles["styles"]:
        row = next(line for line in human_style_table.splitlines() if line.startswith("| " + s["id"] + " |"))
        check(re.findall(r"\[(C\d{3})\]", row) == s["cases"], f'{s["id"]} human style row agrees')

    # ---------------- 链接 / 引用 / 符号链接 ----------------
    for p in sorted(root.rglob("*")):
        if ".git" in p.relative_to(root).parts:
            continue
        check(not p.is_symlink(), "No symlink: " + p.relative_to(root).as_posix())
        if not p.is_file() or p.suffix not in {".md", ".json", ".py"}:
            continue
        text = p.read_text(encoding="utf-8")
        if p.name != "validate_package.py":
            check(not (set(re.findall(r"\bC\d{3}\b", text)) - set(expected)),
                  "Only active case IDs in " + p.relative_to(root).as_posix())
        if p.suffix == ".md":
            for target in re.findall(r"\]\(([^)]+)\)", text):
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                    continue
                target = target.split("#", 1)[0]
                path = (p.parent / target).resolve()
                check((root == path or root in path.parents) and path.exists(),
                      f"Local link resolves: {p.relative_to(root).as_posix()} -> {target}")

    # ---------------- 参考文件完整性 ----------------
    provenance = json.loads((root / "provenance.json").read_text(encoding="utf-8"))
    for name, h in provenance["review_files_sha256"].items():
        check(digest((root / "references" / name).read_bytes()) == h, f"Review reference preserved: {name}")
    for name, h in provenance["images"].items():
        check(digest((root / name).read_bytes()) == h, f"Reference image preserved: {name}")

    # ---------------- 脚本语法 ----------------
    import py_compile
    for py in sorted((root / "scripts").glob("*.py")):
        try:
            py_compile.compile(str(py), doraise=True, cfile=str(root / ".pycheck.tmp"))
            checks.append("script compiles: " + py.name)
        finally:
            tmp = root / ".pycheck.tmp"
            if tmp.exists():
                tmp.unlink()
    for py in sorted((root / "examples").rglob("*.py")):
        py_compile.compile(str(py), doraise=True, cfile=str(root / ".pycheck.tmp"))
        checks.append("example compiles: " + py.name)
        tmp = root / ".pycheck.tmp"
        if tmp.exists():
            tmp.unlink()

    # ---------------- 示例字体产物 ----------------
    demo = root / "examples/demo-pixel"
    for f in ("font.json", "glyphs/U+0041.png", "dist/DemoPixel-Regular.ttf", "dist/DemoPixel-Regular.woff",
              "dist/DemoPixel-Regular.woff2", "dist/specimen.png", "dist/validate-report.json", "dist/build-report.json"):
        check((demo / f).is_file(), "demo artifact: " + f)
    vr = json.loads((demo / "dist/validate-report.json").read_text(encoding="utf-8"))
    check(vr.get("ok") is True and vr.get("errors") == [], "demo validate report ok")
    check(vr.get("glyph_count", 0) >= 42, "demo glyph count >= 42")
    br = json.loads((demo / "dist/build-report.json").read_text(encoding="utf-8"))
    check(set(br.get("outputs", {})) >= {"ttf", "woff", "woff2"}, "demo built ttf+woff+woff2")
    check("normalize" in br and br.get("upm") == 1000, "demo build report has metrics")

    result = {
        "version": VERSION,
        "status": "passed",
        "case_count": 16,
        "image_count": 16,
        "style_count": 11,
        "checks_passed": len(checks),
        "demo_font_validated": True,
        "source_verbatim_checked": source_text is not None,
        "image_generation_tested": False,
        "font_file_generation_tested": True,
    }
    if archive:
        check(archive.stat().st_size < 20_000_000, "ZIP strictly below 20 MB decimal")
        with zipfile.ZipFile(archive) as z:
            check(z.testzip() is None, "ZIP CRC integrity passed")
            names = z.namelist()
            check(len(names) == len(set(names)), "ZIP contains no duplicate member names")
            flat_layout = "SKILL.md" in names
            prefix = "" if flat_layout else root.name + "/"
            expected_names = sorted(prefix + p.relative_to(root).as_posix()
                                    for p in root.rglob("*") if p.is_file())
            check(sorted(names) == expected_names, "ZIP contains exactly release files")
            for name in names:
                check(not PurePosixPath(name).is_absolute() and ".." not in PurePosixPath(name).parts,
                      "ZIP member path safe: " + name)
                rel = PurePosixPath(name) if flat_layout else PurePosixPath(name).relative_to(root.name)
                check(z.read(name) == (root / str(rel)).read_bytes(), "ZIP bytes match: " + name)
        result.update(zip_bytes=archive.stat().st_size, zip_sha256=digest(archive.read_bytes()),
                      zip_members=len(names), checks_passed=len(checks))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--zip", type=Path, dest="archive")
    parser.add_argument("--source", type=Path, help="Optional original user source for verbatim comparison")
    args = parser.parse_args()
    try:
        print(json.dumps(validate(args.root, args.archive, args.source), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, IndexError, OSError, zipfile.BadZipFile, SyntaxError) as exc:
        print("Validation failed: " + str(exc), file=sys.stderr)
        sys.exit(1)