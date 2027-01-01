---
name: my-journal-figure-skill
description: >-
  Design, revise or peer-review bilingual scientific figures (architectures,
  control loops, mechanisms, multi-panel reviews) with reference transfer,
  editable SVG/draw.io, PDF <= 1.5 preflight and manuscript checks.
  论文配图、参考图拆解、经典算法可视化、文字密度复核、实物取材、文献溯源、图文核查与去 AI 化。Use a plotting library for pure data charts.
metadata:
  version: "1.3"
  upstream-baseline: "v1.0.0"
---

# Scientific figure design and peer review · v1.3

Work in the user's language. Keep manuscript, standalone art and skill versions distinct. Use the current compiled submission as the numbering authority when available; if it differs from a local draft, identify both and never combine numbering. Keep input files intact and write diagnostics/proposed edits to separate outputs.

## Task-to-reference routing

Load only the reference matching the current step:

| Task | Read first | Primary CLI |
|---|---|---|
| Peer-review existing figures | [reviewer.md](references/reviewer.md) | `review-figures`, `visual-review`, `contact-sheet` |
| Study a journal reference | [reference_styles.md](references/reference_styles.md) | `learn-style` |
| Source real hardware / scenes | [physical_elements.md](references/physical_elements.md) | `grid-sheet`, `crop-assets`, `matte-3d` |
| Visualize an algorithm / module | [algorithm_atlas.md](references/algorithm_atlas.md), [visual_grammar.md](references/visual_grammar.md) | `check-plan` |
| Compose & export editable art | [venue_presets.json](references/venue_presets.json), [examples/README.md](examples/README.md) | `gate-export`, `bundle-svg`, `repair-drawio` |
| Audit clutter, drift & print QA | [visual_review.md](references/visual_review.md) | `visual-review`, `preflight-pdf`, `contact-sheet` |
| Verify manuscript & asset ledger | [review_spec.md](references/review_spec.md), [provenance_template.md](references/provenance_template.md) | `review-figures`, `report` |

## Choose the task

- **Review existing work** — inspect the rendered figure, caption, surrounding text and cited evidence (plus sibling figures for paper-wide consistency). Limit the verdict to artwork and rank concrete edits. Never redraw, upload or edit manuscript sources solely because a review was requested.
- **Create or revise** — establish a one-sentence claim traced to manuscript text, derivation or data. Sketch the smallest representation expressing the claim, preserve the user's editable tools where practical, then run the checks below.
- **Check files** — a machine check covers only the tests it ran. Missing inputs, unreadable labels, fallback exports or unchecked sources stay explicitly unresolved.

## Reference-led design & revision

1. **找视觉主线。** 有参考图时先提取视角、主次、真实输入、状态变化、输出、反馈与公式位置；逐子图选定主任务并独立设计版式，未经核实不复用原图或商标。
2. **先准备图证。** 逐模块优先采用实测或真实仿真输出、可复用的经典论文子图、忠实结构改绘或定义式；删除品牌标志后算法作用仍须可读。实体优先作者实拍、观测、CAD 与顶刊原图，缺外观示意时再按规范补单体生成图并披露，严禁用生成图冒充实测或仿真结果。
3. **用画面承担解释。** 同一对象沿流程保持视角、尺度和身份。用 `JournalCanvas` 绘图原语（`mini_axes`、`plot_line`、`plot_band`、`colorbar`、`scale_bar`、`legend_row`、`callout_leader`、`matrix_heatmap`）展示成组输入输出、曲线、区间与标尺，避免纯文字模块盒堆叠。保留短名词、变量、分支条件、刻度和单位；把解释句与参数表移出画面。勿靠缩字、转曲或栅格化降低指标。
4. **同宽双检。** 在实际栏宽下对照旧版、参考图与 `plan.json` 运行 `visual-review`（可附 `--svg` 交叉核验置入图像与子图），用 `contact-sheet --grayscale --hide-text --side-by-side` 核查灰度可读性与遮字辨识度，并复核修复后的 `.drawio` 可见性与正文引用。

## Before drawing or recommending acceptance

1. **Trace the claim.** Preserve platform, conditions, observable, unit, uncertainty and comparator. Separate measured results, simulation, conceptual curves and generated imagery beside the relevant panel.
2. **Make the inference visible.** Closed loops must show what returns, to whom, and under what condition. Comparisons hold frame and scale fixed or state differences. Metrics state domain, numerator, denominator, units and exceptions.
3. **Choose evidence deliberately.** Open primary identifiers, verify title, authors, panel, caption, crop, reuse terms and credits. Record changes. Unresolved items stay flagged, replaced conceptually, or omitted.
4. **Bind references late.** Prefer semantic labels in artwork and dynamic `\eqref`/`\ref` in captions. Re-verify subpanels, equation references (both in-figure and caption), legend samples and credits after every recompile.
5. **Inspect twice.** Inspect full artwork + editable export at high resolution, then inspect final embedded pages at print width, grayscale and label-hidden views. A command exit code never replaces human inspection.

## CLI

Run from the installed skill directory using Python 3.10+ (`pymupdf`, `pillow`, `numpy`) or `uv run scripts/figure_cli.py`. Use `--figo-root` or `FIGO_HOME` for nonstandard Figo paths. Choose a fresh `.json` path per diagnostic run.

~~~sh
# Reference capture, plan check, and print-width visual audit (with SVG cross-check)
python scripts/figure_cli.py learn-style --input reference.png --profile scene --note "Same viewpoint before and after" --output style.json
python scripts/figure_cli.py check-plan --plan examples/scene_plan.json --output plan-check.json
python scripts/figure_cli.py visual-review --pdf new.pdf --svg new.svg --profile scene --baseline old.pdf --reference style.json --plan plan.json --width-mm 172 --output visual.json

# Export with Figo 22-check Hard Gate, PDF <= 1.5, draw.io repair + label visibility, and base64 standalone SVG
python scripts/figure_cli.py gate-export --script examples/method_plates.py --func build_scene --fig-id scene --title "A* replanning" --venue ieee_double --profile scene --plan examples/scene_plan.json --pdf-version 1.5 --embed-svg --check-drawio --out-dir out --output out/qa.json

# Standalone SVG packaging, draw.io repair/visibility check, and review proof sheets
python scripts/figure_cli.py bundle-svg --svg out/scene.svg --dest out/scene.standalone.svg --output out/bundle.json
python scripts/figure_cli.py repair-drawio --svg out/scene.svg --drawio raw.drawio --dest out/scene.repaired.drawio --check-visibility --output out/drawio-check.json
python scripts/figure_cli.py contact-sheet --inputs out/scene.pdf --dpi 300 --grayscale --hide-text --side-by-side --output out/proof.png

# Manuscript-level & print preflight checks
python scripts/figure_cli.py --version
python scripts/figure_cli.py detect-env --output env.json
python scripts/figure_cli.py preflight-pdf --pdf figure.pdf --target-width-mm 172 --min-cjk-pt 7 --min-latin-pt 6.5 --max-pdf-version 1.5 --output print.json
python scripts/figure_cli.py review-figures --spec review.json --output findings.json
python scripts/figure_cli.py report --qa-json out/qa.json --manifest crops.json --output out/report.md
~~~

Also available: `grid-sheet`, `crop-assets`, and `matte-3d` (see `--help`). Without Figo, `gate-export` still produces editable SVG (and `--embed-svg` standalone SVG) while marking PDF/draw.io checks `NOT_RUN`.
