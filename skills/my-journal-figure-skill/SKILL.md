---
name: my-journal-figure-skill
description: >-
  Design, revise or peer-review Chinese and English scientific figures,
  including architecture diagrams, mechanisms, control loops, pipelines
  and multi-panel review figures. Check evidence, captions, equation
  references, source credits and print legibility against the manuscript.
  Supports editable SVG, optional Figo/draw.io and PDF preflight.
  Transfer a reference figure’s reading order and compare visual revisions.
  论文配图、顶刊参考图风格学习、经典算法可视化、文字密度复核、科研绘图、实物素材选取、文献图元溯源、生成式示意图、图文一致性核查与去 AI 化。Use a plotting workflow for pure data charts.
metadata:
  version: "1.2"
  upstream-baseline: "v1.0.0"
---

# Scientific figure design and peer review · v1.2

Work in the user's language. Keep manuscript, standalone art and skill versions distinct. Use the current compiled submission as the numbering authority when available. If it differs from a local draft, identify both and never combine their numbering. Keep input files intact. Put diagnostics and proposed edits in separate outputs.

## Choose the task

- **Review existing work** — read [the reviewer guide](references/reviewer.md). Inspect the rendered figure, caption, surrounding text and cited evidence. Include the rest of the figure set for consistency when the request covers the paper. Give a verdict limited to the artwork and rank concrete changes. Do not redraw, upload or edit manuscript sources solely because a review was requested.
- **Create or revise** — establish a one-sentence claim and trace it to manuscript text, a derivation or data. Read [visual grammar](references/visual_grammar.md) and [venue presets](references/venue_presets.json). Sketch the smallest representation that expresses the claim, then apply the review below. Preserve the user's existing tools and editable sources where practical.
- **Check files** — use the CLI below. A machine check covers only the tests it ran. Missing inputs, unreadable labels, fallback exports or unchecked sources stay explicitly unresolved.

## v1.2 先读参考图，再决定画什么 / Reference-led revision

1. **找视觉主线。** 有参考图时，先读[参考图拆解](references/reference_styles.md)。逐图提取视角、主次、真实输入、状态变化、输出、反馈及式子的位置。给每个子图选一个主任务。保留用户认可的特征。独立设计版式和内容，未经核实不复用原图或商标。
2. **先准备图证。** 按[经典方法图谱](references/algorithm_atlas.md)逐模块确定实测或真实仿真输出、可复用的经典论文模块图、忠实的结构改绘或关键公式。必要时加可识别且确有对应关系的官方标志。若删掉标志，算法的作用仍须可读。实体先搜作者资料、经典论文和可用的公开实物来源，再按下方规则补生成示意。
3. **用画面承担解释。** 同一对象沿流程保持视角、尺度和身份。优先成组输入与输出、轨迹、关键层和物理接口。保留短名词、变量、分支条件、刻度和单位。把解释句、步骤、参数清单移出画面。不可将删字等同于改进，不得靠缩字、栅格化、分行拆句或装饰图片过关。
4. **同宽验收。** 新建与重绘时按[视觉审查指南](references/visual_review.md)运行适用的计划及成图检查，已有单图 PDF 时带上旧版。逐条处置密集文字、重复面板、图证消失和字号下降。先修正再复测，保留旧版及未决项。并行核对正文里的子图指向。仅审稿时报告问题及改法。

## 实体素材优先 / Show concrete objects

For figures with real equipment, parts, specimens, environments or visible phenomena, follow [the visual asset workflow](references/physical_elements.md) before arranging the panels. Apply it during review as well.

1. **先定实物，再排版。** 列出需要辨认的实体及关键特征。优先选用作者的实拍、实验图、原始观测或真实 CAD 渲染。缺合适素材时，主动查找与对象、工况相符的经典论文或领域顶刊原图，核对图号、图注、署名、裁改和复用依据。
2. **缺的是外观示意时，调用生图模型。** 在任务及投稿规范允许时，为单个实体生成无字、可分离、视角一致的技术插图。核对结构、接口和比例，标明生成示意并记录来源。缺的是实测证据时，保留待核、缩小论断或删去该项。严禁用生成图冒充观测、试验、仿真结果或数据。
3. **代码负责精确表达。** 让 SVG、Figo 或排版工具处理版式、连线、标注、公式、坐标和基于数据的曲线。避免用基础几何形状、通用图标或成排卡片拼出复杂设备。纯数学、逻辑与几何图可直接矢量绘制。缩到刊印尺寸，遮住名称，确认关键实体及其相互作用仍能辨认。

## 算法与模块优先展示结果 / Show the transformation

