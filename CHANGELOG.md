# Release notes / 版本记录

## v1.3 · Production export hardening, plotting primitives & deeper visual audits

### 中文

- **生产级导出能力回流至 CLI**：新增 `export_utils.py`、`bundle-svg` 与 `repair-drawio` 命令。`gate-export` 默认自动修复 Figo 导出的 `.drawio`（加入锁定白底 `paper-extent`、将 `<tspan>` 上下标与斜/粗体转为 draw.io HTML、映射中英文字体、扩展内嵌 SVG 描边与箭头留白），支持 `--check-drawio` 逐标签渲染可见性核验、`--embed-svg` 生成单文件 Base64 内嵌 `.standalone.svg`，以及 `--pdf-version 1.5` 消除 XeTeX / pdfLaTeX 的 PDF 版本告警。
- **扩展 `contact-sheet` 审稿校样**：新增 `--grayscale`（灰度核验）、`--hide-text`（PyMuPDF 纯文字擦除的遮字辨识校样，完整保留矢量图元与位图）、`--side-by-side` 与 `--annotate` / `--labels` 并排对照能力。
- **`JournalCanvas` 轻量级科研绘图原语**：新增 `mini_axes`、`plot_line`、`plot_band`、`colorbar`、`scale_bar`、`legend_row`、`callout_leader`、`matrix_heatmap`。4 张可复现方法图均已接入新原语，并将公式中的 Unicode 上标字符（`²/⁺/ᵀ`）统一为衬线富文本跨度（`^{2}/^{+}/^{T}`）。
- **增强 `visual_review.py`、`review_figures.py` 与 `audit_pdf()`**：
  - 新增纯文字模块盒检测（`text_only_boxes`），避免 4 盒纯文字框图漏报；
  - 修正 `prose_units()` 对含 `× / = / →` 的短英文标签（如 `5 × 5 window`、`Step at k = 34`）误计 0 单位的问题；
  - 扩展 `crossings()` 支持三次/二次贝塞尔曲线，并按 PDF 绘制顺序识别文本背景白底胶囊遮罩；
  - 在 `compare_reference` 中增加长宽比偏移检测（`aspect_shift`）；
  - 统一 `plan.json` 与 `crops.json` 的证据类型与布尔确认别名（`measured`/`measurement`、`reused`/`paper`、`verified`/`source_checked`、`rights_checked`/`reuse_checked`），支持 `--svg` 交叉核验置入图像与子图字母；
  - `audit_pdf()` 区分正文拉丁字号与上下标字号，记录 `pdf_version` 与 `thresholds_source`，消除 `--profile` 隐式耦合；
  - `review_figures.py` 扩展支持行尾右对齐公式编号、`式(1)至式(4)` 区间、图号分图 `图 4(a)`、Nature 风格子图及 `caption_equation_refs` 图注公式核验。
- **精简 `SKILL.md`**：压缩 frontmatter 描述并增加任务-参考文档路由表，降低上下文开销。

### English

- **Upstreamed production export utilities**: Added `export_utils.py`, `bundle-svg`, and `repair-drawio`. `gate-export` now auto-repairs Figo `.drawio` exports (locked white `paper-extent`, HTML sub/sup/italic/bold math, native CJK/Latin font mapping, embedded SVG stroke/marker padding), optionally checks rendered label visibility (`--check-drawio`), packages base64 standalone SVGs (`--embed-svg`), and emits LaTeX-friendly PDF 1.5 (`--pdf-version 1.5`).
- **Enhanced `contact-sheet` proofs**: Added `--grayscale`, true text-only redaction `--hide-text`, `--side-by-side`, and `--annotate` / `--labels`.
- **Reusable `JournalCanvas` plotting primitives**: Added `mini_axes`, `plot_line`, `plot_band`, `colorbar`, `scale_bar`, `legend_row`, `callout_leader`, and `matrix_heatmap`, demonstrated in `examples/method_plates.py` with serif rich-span superscripts (`^{2}`, `^{+}`, `^{T}`).
- **Stronger offline audits**: Added `text_only_boxes` clutter detection, fixed `prose_units()` on English labels containing `× / = / →`, extended `crossings()` to Bezier curves while respecting opaque label masks, added `aspect_shift` in `compare_reference`, unified `plan.json` and `crops.json` evidence schemas with SVG/panel cross-checks, split body vs subscript Latin thresholds in `audit_pdf()`, and broadened `review_figures.py` equation/panel matching plus `caption_equation_refs`.
- **Slimmer `SKILL.md`**: Trimmed frontmatter description and added a task-to-reference routing table.

## v1.2 · Reference-led scientific figures / 从参考图到可复算的方法图

### 中文

- 增加场景、控制、实物证据和定量图四种可调整配置。参考指南按具体论文和图号说明可借鉴的构图关系。
- 新增 `learn-style`、`check-plan`、`visual-review` 三个离线命令。支持记录构图、逐模块核对来源、同宽复查新旧单图，以及将人工验收记录与最终 PDF 的 SHA-256 关联。
- 加强实体、算法与商标选材。按对象与作用核实照片、CAD、论文面板、实测和实际运行结果。外观示意须单独标识。输出中保留素材类别、相对路径与校验值。
- 新增 A*、滚动时域控制、Harris、LoRA 四种可编辑示例和间歇观测卡尔曼滤波算例。示例照片由 Lav Varshney 以 CC0 提供，出处见[说明](skills/my-journal-figure-skill/examples/data/NOTICE.md)。
- 保留 v1.1 稿件检查、原有九个命令与七个版芯预设。启用视觉配置后增加拉丁字母字号检查。无 Figo 的导出仍可交付 SVG，并明确报告未运行的 PDF 检查。

### English

- Added reference analysis, panel evidence plans and print-width comparisons. The four profiles measure clutter and revision drift. Final inspection is bound to the reviewed PDF.
- Added a method atlas, five primary figure references, source-aware SVG assets and independent examples for A*, receding-horizon control, Harris detection, LoRA and intermittent Kalman filtering.
- Kept existing commands, manuscript checks and presets. The opt-in visual gate reports unavailable checks when only the standalone SVG renderer is present.
- Install from `my-journal-figure-skill-v1.2.zip`. Download `figure-examples-v1.2.zip` for the rendered figures and numerical records.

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
