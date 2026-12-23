# 轨道 B · 从字形到可安装字体

轨道 B 把一组字形（PNG / SVG / 字形表切片）变成真正可安装、可打字的字体文件。所有脚本在 `scripts/`，只用 `python` 运行。

## 产出

| 文件 | 说明 |
|---|---|
| `dist/<Name>-<Style>.ttf` | 主产物，TrueType 轮廓（glyf），可安装到 Windows / macOS |
| `dist/<Name>-<Style>.woff` | 网页字体，必出 |
| `dist/<Name>-<Style>.woff2` | 网页字体，需要 brotli；缺失时脚本会警告并跳过 |
| `dist/build-report.json` | 每个字的来源文件、advance、lsb、bbox、mode 与 warnings |
| `dist/specimen.png` | `make_specimen.py` 渲染的样张 |
| `dist/validate-report.json` | `validate_font.py` 的校验报告 |

`<Name>` 取 `file_stem`，未设时取去掉空格的 `family`。先查依赖：`python scripts/build_font.py --check`（需要 `fontTools`、`Pillow`、`numpy`、`opencv-python`；`brotli` 仅 WOFF2 需要）。

## 三种字形输入

### 1. 单字 PNG（`normalize: "em"` 或 `"crop"`）

- 透明底（alpha ≥ 128 记为墨）或浅底深字 / 深底浅字（Otsu 自动判断）都可。
- **文件命名用 `U+XXXX.png`**（如 `U+0041.png`）。Windows / macOS 文件系统不区分大小写，`A.png` 和 `a.png` 会互相覆盖。
- `em` 模式：每张图画布就是 em 方阵，所有字共用同一缩放；基线在画布高度 `baseline`（默认 0.88）处。适合代码绘制或统一模板产出的字形，能原样保留你画的比例。
- `crop` 模式：把每张图紧裁到墨迹后按字类归位，适合来源不统一的截图、切片、手写单字。

`crop` 模式的归位区间（字体单位，`bottom` → `top`）：

| 字类 | 判定 | 默认区间 |
|---|---|---|
| 大写字母、数字 | `A-Z`、`0-9` | 0 → `cap_height`（700） |
| 上伸部小写 | `b d f h i k l t` | 0 → `ascender_height`（740） |
| 下伸部小写 | `g j p q y` | −`descender_depth`（−200） → `x_height`（480） |
| 其他小写 | `a c e m n o r s u v w x z` | 0 → `x_height`（480） |
| 汉字等宽字符 | 码位大于 U+2E80 | `cjk_bottom`（−80） → `cjk_top`（800） |
| 其他符号 | 以上都不是 | 0 → `other_height`（480） |

单个字可用 `top` / `bottom` 覆盖默认区间（例如让逗号只占基线附近）：

```json
{"char": ",", "file": "U+002C.png", "bottom": -120, "top": 80}
```

### 2. 单字 SVG

- 只读 `<path d="...">`，忽略 `<g>` 的 transform、stroke、fill-rule 等；多个 path 会合并进同一个字形。
- `viewBox` 高度 = 1 em；`baseline` 比例决定基线在 viewBox 里的位置（默认 0.88，即 viewBox 顶部映射到 `ascender`）。
- 三次贝塞尔自动转二次（误差 1 单位），轮廓方向自动修正。适合用代码精确构造的几何字形。

### 3. 字形表 PNG → 切片

```bash
python scripts/slice_sheet.py sheet.png --grid 6x5 --order "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123" --out glyphs --inset 0.04
```

- 行优先切格，输出 `glyphs/U+XXXX.png` 与 `glyphs/glyphs.json`（`{"glyphs":[{"char","file"}]}`）。
- `--inset` 是每格四边裁掉的比例，用来去掉格线或小标签。切完后把 `glyphs.json` 里的 `glyphs` 数组并进 `font.json` 即可。
- 字形表必须字形完整、无标签、无跨格；有连笔或穿插的字标不要直接切。

## font.json 字段

```json
{
  "family": "Demo Pixel",
  "style": "Regular",
  "version": "1.000",
  "designer": "",
  "license": "",
  "copyright": "",
  "upm": 1000,
  "ascender": 880,
  "descender": -120,
  "line_gap": 0,
  "baseline": 0.88,
  "normalize": "em",
  "sidebearing": 40,
  "space_advance": 300,
  "cap_height": 700,
  "x_height": 480,
  "ascender_height": 740,
  "descender_depth": 200,
  "other_height": 480,
  "cjk_top": 800,
  "cjk_bottom": -80,
  "trace": {"epsilon": null, "min_area": 6},
  "file_stem": "",
  "ps_name": "",
  "weight_class": 400,
  "glyph_dir": "glyphs",
  "glyphs": [
    {"char": "A", "file": "U+0041.png"},
    {"char": "B", "file": "U+0042.png", "advance": 620, "lsb": 40},
    {"char": ",", "file": "U+002C.png", "bottom": -120, "top": 80}
  ]
}
```

