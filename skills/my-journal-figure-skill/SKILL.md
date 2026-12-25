---
name: my-journal-figure-skill
description: >-
  Top-journal "De-AI" concrete-visual scientific figure toolkit built on Figo
  (PaperHarness) for Chinese and English venues (CVPR, NeurIPS, ICRA, IEEE
  Transactions, Nature, Acta Automatica Sinica). Use when designing, upgrading,
  or de-AI-ifying scientific flowcharts, architecture diagrams, system
  pipelines, closed-loop frameworks, or mechanism schematics using real
  open-access frontier-paper visuals, official tech logos, alpha-matted 3D
  renders, minimal text per box, editable SVG/draw.io/PDF outputs, and
  automated Figo + PyMuPDF publication preflight QA. Not for pure statistical
  charts (use scientific-visualization).
---

# My Journal Figure Skill (Top-Journal De-AI Scientific Figure Toolkit)

## Overview

A reusable, venue-adaptable workflow and Python toolkit built on top of **[Figo (`PaperHarness`)](https://github.com/jzx05/PaperHarness)** for producing publication-grade scientific **flowcharts, architecture diagrams, system pipelines, closed-loop frameworks, and mechanism schematics** — turning generic "AI-looking box diagrams" into intuitive, concrete, top-journal visuals:

1. **Strict Paper Grounding & Minimal Box Copy**: Extract only authentic modules, I/O signals, tensor shapes, equations, and cross-references from the paper. Keep each box to **1–4 concise words/symbols** (zero prose walls or numbered bullet cards).
2. **Concrete Visuals First (3-Tier Asset Strategy)**: Replace abstract empty boxes with real open-access frontier-paper visuals (CC BY 4.0 / arXiv) and official tech vector logos (`PyTorch`, `NVIDIA`, `OpenAI`, `Python`, etc.), using zero-text alpha-matted 3D renders only when no real visual exists.
3. **Portable Top-Journal SVG Kit** ([scripts/journal_svg_kit.py](./scripts/journal_svg_kit.py)): 6-layer semantic SVG builder with CVPR/IEEE/Nature visual grammar, TrueType CJK + Latin + Math rich text (0 Type 3 / 0 tofu), and decoupled cross-reference dictionaries.
4. **Automated Hard-Gate & Publication Preflight CLI** ([scripts/figure_cli.py](./scripts/figure_cli.py)): Auto-detects local `Figo` (`PaperHarness`) for 22-check geometry/provenance gating + `.drawio` export, with graceful standalone fallback, exact millimeter print scaling, PyMuPDF font/size/raster auditing, 300 DPI contact sheets, and copyright attribution reports.

Read [references/visual_grammar.md](./references/visual_grammar.md) and [references/venue_presets.json](./references/venue_presets.json) before drafting a new figure.

---

## Dependencies

- **`uv`**: Preferred Python runner (`uv run`) when running outside a Figo `.venv`.
- **Open-access literature search tools / browser**: Used in Stage 2 to locate CC BY 4.0 / arXiv frontier-paper visuals before cropping.
- **Figo (`PaperHarness`)** (auto-detected): Checked in order: `--figo-root` → `FIGO_HOME` → `./Figo` → `~/Figo`. When present, enables full 22-check `SCENE_CHECKS`, `provenance_findings`, curated `IconLibrary` (`logos/*`, `tabler/*`, `lucide/*`), and verified `.drawio` export. When absent, `figure_cli.py` notifies the user and falls back cleanly to standalone SVG export.
- **Complementary boundary**: Route pure statistical data plots (bar/box/scatter/heatmap charts) to dedicated statistical plotting tools (e.g., Matplotlib / `scientific-visualization`).

---

## Quick Start

Assume `<SKILL_DIR>` points to your installed `my-journal-figure-skill` directory (e.g., `~/.agents/skills/my-journal-figure-skill`):

1. **Detect environment & Figo engine**:
   ```bash
   uv run <SKILL_DIR>/scripts/figure_cli.py detect-env --output env_check.json
   ```

2. **Build, gate-check, and export a figure builder script** (see [examples/demo_pipeline_figure.py](./examples/demo_pipeline_figure.py)):
   ```bash
   uv run <SKILL_DIR>/scripts/figure_cli.py gate-export \
     --script <SKILL_DIR>/examples/demo_pipeline_figure.py \
     --func build_demo_figure \
     --fig-id demo-pipeline \
     --title "Embodied Pipeline Overview" \
     --venue cvpr_double \
     --out-dir ./fig_out \
     --output ./fig_out/demo_qa.json
   ```

3. **Run standalone PyMuPDF preflight & build a 300 DPI visual review contact sheet**:
   ```bash
   uv run <SKILL_DIR>/scripts/figure_cli.py preflight-pdf --pdf ./fig_out/demo-pipeline.pdf --target-width-mm 174.0 --output ./fig_out/preflight.json
   uv run <SKILL_DIR>/scripts/figure_cli.py contact-sheet --inputs ./fig_out/demo-pipeline.pdf --dpi 300 --cols 1 --output ./fig_out/review_sheet.png
   ```

---

## 4-Stage De-AI Scientific Figure Workflow

### Stage 1: Paper Extraction & Organic Layout Plan
- Extract **only authentic** modules, inputs/outputs, tensor dimensions, equations, and cross-references from the paper's Method/manuscript. Never fabricate mechanisms.
- Pick a preset from [references/venue_presets.json](./references/venue_presets.json) (`cvpr_double` 174 mm, `ieee_double` 178 mm, `ieee_single` 88 mm, `neurips_full` 139.7 mm, `nature_double` 180 mm, `aas_double` 172 mm, `aas_single` 82 mm, or custom `--width-mm`).
- Design an **organic visual flow** (top scenario visual strip → transformation → dashed output + compact decision loop + `Algorithm/Model Pool`), avoiding rigid symmetrical PPT grids. Enforce **1–4 short words or symbols per box**.

### Stage 2: Three-Tier Concrete Asset Curation
Follow [references/visual_grammar.md](./references/visual_grammar.md):
1. **Open-Access Frontier Paper Visuals** (preferred): Search open-access **CC BY 4.0** journals first, then **arXiv** preprints. Run `figure_cli.py grid-sheet` to inspect 10% normalized coordinates, then run `figure_cli.py crop-assets` to produce clean borderless sub-panels and `paper_crops_manifest.json` (with full citation & license).
2. **Official Technical Logos & Curated Icons**: For mature models/frameworks (PyTorch, NVIDIA, OpenAI, TensorFlow, Python, etc.), embed crisp vector logos via `zoo_tile()` / `place_icon()`.
3. **Zero-Text 3D Hardware Renders (Fallback)**: Only when no clean real image exists for a physical system, generate a pure-white studio 3D render with **zero text**, then strip the background cleanly via `figure_cli.py matte-3d`.
- **Fallback rule**: If a paper site is unreachable or image generation hits rate limits (HTTP 429/503), gracefully degrade down the tier stack (OA crop → official logo → 3D matte / clean vector schematic) and record the fallback transparently.

### Stage 3: Semantic Vector Composition (`journal_svg_kit.py`)
Write a clean builder function returning a `JournalCanvas` (from [scripts/journal_svg_kit.py](./scripts/journal_svg_kit.py)):
- Use `zone(..., style="soft"|"dashed"|"pill_header")`, `box(..., tone="emerald"|"lavender"|"sky_strong"|"mint"|"cream"|"coral"|"white")`, `diamond()`, `pill()`, `zoo_tile()`, `vignette()`, `macro_arrow()`, `edge()`, and `footer()`.
- Pass `owner=<group_id>` on every `vignette()` and `label()` inside a zone so `text_over_image` validates ownership cleanly.
- Route return feedback loops through dedicated open channels (`0` edge crossings).
- Never apply `font-weight="bold"` to `SimHei`; keep all CJK text `>= 19.0 px` on a `1300 px` canvas (`>= 7.13 pt` at `172.00 mm`).

### Stage 4: Hard-Gate Export, Two-Round Visual QA & Provenance Report
1. Run `figure_cli.py gate-export` to produce exact-width `.pdf`, editable `.svg`, editable `.drawio` (when Figo is active), `300 DPI .png`, and `qa.json`.
2. Confirm **0 Error, 0 Warning, 0 Provenance issues, 0 Tofu, 100% TrueType font embedding, and `max_image_area_share <= 0.35`**.
3. Run `figure_cli.py contact-sheet` and visually inspect the 300 DPI PNG (**Round 1**). Fix any micro-overlap, clipped crop margin, or cramped spacing, then re-run `gate-export` and verify both the updated contact sheet and compiled paper PDF (**Round 2**).
4. Generate the final QA & copyright attribution table via `figure_cli.py report` (template: [references/provenance_template.md](./references/provenance_template.md)).

---

## Utility Scripts (`scripts/figure_cli.py`)

All subcommands write structured results to `--output` (concise stdout) and exit with code `1` on errors:

| Subcommand | Purpose | Example |
| :--- | :--- | :--- |
| `detect-env` | Probe Figo root, Chromium, PyMuPDF, Pillow, presets | `figure_cli.py detect-env --output env.json` |
| `grid-sheet` | Overlay 10% coordinate grids on raw screenshots | `figure_cli.py grid-sheet --input-dir ./shots --cols 3 --output grid.png` |
| `crop-assets` | Batch crop OA sub-panels & emit provenance manifest | `figure_cli.py crop-assets --spec crops.json --out-dir ./crops --output manifest.json` |
| `matte-3d` | Flood-fill & feather white background to RGBA | `figure_cli.py matte-3d --input raw.png --tolerance 24 --output cutout.png` |
| `gate-export` | Build SVG, run Figo gate (or fallback), scale PDF | `figure_cli.py gate-export --script fig.py --func build --fig-id f1 --title "T" --venue cvpr_double --out-dir ./out --output qa.json` |
| `preflight-pdf` | PyMuPDF font/size/tofu/width/raster audit | `figure_cli.py preflight-pdf --pdf f1.pdf --target-width-mm 174.0 --output audit.json` |
| `contact-sheet` | Render PDFs/PNGs to 300 DPI review sheet | `figure_cli.py contact-sheet --inputs f1.pdf f2.pdf --dpi 300 --cols 2 --output sheet.png` |
| `report` | Generate Markdown QA + OA copyright table | `figure_cli.py report --qa-json qa.json --manifest manifest.json --output report.md` |

---

## Rate Limiting & Copyright Compliance

- **Polite OA acquisition**: Use dedicated literature-search tools first; direct HTTP helpers enforce `time.monotonic()` cross-process rate limiting (`<= 1 req/s`), exponential backoff on `5xx`, and raise `RateLimitError` on HTTP `429`.
- **Image generation pacing**: Limit concurrent 3D renders to 1–2 at a time; degrade gracefully to official logos or vector schematics on `429`/`503`.
- **License hygiene**: Prioritize **CC BY 4.0**; clearly flag **arXiv** preprints without explicit CC-BY licenses in the generated Markdown provenance table so authors can confirm reuse permissions or swap individual thumbnails in `.drawio`/`.svg` prior to camera-ready submission.

---

## Common Mistakes

1. **Applying `font-weight="bold"` to `SimHei`**: Triggers Chromium Skia faux-bold Type 3 fonts (`n/a`), failing publisher preflight. Always use `SimHei` at weight `400` and bold `Times New Roman` for Latin/math.
2. **Stuffing multi-sentence descriptions into boxes**: Makes figures look AI-generated and unreadable at print column width. Move prose to the LaTeX caption; keep boxes to 1–4 short words + compact symbols.
3. **Leaving stray axis ticks or foreign letters on cropped paper panels**: Always run `grid-sheet` first and visually inspect the crop contact sheet before embedding.
4. **Skipping Windows `project_root=None` in Figo `Pack.create()`**: Non-admin Windows raises `WinError 1314` on symlinks; `figure_cli.py gate-export` handles this automatically.
