# Figo De-AI Scientific Figure Skill (`figo-deai-figure-skill`)

**[Download v1.1](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/tag/v1.1)** · [Changes since v1.0.0](CHANGELOG.md) · [Review guide](skills/my-journal-figure-skill/references/reviewer.md) · [Review specification](skills/my-journal-figure-skill/references/review_spec.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Built on Figo](https://img.shields.io/badge/Built%20on-Figo%20(PaperHarness)-10b981)](https://github.com/jzx05/PaperHarness)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex-6366f1)](#installation)

**[English](./README.md) | [简体中文](./README.zh-CN.md)**

Design and review scientific figures for Chinese and English manuscripts. Build an editable diagram or check an existing one against the submitted PDF. Version 1.1 checks panel labels, equation references, effective image resolution, crop loss, evidence records and selected draw.io differences. It keeps technical findings separate from a reviewer's interpretation of data and reuse terms.

**Physical subjects.** Prefer author photos, real observations or validated CAD. When needed, use a verified panel from a classic paper or a leading journal. If only an illustration is missing, an image model can produce a labeled, structurally checked object when permitted. Use code for precise layout, data, formulas and overlays. See the [asset selection guide](skills/my-journal-figure-skill/references/physical_elements.md).

![Top-Journal De-AI Showcase](./docs/showcase_preview.png)

---

## Core Design Philosophy ("De-AI" for Top Venues)

| Generic AI Diagram Cliché | This Skill's Top-Journal Standard |
| :--- | :--- |
| Thick colored top/left bars, shadows, neon gradients | Pure `#FFFFFF` canvas, crisp `2.0 px` `#111827` borders, clean low-saturation flat fills |
| Multi-sentence prose & bullet lists stuffed inside boxes | **1–4 concise terms or compact math symbols per box** (explanations belong in the LaTeX caption) |
| Unclear scientific support | Match each visual to a claim and distinguish measurements, simulations, generated imagery and schematics |
| Unreadable text or faulty exports | Check font embedding, missing glyphs and print size in the final PDF and compare the editable export |
| Overlaps and missing links | Use Figo geometry checks when available and inspect the standalone art and compiled page |

*(Scope note: Focused on flowcharts, architectures, pipelines, closed-loop control, and mechanism schematics. For pure statistical charts like bar/box/violin plots, pair with Matplotlib/Seaborn or a statistical visualization skill.)*

---

## Repository Structure

```text
figo-deai-figure-skill/
├── README.md                          # English documentation
├── README.zh-CN.md                    # Chinese documentation (简体中文说明)
├── LICENSE                            # MIT License
├── install.ps1 / install.sh           # One-command global/local skill installers
├── docs/
│   └── showcase_preview.png           # 300 DPI bilingual showcase (CVPR 174 mm + Chinese 172 mm)
└── skills/
    └── my-journal-figure-skill/       # Standard Agent Skill directory
        ├── SKILL.md                   # Design, revision, review and preflight workflows
        ├── scripts/
        │   ├── review_figures.py      # Paper, equation, panel, image and editable export checks
        │   ├── figure_cli.py          # 9-subcommand CLI (review-figures, env, grid, crop, matte, gate-export, preflight, contact-sheet, report)
        │   └── journal_svg_kit.py     # Portable 6-layer SVG engine (Figo + standalone fallback)
        ├── references/
        │   ├── physical_elements.md   # Physical subjects, source selection and image prompts
        │   ├── reviewer.md            # Scientific review guide in Chinese
        │   ├── review_spec.md         # Offline spec and limitations
        │   ├── visual_grammar.md      # CVPR / IEEE / Nature De-AI visual rules
        │   ├── venue_presets.json     # Print-width & typography presets (CVPR, IEEE, NeurIPS, Nature, AAS)
        │   └── provenance_template.md # Open-access copyright attribution & QA report template
        └── examples/
            └── demo_pipeline_figure.py
```

---

## Installation

Extract the [complete v1.1 ZIP with the physical asset guide](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.1/my-journal-figure-skill-v1.1-full.zip) into your agent's skills directory so that `my-journal-figure-skill/SKILL.md` is directly beneath it. Alternatively, use the repository installers below. Save local edits first because the installers replace the target directory. The CLI examples below run from a repository checkout. For the ZIP, run from the extracted skill folder and drop the `skills/my-journal-figure-skill/` prefix.

Use `uv run` for inline dependencies, or Python 3.10+ with PyMuPDF, Pillow and NumPy. Check the installed version with `python scripts/figure_cli.py --version` inside the skill folder.

### 1. Install the Agent Skill

**Windows (PowerShell):**
```powershell
git clone https://github.com/duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
.\install.ps1
```
*(Installs to `~/.agents/skills/my-journal-figure-skill` by default; pass `-Target "$HOME\.claude\skills"` or `-Target "$HOME\.gemini\config\skills"` for other agent roots.)*

**macOS / Linux:**
```bash
git clone https://github.com/duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
bash install.sh
```

### 2. Optional (Recommended): Connect [Figo (`PaperHarness`)](https://github.com/jzx05/PaperHarness)

For the full **22-check geometry/overlap Hard Gate**, curated official tech logo library (`logos/*`, `tabler/*`), and automatic **`.drawio` + Chromium TrueType PDF** export:
1. Clone and set up [Figo (`jzx05/PaperHarness`)](https://github.com/jzx05/PaperHarness) in `./Figo`, `~/Figo`, or point `FIGO_HOME` to your Figo directory.
2. Use `detect-env` to check the active engine. Without Figo, `gate-export` produces standalone SVG only. Preflight and review can still run on existing PDFs.

---

## Quick Start

### Review existing figures

Follow the [specification](skills/my-journal-figure-skill/references/review_spec.md) to map the submitted PDF, artwork, captions and equation anchors in `review.json`. Use `claims_by_figure` for an image that serves different purposes. This command runs offline. Verify original sources and reuse terms separately.

```bash
uv run skills/my-journal-figure-skill/scripts/figure_cli.py review-figures --spec review.json --output findings.json
```

Use a fresh output path. With a completed report, exit code 1 signals blocking issues, 2 indicates open questions and 0 means the implemented checks found no issue. An error can also return 1 without a report. Run the local regression suite with `python -m unittest discover -s tests -v` after installing PyMuPDF, Pillow and NumPy.

### Via Natural Language in Your Coding Agent
Once installed, simply prompt your agent (Antigravity, Claude Code, Codex, etc.):
> *"Use `my-journal-figure-skill` with the `cvpr_double` (or `ieee_double` / `aas_double`) preset to redesign Figure 2 from my Method section. Check the evidence and credits for each panel, keep boxes concise, and deliver editable `.svg`, `.drawio`, and an exact-width `.pdf` passing all QA checks."*

### Via CLI (`uv run` or Figo `.venv`)

```bash
# 1. Probe environment & Figo hard-gate availability
uv run skills/my-journal-figure-skill/scripts/figure_cli.py detect-env --output env.json

# 2. Build, gate-check, and export exact 174.00 mm CVPR vector PDF + SVG + draw.io + 300 DPI PNG
uv run skills/my-journal-figure-skill/scripts/figure_cli.py gate-export \
  --script skills/my-journal-figure-skill/examples/demo_pipeline_figure.py \
  --func build_demo_figure \
  --fig-id demo-cvpr \
  --title "Embodied Perception-Control Pipeline" \
  --venue cvpr_double \
  --out-dir ./fig_out \
  --output ./fig_out/qa.json

# 3. Inspect raw paper screenshots with 10% normalized grids & batch-crop with copyright tracking
uv run skills/my-journal-figure-skill/scripts/figure_cli.py grid-sheet --input-dir ./raw_shots --cols 3 --output ./grid.png
uv run skills/my-journal-figure-skill/scripts/figure_cli.py crop-assets --spec ./crops.json --out-dir ./crops --output ./paper_crops_manifest.json

# 4. Strip pure-white backgrounds from studio 3D renders to clean RGBA cutouts
uv run skills/my-journal-figure-skill/scripts/figure_cli.py matte-3d --input ./raw_3d.png --tolerance 24 --output ./cutout.png

# 5. Standalone PyMuPDF preflight + 300 DPI contact sheet + Markdown provenance report
uv run skills/my-journal-figure-skill/scripts/figure_cli.py preflight-pdf --pdf ./fig_out/demo-cvpr.pdf --target-width-mm 174.0 --output ./fig_out/preflight.json
uv run skills/my-journal-figure-skill/scripts/figure_cli.py contact-sheet --inputs ./fig_out/demo-cvpr.pdf --dpi 300 --cols 1 --output ./fig_out/sheet.png
uv run skills/my-journal-figure-skill/scripts/figure_cli.py report --qa-json ./fig_out/qa.json --output ./fig_out/qa_report.md
```

---

## Supported Venue Presets (`venue_presets.json`)

These are configurable starting values. Check the target publication's template and the width actually used in the final document.

| Preset ID | Target Venue | Print Width | Typography Stack |
| :--- | :--- | :---: | :--- |
| `cvpr_double` | CVPR / ICCV / ECCV | `174.0 mm` | Bold Serif (`TeX Gyre Termes` / `Times New Roman`) |
| `ieee_double` / `ieee_single` | IEEE Trans. / T-RO / TPAMI / ICRA | `178.0 mm` / `88.0 mm` | Bold Serif |
| `neurips_full` | NeurIPS / ICML / ICLR | `139.7 mm` | Bold Serif |
| `nature_double` | Nature / Nature Communications | `180.0 mm` | Clean Sans / Serif |
| `aas_double` / `aas_single` | *Acta Automatica Sinica* / Chinese Journals | `172.0 mm` / `82.0 mm` | TrueType `SimHei` (weight `400`, 0 Type 3) + `SimSun` + `Times New Roman` (`min CJK >= 7.0 pt`) |

---

## Acknowledgements & License

- Built on top of **[Figo (`jzx05/PaperHarness`)](https://github.com/jzx05/PaperHarness)**, licensed under the **Apache License 2.0**. Huge thanks to the Figo contributors for the deterministic SVG rendering, 22-check geometry gate, curated icon/logo library, and `.drawio` export infrastructure.
- The demo uses example logos from Figo. Check the terms for each asset and its intended use separately.
- This repository itself is released under the **[MIT License](./LICENSE)**.
