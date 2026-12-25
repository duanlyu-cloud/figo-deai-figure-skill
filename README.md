# Figo De-AI Scientific Figure Skill (`figo-deai-figure-skill`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Built on Figo](https://img.shields.io/badge/Built%20on-Figo%20(PaperHarness)-10b981)](https://github.com/jzx05/PaperHarness)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex-6366f1)](#installation)

**[English](./README.md) | [简体中文](./README.zh-CN.md)**

A **top-journal "De-AI" scientific figure agent skill** built on top of **[Figo (`PaperHarness`)](https://github.com/jzx05/PaperHarness)** — tailored specifically for **scientific flowcharts, architecture diagrams, system pipelines, closed-loop frameworks, and mechanism schematics** targeting top English & Chinese venues (**CVPR, NeurIPS, ICRA, IEEE Transactions, Nature, *Acta Automatica Sinica***).

> **Why this skill?**
> Off-the-shelf AI diagram generators often produce "SaaS dashboard" clutter: thick colored sidebars, drop shadows, repetitive empty boxes stuffed with prose paragraphs, hallucinated modules, crossed arrows, and unembedded/tofu fonts.
> **`figo-deai-figure-skill`** turns AI-assisted figure creation into a **concrete, scientific, top-journal workflow**: minimal words per box, real open-access frontier-paper visuals & official tech logos first, strict 6-layer editable vector SVG/draw.io/PDF outputs, and automated 22-check Figo + PyMuPDF publication preflight QA.

![Top-Journal De-AI Showcase](./docs/showcase_preview.png)

---

## Core Design Philosophy ("De-AI" for Top Venues)

| Generic AI Diagram Cliché | This Skill's Top-Journal Standard |
| :--- | :--- |
| Thick colored top/left bars, shadows, neon gradients | Pure `#FFFFFF` canvas, crisp `2.0 px` `#111827` borders, clean low-saturation flat fills |
| Multi-sentence prose & bullet lists stuffed inside boxes | **1–4 concise terms or compact math symbols per box** (explanations belong in the LaTeX caption) |
| Abstract empty rectangles for mature models/scenes | **3-tier concrete visuals**: (1) CC BY 4.0 / arXiv real plots & imagery → (2) Official SVG logos (`PyTorch`, `NVIDIA`, `Python`, etc.) in a `Model/Algorithm Pool` → (3) Zero-text alpha-matted 3D renders |
| Static uneditable PNGs or broken CJK Type 3 fonts | Editable **`.svg`** + **`.drawio`** + exact print-width lossless **`.pdf`** (`174 mm` / `178 mm` / `172 mm` / `139.7 mm` / `180 mm`) with **100% TrueType embedding & 0 tofu** |
| Single-shot generation with hidden overlaps | **Figo 22-check Hard Gate** (`0 Error / 0 Warning / 0 Provenance`) + **PyMuPDF preflight** + mandatory **2-round 300 DPI visual review** |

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
        ├── SKILL.md                   # 4-stage workflow, hard rules, CLI manual & pitfalls
        ├── scripts/
        │   ├── figure_cli.py          # 8-subcommand CLI (env, grid, crop, matte, gate-export, preflight, contact-sheet, report)
        │   └── journal_svg_kit.py     # Portable 6-layer SVG engine (Figo + standalone fallback)
        ├── references/
        │   ├── visual_grammar.md      # CVPR / IEEE / Nature De-AI visual rules
        │   ├── venue_presets.json     # Print-width & typography presets (CVPR, IEEE, NeurIPS, Nature, AAS)
        │   └── provenance_template.md # Open-access copyright attribution & QA report template
        └── examples/
            └── demo_pipeline_figure.py
```

---

## Installation

### 1. Install the Agent Skill

**Windows (PowerShell):**
```powershell
git clone git@github.com:duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
.\install.ps1
```
*(Installs to `~/.agents/skills/my-journal-figure-skill` by default; pass `-Target "$HOME\.claude\skills"` or `-Target "$HOME\.gemini\config\skills"` for other agent roots.)*

**macOS / Linux:**
```bash
git clone git@github.com:duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
bash install.sh
```

### 2. Optional (Recommended): Connect [Figo (`PaperHarness`)](https://github.com/jzx05/PaperHarness)

For the full **22-check geometry/overlap Hard Gate**, curated official tech logo library (`logos/*`, `tabler/*`), and automatic **`.drawio` + Chromium TrueType PDF** export:
1. Clone and set up [Figo (`jzx05/PaperHarness`)](https://github.com/jzx05/PaperHarness) in `./Figo`, `~/Figo`, or point `FIGO_HOME` to your Figo directory.
2. `figure_cli.py` automatically detects Figo (`--figo-root` → `FIGO_HOME` → `./Figo` → `~/Figo`) and delegates into its isolated `.venv`! Without Figo, `figure_cli.py` gracefully falls back to standalone SVG generation + PyMuPDF preflight.

---

## Quick Start

### Via Natural Language in Your Coding Agent
Once installed, simply prompt your agent (Antigravity, Claude Code, Codex, etc.):
> *"Use `my-journal-figure-skill` with the `cvpr_double` (or `ieee_double` / `aas_double`) preset to redesign Figure 2 from my Method section. Replace verbose text blocks with real open-access visuals and official logos, keep boxes concise, and deliver editable `.svg`, `.drawio`, and an exact-width `.pdf` passing all QA checks."*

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
- Official brand/tech logos shown in the showcase (`PyTorch`, `NVIDIA`, `Python`) come from Figo's curated icon pack (`CC0-1.0`).
- This repository itself is released under the **[MIT License](./LICENSE)**.
