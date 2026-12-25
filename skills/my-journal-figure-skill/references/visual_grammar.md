# Top-Journal "De-AI" Concrete-Visual Grammar

This reference distills the visual rules that separate genuine CVPR / NeurIPS / IEEE T-RO / Nature / *Acta Automatica Sinica* figures from generic "AI-generated SaaS dashboard" box diagrams.

---

## 1. The Anti-AI Checklist (Mandatory Bans)

Never include any of the following in academic figures:
- **Zero drop shadows, glows, neon gradients, or 3D bevels** (and avoid SVG `<filter>`, `<pattern>`, or semi-transparent `<linearGradient>` that trigger Chromium rasterization).
- **Zero thick colored top-bars or left-bars** on cards (instant "AI dashboard" tell).
- **Zero heavy full-width panel divider bars + vertical accent pills**.
- **Zero walls of text or numbered bullet lists inside boxes**:
  - Each module box holds **1 concise title (1–4 words / 2–8 CJK chars)** + at most **1 compact symbol / equation / parameter tag**.
  - Detailed explanations belong in the LaTeX `\caption` / `\bicaption`, NOT inside diagram boxes!
- **Zero fabricated modules**: Every block, symbol, tensor dimension, arrow, and equation reference must exist verbatim in the paper's Method/manuscript.

---

## 2. Three-Tier Concrete Asset Priority ("现成优先，具象替代模块块")

Do not redraw classic mature models or physical scenes as abstract empty rectangles:

1. **Tier 1 (Preferred) — Real Open-Access Frontier Paper Visuals**:
   - Real field imagery, real experimental plots, real SLAM/point-cloud maps, real simulation trajectories, or canonical method thumbnails from **CC BY 4.0** journals (*Nature Commun.*, *Sci. Adv.*, *Front. Robot. AI*, *Sensors*, etc.) or **arXiv** preprints.
   - Always inspect with a 10% normalized coordinate grid (`figure_cli.py grid-sheet`) before cropping (`figure_cli.py crop-assets`) so zero stray tick marks, clipped axes, or foreign panel letters survive.
   - Always record source attribution & license in `paper_crops_manifest.json` and `provenance.json`.
2. **Tier 2 — Official Technical Logos & Clean Curated Icons**:
   - For mature classic models/frameworks (PyTorch, TensorFlow, OpenAI, NVIDIA, Hugging Face, Python, etc.), embed crisp official vector logos from Figo's `IconLibrary` (`logos/*`, CC0-1.0) or clean monochrome icons (`tabler/*`, `lucide/*`, `carbon/*`).
   - Group related classic tools inside a borderless soft-gray **`Model Zoo` / `Algorithm Pool`** zone (`#F3F4F6`) using `zoo_tile()` (thumbnail or logo on top, 1–2 word label underneath).
3. **Tier 3 — Zero-Text Isolated 3D Renders (Fallback for Missing Hardware Entities)**:
   - When a custom physical platform (e.g., crawler, AUV, vessel, manipulator) has no suitable clean open-access image, generate a pure-white studio 3D render with **zero text**, then strip the white background cleanly via `figure_cli.py matte-3d` to RGBA PNG.
   - Keep every single raster asset area `<= 35%` of total canvas area so text, boxes, formulas, and arrows remain 100% crisp vector.

---

## 3. Reference Color Palette & Surface Hierarchy

Pure crisp `#FFFFFF` canvas with high-contrast dark ink (`#111827`) and flat, low-saturation semantic fills:

