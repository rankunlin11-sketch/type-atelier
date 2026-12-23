# type-atelier v1.0 验收范围

## 已做（可复现）

- **案例与参考文件**：16 案例逐字摘录与 `manifest.json` / `extraction.json` 哈希一致；16 张参考图与 `provenance.json` 哈希一致；11 风格索引与案例/机器索引一致；6 篇审美文件与 `provenance.json` 哈希一致。
- **SKILL.md**：通过 skill-creator-for-work 的 `quick_validate.py`（frontmatter、命名、description 长度与触发词）。
- **轨道 B 示例字体**：`examples/demo-pixel` 由 `make_demo.py` 生成 40 个原创 5×7 点阵字形；`build_font.py` 构建出 42 个字形（含 `.notdef` 与空格）的 `DemoPixel-Regular.ttf` / `.woff` / `.woff2`；`validate_font.py --expect "A-Z0-9.!?- "` 10 项全部通过；`make_specimen.py` 渲染 `specimen.png` 并已目视检查；Windows GDI `PrivateFontCollection` 可加载字体家族 `Demo Pixel`；woff / woff2 用 fontTools 回读字形数与 cmap 一致。
- **制作期冒烟测试（不随包）**：`em` 模式透明 PNG、`crop` 模式紧裁 PNG、`slice_sheet.py` 4×2 切格、SVG 轮廓（带孔洞）、中文汉字 `crop` 模式（春、茶）均完成构建、`validate_font.py` 通过并渲染样张检查。
- **包自检**：`python scripts/validate_package.py` 通过，结果见 `tests/validation.json`。

## 未做（不得据此宣称）

- 未调用任何图像生成；轨道 A 的成图效果、文字准确性与透明底均未验收（`image_generation_tested: false`）。
- 未把字体安装进系统字体目录，未在 Office / 浏览器 / 设计软件中实测显示。
- 未做 kerning、hinting、多字重、长正文排版、小字号可读性测试。
- 未对真实手写照片、AI 生成字形表或艺术字截图做端到端质量验收；示例字体结果不代表任意输入。