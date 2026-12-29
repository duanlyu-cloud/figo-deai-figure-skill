# Visual grammar for scientific diagrams

## 1. Composition

Start with the relationship the reader must recover. Remove decorative chrome, repeated stage headings, branding unrelated to the method and unnecessary panels. Use short labels as a default. Keep essential qualifiers, units and signal names. Put long derivations and source credits in the caption. Use whitespace or light rules before adding another frame. Choose one dominant reading path, with visible start, end and exception routes.

## 2. Evidence at print scale

For physical subjects, apply the [asset selection and verification workflow](physical_elements.md). Prefer identifiable author photographs, observed outputs or verified CAD. Look up a suitable classic paper or leading journal figure if needed. For an illustrative object with no suitable source, use an image model when allowed and disclose the result. Keep overlays and data-driven geometry editable. Avoid drawing complex physical subjects entirely from generic code primitives.

Select the least ambiguous representation. A diagram can explain a coupling more clearly than a photograph. Use measurements for magnitude, mechanisms for causality and images for visible phenomena. Group assets by evidence type. Keep a scale bar and source whenever scale matters. A label over a generated render must not suggest an observed device or a measured segmentation. Do not place two unrelated studies on a shared axis. Verify every borrowed panel using [the reviewer guide](reviewer.md).

<a id="algorithm-panels"></a>

### Algorithm panels and method comparisons

- Pick the change a reader should see. For segmentation, pair one frame with its actual mask or candidate map. For planning, hold start, goal and map extent fixed and show the obstacle, search or cost field, and revised route. For estimation or control, pair missing observations, uncertainty or constraints with their effect on the state or trajectory. Use a shared visual anchor across stages. Follow the user’s reference for reading order and relative prominence, without copying unrelated content.
- For a named method, prefer measured or executed outputs. Next consider a verified, reusable original panel. Trace the dataset, metric, operating conditions, axes, identity of the method and exact figure credit. A classic example may explain the mechanism. A claim of state-of-the-art performance needs a dated, comparable benchmark. Never relabel a baseline as a newer algorithm.
- If a suitable panel is unavailable, run an appropriate method on a disclosed example and retain code, inputs, parameters and seed. Identify synthetic cases at the panel or in a clearly keyed caption. Keep independent examples separate from measured results. A generated illustration may show component structure, geometry or a conceptual interaction. Never generate a benchmark, measured trace, simulation result, mask or confidence band as visual filler.
- Inspect at the same print width as the previous version. Cover module names and check whether the transformation and direction can be recovered from the remaining marks. If a paragraph or a generic box still carries the main point, change the representation. Keep short signal names, decision conditions, scales, uncertainty and legible keys. Preserve equations and quantitative plots where these already express the claim directly.

## 3. Reference Color Palette & Surface Hierarchy

Treat these colors as defaults. Follow the reference roles and publication requirements when they differ. Use a `#FFFFFF` canvas with high-contrast dark ink (`#111827`) and flat, low-saturation semantic fills:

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

- Use aligned grids for controlled comparisons. For loops, route return edges through open channels and mark junctions. Avoid line crossings where possible. Directly name flows and distinguish them in grayscale using dash patterns, arrowheads or text. Each visual encoding needs one consistent meaning.
- Choose palettes and stroke widths at intended print scale. The tokens above are examples. Test that status changes remain visible without hue.
- **Strict 6-layer SVG stacking order** (back to front):
  1. `layer-bg` (page hairlines, standalone backdrops, footer rules)
  2. `layer-groups` (zones, containers, backdrop terrain PNGs)
  3. `layer-nodes` (boxes, diamonds, circles, pills)
  4. `layer-assets` (foreground PNG vignettes & 3D cutouts)
  5. `layer-edges` (`macro_arrow`, semantic `edge` paths, label white background pills)
  6. `layer-text` (ALL `<text>` elements — strictly topmost!)

---

## 5. Typography and export

- Calculate physical size as font_px × printed_width_mm × 72 / (canvas_width_px × 25.4). At 172 mm on a 1300 px canvas, 19 px is about 7.13 pt. Use the actual placement and current venue template. Presets are starting values.
- In the Chromium workflow avoid synthetic bold for SimHei. Use weight 400 for that face. Use a real Latin bold face for math and test small indices. In JournalCanvas use rich-text spans such as `{bi:T}_{i:b}^{i:n}`. Avoid full CJK words in scaled subscripts.
- In Figo supply the group owner for labels and vignettes. On Windows use `project_root=None` in Pack.create where symlink privileges are unavailable. The CLI handles this.
- Test PDF fonts, visual glyphs, contrast and content at final width. A large raster share can be appropriate for field imagery. A tiny raster can still hide illegible labels. Evaluate effective PPI and actual text size independently. Compare exports where an editable file is required.