算法、SOTA 方法或功能模块看[图例选择与复核](references/visual_grammar.md#algorithm-panels)。让读者顺着原始输入、关键中间状态或输出看懂方法。先用真实观测或实际运行结果，再考虑可核对的经典论文子图与有具体内部结构的模块图。无合适图示时展示定义式。将步骤清单、分支说明和参数表移至图注或正文。改稿时与上版同宽并排，遮住模块名后仍应看得出关键变化。保留已有的有效图像、公式、标尺和必要限定，勿用缩字或堆叠文字框替代图证。

## Before drawing or recommending acceptance

1. **Trace the claim.** State what the panel supports and what would overstate it. Preserve the platform, conditions, observable, unit, uncertainty and comparator. Separate author synthesis, measured results, simulation, conceptual curves and generated imagery directly beside the relevant panel when mixed. Check plotted data against the actual plotting code or data file if available.
2. **Make the inference visible.** A diagram of a closed loop must show what returns, to whom, and under which condition. A comparison should hold the frame and scale fixed or explain differences. For a metric define the domain, numerator, denominator, units, exclusions and exceptional cases. Keep only branches that are supported by the paper.
3. **Choose evidence deliberately.** Prefer original data or a faithful vector explanation when that best answers the question. Use a paper crop only when it adds interpretable evidence at final size. Open the identifier, match title, authors, panel, caption and actual crop. Verify the figure's reuse terms and any separate credit. A repository name, open availability or a logo pack does not establish clearance. Preserve meaningful scales, axes, legends and uncertainty. Record changes. If unresolved, flag, replace with a sourced conceptual explanation, or omit. Never substitute a brand for a scientific operation.
4. **Bind references late.** Prefer semantic labels in artwork and dynamic references in the manuscript caption. Where numbers are essential, resolve against a matching build, register each occurrence and compare after every recompile. Check subpanels, legend samples, on-page citations and figure credits in both directions.
5. **Inspect twice.** First inspect the complete figure and its source at high resolution. Then inspect the final embedded page at intended width, including grayscale and any separately editable export used for delivery. Recheck changed panels after fixes. Report actual checks, residual warnings and unavailable views. A visual review cannot be inferred from a command's exit code.

## CLI

Use the v1.2 checks for applicable design work. Choose a fresh JSON path per run. For a single local reference, measure the composition and record a human observation. For a revision, add the matching baseline, reference and plan when available. See [examples and acceptance criteria](references/visual_review.md). Keep the existing manuscript checks.

~~~sh
python scripts/figure_cli.py learn-style --input reference.png --profile scene --note "Same viewpoint before and after" --output style.json
python scripts/figure_cli.py check-plan --plan examples/scene_plan.json --output plan-check.json
python scripts/figure_cli.py visual-review --pdf new.pdf --profile scene --baseline old.pdf --reference style.json --width-mm 172 --output visual.json
~~~


Use the installed folder as the base for paths below. Run with Python 3.10+ with PyMuPDF, Pillow and NumPy, or use `uv run scripts/figure_cli.py`. The Figo workspace may provide its own Python. Use `--figo-root` or `FIGO_HOME` for nonstandard locations. Figo supplies geometry and export checks. Standalone fallback delivers SVG only.

```sh
python scripts/figure_cli.py --version
python scripts/figure_cli.py detect-env --output env.json
python scripts/figure_cli.py preflight-pdf --pdf figure.pdf --target-width-mm 172 --min-cjk-pt 7 --output print.json
python scripts/figure_cli.py review-figures --spec review.json --output findings.json
```

Use [review specification and limitations](references/review_spec.md) for manuscript, asset, panel and resolution checks. The review command is offline. Record primary-source verification separately. For a reused asset, record each distinct claim under `claims_by_figure`. Review findings at their reported positions in the rendered output.

For paired views, controls, feature detection and a low-rank module start with the [four reproducible plates](examples/README.md). For the bilingual pipeline, use [the runnable builder](examples/demo_pipeline_figure.py) for the API and [JournalCanvas](scripts/journal_svg_kit.py) for layers, typography, owners and routing. Its demo logos are optional examples. Set the builder's venue and the export width consistently.

```sh
python scripts/figure_cli.py gate-export --script examples/demo_pipeline_figure.py --func build_demo_zh --fig-id demo-zh --title "Pipeline" --venue aas_double --out-dir out --output out/qa.json
python scripts/figure_cli.py contact-sheet --inputs out/demo-zh.pdf --dpi 300 --cols 1 --output out/sheet.png
python scripts/figure_cli.py report --qa-json out/qa.json --manifest crops.json --output out/report.md
```

Use `grid-sheet` to inspect proposed crop bounds, `crop-assets` to crop and retain metadata, and `matte-3d` for illustrative cutouts. See `--help` for options. The contact sheet is resized for comparison. Check final labels in the actual PDF. The [report template](references/provenance_template.md) distinguishes engineering status from evidence review.
