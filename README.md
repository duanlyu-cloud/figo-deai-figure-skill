# Figo De-AI Scientific Figure Skill (`my-journal-figure-skill`) · v1.3

[简体中文](README.zh-CN.md) · [GitHub Release](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/tag/v1.3) · [Installable ZIP](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.3/my-journal-figure-skill-v1.3.zip) · [Editable Examples](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.3/figure-examples-v1.3.zip) · [Changelog](CHANGELOG.md)

[![License MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Built on Figo](https://img.shields.io/badge/Built%20on-Figo%20(PaperHarness)-10b981)](https://github.com/jzx05/PaperHarness)
[![CI](https://github.com/duanlyu-cloud/figo-deai-figure-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/duanlyu-cloud/figo-deai-figure-skill/actions/workflows/ci.yml)

**Show the transformation before naming the method.** An end-to-end Agent Skill and 14-command offline engineering toolkit for designing, revising, exporting, and peer-reviewing publication-grade bilingual (Chinese & English) scientific figures—architecture diagrams, physical mechanisms, control loops, pipelines, and multi-panel review figures. Pair with a plotting library for pure statistical charts.

![A* on a synthetic cost field, showing the expanded sets and routes before and after a new exclusion](docs/method-scene.png)

*Same synthetic cost field, coordinates, and endpoints across both A\* runs—exposing expanded frontiers, the circular exclusion, optimal vs. replanned routes, and cumulative cost curves computed offline by [algorithm_cases.py](skills/my-journal-figure-skill/examples/algorithm_cases.py).*

---

## Why This Skill? Core Innovations & Advantages

Most LLM/AI diagram workflows produce uneditable PNGs, prose-stuffed flowchart cards, broken CJK fonts, fabricated visuals, or unverified citations. This skill combines **top-journal visual grammar**, **real-world & computed visual evidence**, **deterministic multi-format vector engineering**, and **strict offline manuscript auditing** into one coherent workflow:

| Common AI Diagram Failure Mode | This Skill's Engineering Standard |
|---|---|
| **AI dashboard clichés** (neon gradients, drop shadows, heavy header bars) | Pure `#FFFFFF` canvas, crisp `2.0 px` `#111827` borders, flat low-saturation semantic fills, strict **6-layer SVG stacking** (`bg → groups → nodes → assets → edges → text`). |
| **Prose-stuffed boxes & card walls** explaining algorithms in sentences | **Transformation-first visual proof**: show matched inputs, intermediate states, outputs, or defining equations using built-in `JournalCanvas` plotting primitives; enforced by `text_only_boxes`, prose density, and long-line gates. |
| **Abstract rectangles or hallucinated plots** for real hardware & results | **Physical-elements-first & strict evidence boundaries**: prioritize author photos/CAD/observations and verified OA paper panels (`grid-sheet` → `crop-assets` → `matte-3d`); single-object generated illustrations require structural verification, explicit disclosure, and `as_data: false`. |
| **Blind style copying or generic layouts** | **Reference-led structural transfer**: decompose reading order, viewpoint, and signal flow via [reference_styles.md](skills/my-journal-figure-skill/references/reference_styles.md) (5 canonical top-journal analyses), [algorithm_atlas.md](skills/my-journal-figure-skill/references/algorithm_atlas.md) (20+ classic methods), and `learn-style`. |
| **Uneditable bitmaps, broken CJK Type 3 fonts, or PDF version errors** | **Triple-format editable delivery**: linked & single-file Base64 `.standalone.svg`, auto-repaired `.drawio` (HTML math, native CJK/Latin fonts, rotation restoration, stroke padding, pixel-level label visibility check), exact-width lossless **PDF ≤ 1.5** (`100%` TrueType, zero SimHei faux-bold Type 3, zero tofu), and 300 DPI PNG. |
| **Broken figure/equation refs & unclear reuse rights** | **Offline manuscript & provenance audit** (`review-figures`): verifies panel letters (including Nature-style and `图 4(a)`), inline/standalone/caption equation references, effective print PPI, SVG slice crop loss, per-figure `claims_by_figure`, SHA-256 manuscript pinning, and Markdown OA attribution reports. |
| **"Exit code 0 = publication ready" illusion** | **Equal-width regression & honest human sign-off**: compare drafts at exact print width (`--baseline`), auto-generate **grayscale + label-hidden (`--hide-text`)** proof sheets to confirm the figure reads even with text removed, and bind 7 human inspection booleans to the exact final PDF SHA-256 (`--final`). |

---

## Full-Lifecycle Capabilities (6 Integrated Stages)

Every release builds additively—nothing from earlier versions is discarded:

| Stage | Core Capabilities | Key References & CLI |
|---|---|---|
| **1. Reference Study & Evidence Planning** | Decompose strong journal figures for reading order, viewpoint, and visual roles without copying artwork or logos; record coarse composition metrics + human notes; choose from 4 tunable visual profiles (`scene`, `control`, `evidence`, `quantitative`) and 20+ classic algorithm visual patterns; declare per-panel claims, `object_id` cross-view consistency, and SOTA benchmark evidence before drawing. | [reference_styles.md](skills/my-journal-figure-skill/references/reference_styles.md), [algorithm_atlas.md](skills/my-journal-figure-skill/references/algorithm_atlas.md), [visual_profiles.json](skills/my-journal-figure-skill/references/visual_profiles.json)<br>`learn-style`, `check-plan` |
| **2. Concrete Asset Sourcing & Preparation** | Enforce real-object priority: (1) author photos / CAD / raw observations → (2) verified classic/top-journal OA panels → (3) public hardware sources → (4) single-object zero-text generated concept art (with structured prompt template, structural verification, and disclosure; never as data). Overlay 10% crop grids, batch-crop with SHA-256 provenance manifests, and alpha-matte studio 3D renders to feathered RGBA cutouts. | [physical_elements.md](skills/my-journal-figure-skill/references/physical_elements.md)<br>`grid-sheet`, `crop-assets`, `matte-3d` |
| **3. Editable Vector Composition** | Dual-mode [JournalCanvas](skills/my-journal-figure-skill/scripts/journal_svg_kit.py) engine (native Figo integration + zero-dependency standalone fallback) with strict 6-layer stacking, bilingual rich-text math spans (`{bi:T}_{i:b}^{i:n}`, `^{2}`, `^{+}`, `^{T}`), SimHei weight-400 Type 3 guard, semantic palette tokens, and 8 lightweight scientific plotting primitives (`mini_axes`, `plot_line`, `plot_band`, `colorbar`, `scale_bar`, `legend_row`, `callout_leader`, `matrix_heatmap`). | [visual_grammar.md](skills/my-journal-figure-skill/references/visual_grammar.md), [venue_presets.json](skills/my-journal-figure-skill/references/venue_presets.json), [examples/README.md](skills/my-journal-figure-skill/examples/README.md) |
| **4. Hard-Gate & Multi-Format Export** | Run Figo's 22-check geometry & provenance Hard Gate (or standalone SVG fallback), scale to exact venue width in mm, save LaTeX-compatible **PDF ≤ 1.5**, auto-repair `.drawio` exports (locked white `paper-extent`, HTML sub/sup/italic/bold, CJK/Latin font mapping, rotated text restoration, embedded SVG stroke/marker padding), verify pixel-level draw.io label visibility + XML structure (`--check-drawio`), and package self-contained Base64 `.standalone.svg` (`--embed-svg`). | [export_utils.py](skills/my-journal-figure-skill/scripts/export_utils.py)<br>`gate-export`, `bundle-svg`, `repair-drawio`, `preflight-pdf` |
| **5. Print-Width Visual & Clutter Audit** | Audit standalone PDFs at real printed width for text-box occupancy, prose density per 100 cm², long lines, repeated cards, pure-text module boxes (`text_only_boxes`), straight & Bezier line-through-label crossings (respecting opaque label masks), aspect-ratio shifts, and revision regressions against `--baseline` (prose growth, shrunk type, lost imagery). Cross-check SVG placed images & panel letters against `plan.json`, generate color / grayscale / label-hidden (`--hide-text`) proof sheets, and bind final human sign-off (`--final`) to the exact PDF SHA-256. | [visual_review.md](skills/my-journal-figure-skill/references/visual_review.md)<br>`visual-review`, `contact-sheet` |
| **6. Manuscript-Wide Peer Review & Provenance** | Follow a structured scientific figure peer-review protocol (independent blind read → subpanel ledger → figure-type interrogation → bidirectional text/caption audit → print & editable check). Offline `review-figures` verifies compiled-manuscript SHA-256, panel letters (`(a)`, `图 4(a)`, Nature bold `a`), standalone/inline/caption equation references and ranges (`式(1)至式(4)`, `Eq. (4) to (7)`), effective raster PPI with rotation scaling, SVG `slice` crop loss, draw.io rotation/math fidelity, and per-figure `claims_by_figure`; `report` emits a Markdown QA & OA attribution ledger. | [reviewer.md](skills/my-journal-figure-skill/references/reviewer.md), [review_spec.md](skills/my-journal-figure-skill/references/review_spec.md), [provenance_template.md](skills/my-journal-figure-skill/references/provenance_template.md)<br>`review-figures`, `report` |

---

## Reproducible Examples Gallery

All four showcase plates below are built offline from deterministic numerical cases ([algorithm_cases.py](skills/my-journal-figure-skill/examples/algorithm_cases.py), which also includes an intermittent-observation Kalman filter case) using `JournalCanvas` plotting primitives ([method_plates.py](skills/my-journal-figure-skill/examples/method_plates.py)) and verified with Figo Hard Gate, PDF 1.5 preflight, repaired `.drawio` visibility checks, and `visual-review --svg --plan`:

**Feedback & receding-horizon control (`control` profile).** Candidate predictions, selected control input, simulated plant response, and residual disturbance update computed together.

![A scalar receding horizon control example with candidate trajectories and a disturbance estimate](docs/method-control.png)

**Real photograph & computed feature output (`evidence` profile).** The same unmodified [CC0 photograph by Lav Varshney](skills/my-journal-figure-skill/examples/data/NOTICE.md) serves as input and matched overlay; a Harris detector supplies the ranked response curve and top 24 local maxima.

![Source photograph, Harris response, rank curve and 24 detected peaks](docs/method-evidence.png)

**Named architecture with concrete matrices (`control` profile).** Independent numerical illustration of the [LoRA equation](https://arxiv.org/pdf/2106.09685#page=4) showing frozen weights $W_0$, rank-2 factors $A, B$, shared diverging colorbar, and matched 8-channel outputs on one held-out input.

![Low-rank factors, frozen branch and eight matched output components](docs/method-lora.png)

See also: [Build commands & captions for all 4 plates](skills/my-journal-figure-skill/examples/README.md) · [Original bilingual De-AI pipeline showcase](docs/showcase_preview.png) · [Skill entry point (`SKILL.md`)](skills/my-journal-figure-skill/SKILL.md)

---

## Complete 14-Command Offline CLI

Run all commands from the installed `my-journal-figure-skill` directory (`python scripts/figure_cli.py <cmd> --help` or `uv run scripts/figure_cli.py <cmd>`). Every diagnostic command writes structured JSON/Markdown/PNG to a fresh `--output` path and refuses to overwrite source files, baselines, or prior reports.

| Category | Command | What It Does |
|---|---|---|
| **Environment** | `detect-env` | Probe Python, PyMuPDF, Pillow, NumPy, local Figo `.venv`, Chromium cache, and available venue presets. |
| **Reference & Plan** | `learn-style` | Extract coarse layout descriptors (aspect ratio, 3×3 density grid, white/chromatic share, accent candidates) + human notes from a local reference figure. |
| | `check-plan` | Validate panel roles, source/computation/rights declarations, `object_id` consistency, SOTA benchmark fields, and generated-art disclosures before layout. |
| **Asset Prep** | `grid-sheet` | Overlay 10% normalized coordinate grids on raw paper screenshots for accurate panel cropping. |
| | `crop-assets` | Batch-crop OA paper sub-panels from normalized boxes, compute SHA-256 hashes, and emit a provenance manifest JSON (+ optional contact sheet). |
| | `matte-3d` | Border-connected flood-fill white-background removal with soft edge feathering and auto-trim to transparent RGBA PNG. |
| **Build & Export** | `gate-export` | Execute a `JournalCanvas` builder through Figo's 22-check Hard Gate (or standalone SVG fallback), scale to exact venue width (PDF ≤ 1.5), auto-repair `.drawio`, and optionally run `--embed-svg`, `--check-drawio`, and `--profile` visual audit. |
| | `bundle-svg` | Inline local SVG raster images and TrueType fonts as Base64 data URIs into a portable `.standalone.svg` while preserving `data-bundled-from` provenance. |
| | `repair-drawio` | Repair raw/compressed `.drawio` files (white `paper-extent`, HTML math sub/sup/bold/italic, CJK/Latin fonts, SVG rotation restoration, embedded SVG padding) and optionally run `--check-visibility`. |
| **Print & Visual QA** | `preflight-pdf` | Audit PDF dimensions, embedded/Type 3 fonts, tofu glyphs, body vs. subscript Latin/CJK font sizes, max single-image area share, and PDF version (`--max-pdf-version 1.5`). |
| | `visual-review` | Audit print-width text occupancy, prose density, long lines, `text_only_boxes`, repeated cards, straight/Bezier label crossings, `--baseline` revision drift, `--reference` shifts, `--svg` + `--plan` cross-checks, and `--final` hash-bound human sign-off. |
| | `contact-sheet` | Render PDFs/PNGs into annotated multi-column review sheets with `--grayscale`, `--hide-text` (text-redacted visual proof), and `--side-by-side` modes. |
| **Manuscript Audit** | `review-figures` | Cross-check compiled manuscript PDF (pinned by SHA-256) against standalone figure PDFs, SVGs, `.drawio`, captions, panel letters, in-figure & caption equation references, effective PPI, SVG `slice` loss, and `claims_by_figure`. |
| | `report` | Generate a unified Markdown QA, visual-review, and OA copyright attribution report from `gate-export` JSON and provenance manifest. |

---

## Supported Venue Presets & Visual Profiles

### 7 Publication Venue Presets ([venue_presets.json](skills/my-journal-figure-skill/references/venue_presets.json))

| Preset ID | Target Venue | Print Width | Typography & Print Guardrails |
|---|---|---:|---|
| `aas_double` | *Acta Automatica Sinica* / Chinese Double-Column | `172.0 mm` | `PH Termes` + `SimHei` (**weight 400 only**, zero Chromium Type 3) + `SimSun`, CJK ≥ `7.0 pt`, Latin ≥ `6.5 pt` |
| `aas_single` | *Acta Automatica Sinica* / Chinese Single-Column | `82.0 mm` | Single-column Chinese typography (`canvas_w=680`), CJK ≥ `7.0 pt`, Latin ≥ `6.5 pt` |
| `ieee_double` | IEEE Trans. / T-RO / TPAMI / ICRA (Full Width) | `178.0 mm` | `PH Termes` / `Times New Roman` bold titles, Latin ≥ `6.5 pt` |
| `ieee_single` | IEEE Trans. / ICRA (Single Column) | `88.0 mm` | Single-column IEEE `3.46 in`, Latin ≥ `6.5 pt` |
| `cvpr_double` | CVPR / ICCV / ECCV (Full Width) | `174.0 mm` | `6.875 in` overview pipeline preset, Latin ≥ `6.5 pt` |
| `neurips_full` | NeurIPS / ICML / ICLR (Full Textwidth) | `139.7 mm` | `5.5 in` single-column full width, Latin ≥ `6.5 pt` |
| `nature_double` | Nature / Nature Communications (Full Width) | `180.0 mm` | Crisp Sans/Serif (`Arial` / `PH Termes`), lowercase bold panel letters (`a, b, c`), Latin ≥ `6.0 pt` |

### 4 Tunable Visual Review Profiles ([visual_profiles.json](skills/my-journal-figure-skill/references/visual_profiles.json))

| Profile | Best Suited For | Text Box Limit | Prose / 100 cm² | Pure-Text Boxes | Max Single Raster |
|---|---|---:|---:|---:|---:|
| `scene` | Multi-view tasks, navigation, segmentation, paired before/after | `11.5%` | `110` | `3` | `55%` |
| `control` | Models, optimization, MPC/CBF, closed-loop feedback | `14.5%` | `130` | `3` | `45%` |
| `evidence` | Field imagery, microscopy, matched physical observations | `10.0%` | `90` | `3` | `95%` |
| `quantitative` | Equations, curves, uncertainty bands, formal geometry | `20.0%` | `155` | `4` | `65%` |

---

## Cumulative Version Evolution

| Version | Core Milestone Added (Cumulative) |
|---|---|
| **v1.0.0** | De-AI 6-layer `JournalCanvas` SVG architecture, 7 venue presets, SimHei weight-400 Type 3 prevention, Figo 22-check Hard Gate + standalone fallback, `detect-env` / `grid-sheet` / `crop-assets` / `matte-3d` / `gate-export` / `preflight-pdf` / `contact-sheet` / `report`. |
| **v1.1** | Offline manuscript & figure peer-review engine (`review-figures`, `reviewer.md`, `review_spec.md`), per-figure `claims_by_figure`, effective PPI & SVG `slice` crop-loss checks, draw.io rotation/baseline checks, and the **physical-elements-first** asset sourcing guide (`physical_elements.md`). |
| **v1.2** | Reference-led design (`learn-style`, `reference_styles.md`), 20+ classic method visual atlas (`algorithm_atlas.md`), pre-layout evidence declarations (`check-plan`), print-width clutter & `--baseline` regression audits (`visual-review`, `--final` hash-bound sign-off), and 4 reproducible numerical method plates + Kalman filter case. |
| **v1.3** | Upstreams production export hardening (`export_utils.py`, `bundle-svg`, `repair-drawio` with rotation restoration & rendered label-visibility check, LaTeX-friendly PDF 1.5), 8 reusable `JournalCanvas` plotting primitives, `contact-sheet --grayscale --hide-text --side-by-side`, `text_only_boxes` & Bezier crossing detection, unified plan/manifest schemas with `--svg` cross-checks, body-vs-subscript font split, and `caption_equation_refs`. |

---

## Installation

### Option 1: Installable Release ZIP (Fastest)
Download and extract [my-journal-figure-skill-v1.3.zip](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.3/my-journal-figure-skill-v1.3.zip) into your agent's skills root (typically `~/.agents/skills` or `~/.claude/skills`) so that `my-journal-figure-skill/SKILL.md` sits directly under it.

### Option 2: Clone & Run Installer
Save local edits first because the installer replaces the existing target folder:

~~~sh
git clone https://github.com/duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
~~~

- **Windows PowerShell**: `.\install.ps1` (optional: `-Target "$HOME\.claude\skills"`)
- **macOS / Linux**: `bash install.sh` (optional: `bash install.sh "$HOME/.claude/skills"`)

### Dependencies & Optional Figo Engine
- **Core CLI**: Python 3.10+ with `pymupdf>=1.24`, `pillow>=10`, `numpy>=1.26` (or `uv run scripts/figure_cli.py` for zero-setup inline dependencies).
- **Full Hard Gate & PDF/draw.io Export (Recommended)**: Set up [Figo / PaperHarness](https://github.com/jzx05/PaperHarness). Auto-discovery checks `./Figo`, `../Figo`, `~/Figo`, `FIGO_HOME`, `--figo-root`, or `~/.config/my-journal-figure-skill/figo-root.txt`. Without Figo, `gate-export` still produces linked and `--embed-svg` standalone SVGs while reporting PDF/draw.io checks honestly as `NOT_RUN`.

---

## Quick Start

### With a Coding Agent (Codex / Claude Code / Antigravity)
- **Create or revise a figure**:
  > Use `my-journal-figure-skill` to analyze this reference figure and redesign my draft. Preserve scientific conditions and evidence boundaries, replace prose boxes with matched outputs or defining equations using `JournalCanvas`, export PDF 1.5 + repaired `.drawio` + standalone SVG, and deliver grayscale and label-hidden proofs at 172 mm width.
- **Peer-review an existing manuscript**:
  > Use `my-journal-figure-skill` to peer-review all figures in this compiled PDF against the text, captions, equation numbers, and source manifest. Do not edit manuscript sources—deliver ranked artwork findings and minimal concrete fixes.

### Direct CLI Workflow

~~~sh
# 1. Check installed version & Figo environment
python scripts/figure_cli.py --version
python scripts/figure_cli.py detect-env --output env.json

# 2. Capture reference composition & validate evidence plan before drawing
python scripts/figure_cli.py learn-style --input reference.png --profile scene --note "Same viewpoint before and after" --output style.json
python scripts/figure_cli.py check-plan --plan examples/scene_plan.json --output plan-check.json

# 3. Export via Figo Hard Gate (PDF 1.5 + repaired draw.io + label visibility + standalone SVG)
python scripts/figure_cli.py gate-export --script examples/method_plates.py --func build_scene \
  --fig-id scene --title "A* replanning" --venue ieee_double --profile scene \
  --plan examples/scene_plan.json --pdf-version 1.5 --embed-svg --check-drawio \
  --out-dir out --output out/qa.json

# 4. Run print-width regression audit, generate grayscale & label-hidden proofs, and audit the manuscript
python scripts/figure_cli.py visual-review --pdf out/scene.pdf --svg out/scene.svg --profile scene \
  --width-mm 178 --baseline old.pdf --reference style.json --plan examples/scene_plan.json --output out/visual.json
python scripts/figure_cli.py contact-sheet --inputs out/scene.pdf --dpi 300 --grayscale --hide-text --side-by-side --output out/proof.png
python scripts/figure_cli.py review-figures --spec review.json --output out/findings.json
python scripts/figure_cli.py report --qa-json out/qa.json --manifest crops.json --output out/report.md
~~~

**Interpreting Exit Codes & Scope.** For completed audit reports, `0` (`CHECKS_CLEAR`) means implemented checks passed, `1` (`BLOCK`) signals a blocking defect or execution error, and `2` (`REVIEW` / `NOT_RUN`) requests manual verification. Offline scripts do not train models, perform OCR, retrieve URLs, or certify scientific validity or copyright clearance—human visual and primary-source verification remains mandatory.

---

## Repository Structure, Testing & Credits

~~~text
figo-deai-figure-skill/
├── docs/                                # Reproducible showcase PNGs (scene, control, evidence, lora, pipeline)
├── skills/my-journal-figure-skill/
│   ├── SKILL.md                         # Slim skill entry point + task-to-reference routing table
│   ├── references/                      # 8 guides & JSON configs (styles, atlas, physical, grammar, review, presets)
│   ├── scripts/                         # figure_cli.py, journal_svg_kit.py, export_utils.py, visual_review.py, review_figures.py
│   └── examples/                        # 5 offline numerical cases, 4 method plate builders, 4 plans, bilingual demo
├── tests/                               # 68 offline regression & unit tests (test_examples, test_review, test_visual, test_v13)
├── install.ps1 / install.sh             # Cross-platform skill installers (clean __pycache__ on sync)
└── .github/workflows/ci.yml             # GitHub Actions CI matrix on Python 3.10 & 3.12
~~~

Run the full test suite from the repository root:

~~~sh
python -m unittest discover -s tests -v
~~~

See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md). Repository code is licensed under [MIT](LICENSE). Built on top of [Figo / PaperHarness](https://github.com/jzx05/PaperHarness) (Apache 2.0) for deterministic SVG rendering, 22-check geometry gating, font packs, and `.drawio` export. Third-party images, fonts, and logos carry their own terms; public examples use synthetic data and an attributed CC0 photograph, excluding all private manuscripts and user reference art.
