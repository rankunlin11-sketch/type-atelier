# type-atelier · 双轨字体设计 Skill

一套面向 AI Agent 的字体设计技能包（Skill）：既能产出电影感中文艺术字 / 字标，也能把字形做成真正可安装的字体文件。

## 两条轨道

| 轨道 | 做什么 | 产物 |
|---|---|---|
| **A · 艺术字与字标** | 从 16 个成熟案例原文继承笔触、字形与构图，迁移到新文案；只提示词、不要求出图时交付完整提示词 | 透明背景 PNG + 完整提示词 |
| **B · 可安装字体文件** | PNG / SVG / 字形表 → 轮廓矢量 → 度量归一 → 编译字体 → 样张 → 校验 | `.ttf` / `.woff` / `.woff2` + `specimen.png` + 校验报告 |

## 目录

```
type-atelier/
├── SKILL.md                  # 技能入口：判轨道、两条流程、硬规则
├── portable-prompt.md        # 轨道 A 纯文本宿主的可复制调用词
├── manifest.json / provenance.json
├── references/               # 规则、索引、审美、font-build.md、font-critique.md
├── cases/                    # 16 个案例的逐字原文、迁移入口、摘录校验
├── assets/                   # 16 张案例参考图
├── scripts/
│   ├── build_font.py         # 字形 → TTF / WOFF / WOFF2
│   ├── make_specimen.py      # 渲染样张 PNG
│   ├── validate_font.py      # 表结构 / 名称 / 覆盖 / 度量 / 真实渲染校验
│   ├── slice_sheet.py        # 网格字形表切单字
│   └── validate_package.py   # 技能包自检
├── examples/demo-pixel/      # 原创 5×7 点阵示例字体 Demo Pixel
│   ├── font.json             # 构建配置
│   ├── glyphs/               # U+XXXX.png 字形源
│   ├── make_demo.py          # 生成字形源
│   └── dist/                 # DemoPixel-Regular.ttf/.woff/.woff2、specimen.png、报告
└── tests/                    # 验收范围与校验结果
```

## 快速开始（轨道 B）

```bash
python scripts/build_font.py --check                              # 查依赖
python scripts/build_font.py examples/demo-pixel/font.json --out-dir examples/demo-pixel/dist
python scripts/make_specimen.py examples/demo-pixel/dist/DemoPixel-Regular.ttf --out examples/demo-pixel/dist/specimen.png
python scripts/validate_font.py examples/demo-pixel/dist/DemoPixel-Regular.ttf --expect "A-Z0-9.!?- " --json-out examples/demo-pixel/dist/validate-report.json
python scripts/validate_package.py                                # 包自检（1201 项）
```

依赖：Python 3.10+、`fontTools`、`Pillow`、`numpy`、`opencv-python`（PNG 描摹用）；`brotli` 仅导出 WOFF2 需要。

## 示例字体 Demo Pixel

原创 5×7 点阵字形（A–Z、0–9、`! ? - .` + 空格），经本仓库 `build_font.py` 真实构建为 TrueType 字体，`validate_font.py` 校验通过，Windows GDI 可加载字体家族 `Demo Pixel`。以 CC0-1.0 发布，可自由复用。

## 校验状态

- `scripts/validate_package.py`：passed，1201 项（案例原文哈希、图片字节、索引一致性、链接、脚本语法、示例字体产物）
- `quick_validate.py`（skill-creator）：Skill is valid!
- 详见 `tests/validation.json` 与 `tests/v1-acceptance.md`

## 许可与说明

- 轨道 B 的脚本、`references/font-build.md`、`references/font-critique.md` 与示例字体 Demo Pixel 为本仓库原创；Demo Pixel 以 CC0-1.0 发布，可自由复用。
- 轨道 A 的 16 个案例文本、参考图、风格索引与审美文件随技能包提供，仅供风格参考与学习使用；对外转载或商用前请自行确认素材合规性。
- 验证边界：包校验通过不等于轨道 A 的生成效果已验收（`image_generation_tested: false`）。