| 字段 | 默认 | 说明 |
|---|---|---|
| `family` / `style` | — / Regular | 字体家族名与字形名，写入 name 表；`style: Regular` 时 fsSelection 取 REGULAR |
| `version` | 1.000 | 写入 name 表与 unique ID |
| `designer` / `license` / `copyright` | 空 | 非空才写入 name 表；来源许可是硬要求，别留空当没看见 |
| `upm` | 1000 | unitsPerEm。修改它时所有度量与 `top/bottom` 同步换算 |
| `ascender` / `descender` / `line_gap` | 880 / −120 / 0 | hhea 与 OS/2 的垂直度量 |
| `baseline` | 0.88 | em 模式与 SVG 的基线位置：从画布 / viewBox 顶部往下数的比例 |
| `normalize` | `"em"` | `em` 或 `crop`，见上 |
| `sidebearing` | 40 | 默认左右侧边距（字体单位）；自动 advance = 墨宽 + 2 × sidebearing |
| `space_advance` | 300 | 空格字符的 advance；未列空格时自动补 |
| `cap_height` / `x_height` / `ascender_height` / `descender_depth` / `other_height` | 700 / 480 / 740 / 200 / 480 | crop 模式的归位高度，同时写入 OS/2 的 sCapHeight / sxHeight |
| `cjk_top` / `cjk_bottom` | 800 / −80 | crop 模式对汉字等宽字符的默认区间 |
| `trace.epsilon` | null → `max(0.8, 0.0012 × 长边像素)` | 轮廓简化容差（像素），越大越省点、越丢细节 |
| `trace.min_area` | 6 | 小于该面积（像素²）的碎轮廓丢弃，用来去噪点 |
| `file_stem` | 空 → family 去空格 | 输出文件名前缀 |
| `ps_name` | 由 family+style 过滤非 ASCII | PostScript 名，只能用 `A-Za-z0-9-` |
| `weight_class` | 400 | OS/2 usWeightClass，字重不同要改（300/400/500/700…） |
| `glyph_dir` | `"."` | 字形文件相对 `font.json` 的基准目录；可为绝对路径 |
| `glyphs[].char` | — | 单个字符，必需，不可重复 |
| `glyphs[].file` | — | PNG / SVG 路径；`null` 或 `empty: true` 生成空字形（如空格） |
| `glyphs[].advance` / `lsb` | 自动 | 单字覆盖 advance（字宽）与左侧距 |
| `glyphs[].top` / `bottom` | 按字类 | crop 模式下覆盖归位区间（字体单位） |

不写 `"glyphs"` 里的空格也会自动补一个 `space` 字形；`.notdef` 自动生成一个 500 宽的空心方框。

## 命令

```bash
python scripts/build_font.py font.json --out-dir dist
python scripts/make_specimen.py dist/Family-Regular.ttf --out dist/specimen.png --text "样张文案"
python scripts/validate_font.py dist/Family-Regular.ttf --expect "A-Za-z0-9" --json-out dist/validate-report.json
python scripts/validate_package.py            # 只用于校验 skill 包本身
```

`validate_font.py --expect` 支持 `A-Z`、`a-z`、`0-9` 区间写法和单个字符（含汉字）；它会检查必需表、name、cmap、零宽空字形、负字宽、期望字符覆盖，并用 Pillow 逐字渲染确认真的出墨。

## 度量与设计约定（默认值）

- **em 方阵**：UPM 1000；上伸 880、下伸 −120。大写高 700、小写 x 高 480、上伸部到 740、下伸部到 −200；汉字字面约 860 并略低于基线 80（`cjk_bottom`）。
- **圆形出格（overshoot）**：圆顶、圆底、尖角（O、C、S、A、V 及对应汉字弧线）上下多出 8–20 单位，否则缩小时显小。
- **横细竖粗**：同一字里横画比竖画略细（约 0.85–0.95 倍），视觉上才等重。
- **字面与字距**：字距先按墨迹边缘给（默认左右各 40），别按字框；字母 I / i / l / . 这类窄字靠 advance 调整，不靠硬缩字面。并排看 `HOHO`、`nnnn`、`AVA`、`农农` 的字间空间是否均匀。
- **四个控制字先行**：拉丁先定 H、O、n、o（或 A、O、g、e）；汉字先定“永 / 国 / 一 / 口”或实际要用的最密、最疏两字。这几个没统一就不要铺全套。
- **字重一致**：同一套字形只有一种字重，`Regular` 就不要再混粗细；要更多字重需要分别备字形、分别构建，把 style 与 weight_class 写对。

## 轨道 A → B 的衔接

透明 PNG 艺术字可以按字符切出单字后走 `crop` 模式。注意：连笔、穿插、拖尾、飞白属于字标设计，不一定能干净拆成独立单字；出现粘连时如实说明，宁可只做其中能拆的字，也不要把相邻笔画一起描进一个字。

## 失败处理

| 现象 | 原因 | 处理 |
|---|---|---|
| `描摹后没有轮廓` | 图片过小、全透明、线条过细，或字与底色同色 | 放大字形到 ≥ 512px / em，检查 alpha 与底色；调低 `trace.min_area` |
| 字形有杂点、毛刺 | 阈值把纹理/阴影也当成墨 | 先清背景、二值化再喂；提高 `min_area`、降低 `epsilon` 精度；或改用 SVG |
| 字重忽粗忽细 | crop 模式把不同来源的字放到了不同尺度 | 统一来源重出；或改用 `em` 模式手工定比例 |
| `woff2 导出失败` | 缺 `brotli` | `pip install brotli`；或接受只用 ttf/woff 并如实说明 |
| 校验 `expected characters covered` 失败 | 缺字 | 按 `missing` 清单补字形；不能补就缩小声明字符集，别隐瞒 |
| 某个字糊成一团 | 位图分辨率太低或细节太多 | 换高分辨率源，或这个字改用 SVG 画 |

## 已知限制（交付时必须说清）

- 轨道 B 输出的是**无 hinting、无 kerning、无 OpenType 特性、单字重**的展示型 TrueType 字体；不是能直接扛长正文的成品字库。
- 位图描摹是折线轮廓（无曲线平滑），高分辨率 + 小 `epsilon` 才平滑；SVG 输入才有真正的贝塞尔曲线。
- 不做字体子集化、不做字号自适应、不做多语言 name 表。
- 不校验商标与字体名是否已被注册；交付给商用前由用户做名称与版权审查。