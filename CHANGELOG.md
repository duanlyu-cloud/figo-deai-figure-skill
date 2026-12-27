# Release notes / 版本记录

## v1.1 · Scientific figure review / 论文配图审稿

**v1.1 补充指南**　[具体元素取材](skills/my-journal-figure-skill/references/physical_elements.md)覆盖作者实物素材、原始观测、经典论文子图和生成式单体示意。下载带 `-full.zip` 后缀的完整包即可使用。命令和配置格式保持不变。

**v1.1 guide update**　The `-full.zip` package includes [physical asset selection](skills/my-journal-figure-skill/references/physical_elements.md), illustration prompts and a print-size recognition check. CLI behavior and configuration are unchanged.

### 中文

- 新增离线命令 `review-figures`。用编译稿、单图 PDF、图注和公式定位词检查子图字母及公式的单次、重复和区间引用。可用 SHA-256 固定稿件版本。
- 核对 SVG 素材文件、实际用途与来源记录。通过 `claims_by_figure` 分开登记同一素材在不同图中的论断和支持程度。缺少证据时保留待核状态。
- 按印刷尺寸计算位图的有效 PPI。估算 SVG 填框裁切损失，提示未压缩 draw.io 文件中可能的标签旋转和公式基线差异。
- 区分技术检查与科学审稿。复核实测、仿真、生成图及示意图之间的边界，核对控制反馈、计量口径与例外条件。
- 保留原有绘图和导出命令。可运行 `python scripts/figure_cli.py --version` 核对安装版本。用新文件名保存每次离线审查结果。

详见[逐图审稿指南](skills/my-journal-figure-skill/references/reviewer.md)和[检查配置](skills/my-journal-figure-skill/references/review_spec.md)。审查命令不会联网检索文献，不对科学结论或许可作自动认定。

### English

- Add offline `review-figures` checks for caption labels, repeated equation references and ranges. Pin a submission by SHA-256 and use text anchors to locate equations.
- Match SVG asset files and usage to evidence records. Track different claims for a shared asset with `claims_by_figure`. Missing evidence remains open.
- Measure effective raster PPI at print size, estimate SVG slice loss and flag selected rotation and math baseline differences in uncompressed draw.io exports.
- Keep technical results separate from scientific review. Check evidence type, feedback paths, measurement definitions and exceptional cases.
- Keep the existing drawing and export commands. Check the installed version with `python scripts/figure_cli.py --version`. Choose a fresh output file for each offline review.

See the [review specification](skills/my-journal-figure-skill/references/review_spec.md). The offline command does not retrieve primary sources or determine scientific validity or reuse rights.

## v1.0.0

Initial release with editable SVG composition, optional Figo export, print preflight, crop tools and venue presets.