| Token | Fill | Border | Semantic Role |
| :--- | :--- | :--- | :--- |
| `emerald` | `#63CAA7` | `#111827` (`2.0 px`) | Core AI / primary decision / online estimator hub |
| `lavender` | `#E9D9F9` | `#111827` (`2.0 px`) | Executor / controller / fusion engine |
| `sky_strong` | `#8CCBF5` | `#111827` (`2.0 px`) | Key transformation / mapping / outer-loop stage |
| `sky` | `#DFF1FD` | `#111827` (`2.0 px`) | Secondary pipeline or perception module |
| `mint` | `#B8EAD8` | `#111827` (`2.0 px`) | Decision diamond (`?`) / verified normal state |
| `cream` | `#FDECC8` | `#111827` (`2.0 px`) | Caution / degradation / intermediate calibration |
| `coral` | `#FDE2E2` | `#B91C1C` (`2.0 px`) | Safety barrier (CBF) / hard constraint / emergency |
| `white` | `#FFFFFF` | `#111827` (`2.0 px`) | Standard backend / frontend / neutral I/O module |
| `mist` | `#F3F4F6` | `none` | Borderless soft container (`Model Zoo` / scenario strip) |
| `dashed` zone | `#FFFFFF` | `#1E3A5F` (`2.0 px`, `7 5`) | Visual output container (`Generated atlases` / maps) |
| `macro_blue` | `#90CCF8` | `none` | Broad visual stage-transition block arrow |

---

## 4. Layout & Flow Grammar

- **Prefer organic visual flow over rigid symmetrical PPT grids**: e.g., Top scenario visual strip (`Entity + Input Views` $\rightarrow$ `macro_arrow` $\rightarrow$ `Visual Transform` $\rightarrow$ `macro_arrow` $\rightarrow$ `Dashed Output Container`) feeding downward into a compact bottom closed loop (`Core Hub` + `Decision Diamond` + `Algorithm Pool` + `Executor` + `Output`).
- **Planar routing (0 edge crossings)**: Stagger secondary boxes horizontally when a feedback loop returns upward so return lines travel through dedicated open channels with zero crossings against downward edges.
- **Strict 6-layer SVG stacking order** (back to front):
  1. `layer-bg` (page hairlines, standalone backdrops, footer rules)
  2. `layer-groups` (zones, containers, backdrop terrain PNGs)
  3. `layer-nodes` (boxes, diamonds, circles, pills)
  4. `layer-assets` (foreground PNG vignettes & 3D cutouts)
  5. `layer-edges` (`macro_arrow`, semantic `edge` paths, label white background pills)
  6. `layer-text` (ALL `<text>` elements — strictly topmost!)

---

## 5. Typography & Chromium TrueType PDF Rules (Critical)

1. **NEVER apply `font-weight="bold"` to `SimHei`**: Chromium Skia synthesizes faux-bold as unembedded **Type 3** (`n/a`) fonts, breaking journal submission preflight! Use `'PH Termes', 'SimHei', sans-serif` at `font-weight="400"` for bold-appearance Chinese headings.
2. **Rich inline math without `xelatex` fragility**: Use TrueType `Times New Roman` `<tspan>` styling (`{b:T}`, `{i:q}`, `{bi:T}`, `_{i:b}`, `^{i:n}`) and vector fraction bars — zero Type 3 fonts, zero tofu, 100% editable in `.drawio`.
3. **Never place CJK inside `_{...}` or `^{...}`** (0.72× scaling drops CJK below the 7 pt legibility floor).
4. **Legibility floor at print scale**:
   - On a `1300 px` canvas scaled to `172.00 mm` (`487.56 pt`), `1 px = 0.375 pt`, so **all CJK text must be `>= 19.0 px` (`>= 7.13 pt`)**.
   - On a `1300 px` canvas scaled to `178.00 mm` (IEEE double-col), `1 px = 0.388 pt`, so English labels `>= 17.5 px` (`>= 6.79 pt`).

---

## 6. Two-Round Visual QA Protocol

Never ship a figure after a single render:
- **Round 1 (Automated Gate + First Visual Read)**: Run `figure_cli.py gate-export` + `contact-sheet`, verify `0 Error / 0 Warning / 0 Provenance / 0 Tofu / minCJK >= 7.0 pt / maxImg <= 35%`, then inspect the 300 DPI PNG at high resolution for arrow crossings, tight label clearance, clipped crop margins, or imbalanced whitespace.
- **Round 2 (Polish + Print-Context Verification)**: Fix every visual defect, re-run the hard gate, verify in the compiled paper PDF (at actual 1:1 print column width), and confirm legibility when zoomed out to full-page reading scale.
