# 内容说明与验证边界

16 个案例的字体正文为与字体直接相关的逐字摘录，只做筛选，不概括、不润色；保留原段顺序，混合句采用片段摘取，空行仅用于分隔摘录。非字体内容不随包附带。

- `cases/`：每个案例的逐字摘录（`original-prompt.md`）、迁移入口（`visual-profile.md`）与摘录校验记录（`extraction.json`）；`manifest.json` 汇总 16 案例的编号、文案、主风格、摘录字数与 SHA-256。
- `assets/`：16 张整海报参考图，用于观察笔触、结体和字组关系；参考图不表示字体文字已经过生图测试验证，也不等于默认生成海报。
- `references/`：迁移、执行、风格索引与审美评审依据；审美文件用于诊断成品，不作为删减原文或限制逐字设计的前置命令。
- `provenance.json`：参考图与审美文件的 SHA-256 校验值，供 `scripts/validate_package.py` 校验文件完整性。

轨道 B 的脚本、`references/font-build.md`、`references/font-critique.md` 与 `examples/demo-pixel/` 为本技能新增；包结构校验通过不等于轨道 A 的生图效果已验收（`image_generation_tested: false`），轨道 B 的示例字体只代表该示例的输入与结果，不代表任意字形输入都被验证。