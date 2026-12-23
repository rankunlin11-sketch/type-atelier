---
name: type-atelier
description: 双轨字体设计。轨道 A：从 16 个成熟案例原文继承笔触、字形与构图，创作电影感中文艺术手写字、字标与透明背景艺术字（含原文迁移、风格复用与修订）。轨道 B：把字形（PNG/SVG/字形表）矢量化为可安装的 TTF/WOFF/WOFF2 字体文件，并渲染样张、执行校验。当用户提到字体设计、艺术字、字标、做一套字体、造字、字形、字库、手写字体、TTF/WOFF 或电影感字体时使用；不用于普通排版或仅挑选现成字体。
---

# type-atelier · 双轨字体设计

字体设计先定交付物：一张字图，还是一套能装进电脑打字的字体文件。两条轨道共享设计依据与评审，也可以 A → B 串联。

## 选轨道

| 用户要的 | 轨道 | 产出 |
|---|---|---|
| 标题字、字标、诗歌字、海报艺术字 | A 艺术字成图 | 透明背景 PNG + 完整提示词 |
| 能安装 / 能打字 / 能上网页的字体 | B 字体文件 | .ttf / .woff / .woff2 + specimen.png + build-report.json |
| 先出字形、再做成字体 | A → B | 先按轨道 A 成图，再逐字切片交给轨道 B |

用户只说“设计一套字体”而没有说明形态时，先问清要 A 还是 B。只有明确要字体文件才走 B，不要把艺术字图当字体文件交付。

## 轨道 A · 艺术字与字标（原文继承）

1. 锁定用户文案：标点、大小写、重复字、读序；分行拼接后必须与原文一致。旧案例文案是范例，不是输出内容。
2. 读 [迁移规则](references/transfer.md)，从 [16 案例索引](references/cases.md) 或 [11 风格索引](references/styles.md) 选一个主案例，完整读对应 `cases/Cxxx/original-prompt.md` 原文。不得用索引摘要、风格名代替原文。
3. 按三类迁移组织提示词：保留（工具、笔重、飞白、连笔机制、负面限制）/ 适配（按新字实际结构重写逐字设计）/ 自主（颜色、比例、分行、留白）。
4. 用当前可用图像工具生成，默认真实透明背景；用户只要提示词时直接交付提示词（模板见 [portable-prompt.md](portable-prompt.md)）。
5. 按 [critique.md](references/critique.md) 查看实际成品，分别报告文字 / 风格 / 审美 / 透明状态；未看图不得称通过。

执行细节与平台降级见 [execution.md](references/execution.md)；审美依据见 [aesthetics.md](references/aesthetics.md)、[composition.md](references/composition.md)、[layout.md](references/layout.md)、[chinese-typography.md](references/chinese-typography.md)、[color-quality.md](references/color-quality.md)。

## 轨道 B · 可安装字体文件

1. **定 brief**：用途（标题 / 正文 / 像素 / 手写）、字符集（拉丁大小写、数字、符号、指定汉字）、字重、风格关键词、参考图或手写稿。先把字符清单写死，后面按清单验收。
2. **备字形**（选一）：
   - 单字 PNG：`normalize: "em"`（画布即 em 方阵、基线在 `baseline` 比例处）或 `"crop"`（紧裁后按字类自动归位，适合来源不齐的字形）；
   - 单字 SVG：只用 `<path d>`，viewBox 高度 = 1 em；
   - 字形表 PNG：`python scripts/slice_sheet.py sheet.png --grid 6x5 --order "..." --out glyphs` 先切格。
   规范与字段表见 [font-build.md](references/font-build.md)。
3. **构建**：写 `font.json`，运行 `python scripts/build_font.py font.json --out-dir dist`，得到 `.ttf`、`.woff`、`.woff2` 与 `build-report.json`；依赖缺失先跑 `python scripts/build_font.py --check`。
4. **样张**：`python scripts/make_specimen.py dist/Family-Regular.ttf --out dist/specimen.png`，先看样张再交付。
5. **校验**：`python scripts/validate_font.py dist/Family-Regular.ttf --expect "A-Za-z0-9" --json-out dist/validate-report.json`，再按 [font-critique.md](references/font-critique.md) 报告。

硬规则：

- 没跑 `validate_font.py` 或结果 `ok: false` 时不得称“字体可用”。
- 缺 brotli 只出了 ttf/woff、缺字、缺字重，都要如实列出。
- 不复制、不改造受版权保护的商业字体轮廓；不冒用已有字体家族名；`license` 字段如实写明来源。
- 像素描摹字形无 hinting、无 kerning，是展示字形；小字号正文效果须另行验证。

可跑的完整示例：[examples/demo-pixel/font.json](examples/demo-pixel/font.json)（原创 5×7 像素字形 → DemoPixel-Regular.ttf/.woff/.woff2 + 样张）。

## 文件入口

- [references/transfer.md](references/transfer.md)：轨道 A 的原文继承与三类迁移。
- [references/cases.md](references/cases.md)、[references/styles.md](references/styles.md)、[references/styles.json](references/styles.json)、[manifest.json](manifest.json)：16 案例与 11 风格索引。
- [references/font-build.md](references/font-build.md)：轨道 B 字形输入规范、度量约定、font.json 字段、脚本用法与失败处理。
- [references/font-critique.md](references/font-critique.md)：轨道 B 成品评审与报告口径。
- [references/execution.md](references/execution.md)、[portable-prompt.md](portable-prompt.md)：轨道 A 跨平台执行与可复制调用文本。
- [references/review-use.md](references/review-use.md)、[aesthetics.md](references/aesthetics.md)、[critique.md](references/critique.md)、[composition.md](references/composition.md)、[layout.md](references/layout.md)、[chinese-typography.md](references/chinese-typography.md)、[color-quality.md](references/color-quality.md)：评审依据。
- [references/sources.md](references/sources.md)：内容说明与验证边界。
- [scripts/validate_package.py](scripts/validate_package.py)：技能包自检（`python scripts/validate_package.py`）。