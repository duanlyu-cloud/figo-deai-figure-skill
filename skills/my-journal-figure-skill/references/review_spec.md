# Offline figure checks

This is the manuscript-level review. Use a separate [visual plan and print-width comparison](visual_review.md) to check module content and layout. The two schemas serve different purposes.

Run `python scripts/figure_cli.py review-figures --spec review.json --output findings.json`. Choose a new JSON output for each run. Paths in the spec are relative to the spec file. Use a single-page PDF per figure. The manuscript and the figure PDFs must be from the same revision.

```json
{
  "manuscript": "submission.pdf",
  "review_below_ppi": 300,
  "manifest": "crops.json",
  "equations": {"speed": "denotes the reference speed"},
  "figures": [
    {
      "id": "Fig. 2",
      "page": 5,
      "pdf": "art/flow.pdf",
      "svg": "art/flow.svg",
      "drawio": "art/flow.drawio",
      "print_width_mm": 172,
      "caption_start": "Fig. 2. (a)",
      "caption_end": "estimated speed.",
      "equation_refs": [["speed"]],
      "export_warnings": []
    }
  ]
}
```

- `page` is the 1-based PDF page. Provide unique start and end strings containing the caption's first and last words. Use the portion that actually names the panels. An absent or ambiguous delimiter leaves the caption unverified. Use `manuscript_sha256` at the top level to pin a reviewed build. A changed digest stops the run until the mapping is checked again.
- `equations` maps semantic keys to distinctive prose within the first 160 normalized characters **after** a standalone or right-aligned inline equation number `(3)` / `(3a)`, before the next number on that page. Both Unicode and whitespace are normalized. Ambiguous anchors require review. For each explicit reference in the figure's extracted text order, supply one array in `equation_refs`; for equation references located in the figure caption, supply `caption_equation_refs` in the same format. Use `[["start","end"], ["speed"], ["speed"]]` for one range and two repeated singles. Omit for no references. Compare the PDF and original TeX label definitions manually if reading order, numbering or fonts defeat extraction. Do not infer a global offset.
- The detector supports `式(3)`, `式(1)至式(4)`, `Eq. (3)`, `Eqs. (3)–(4)`, `Equation (3)` and parenthesized ranges. It compares panel labels `(a)`, `[a]`, `图 4(a)`, `Fig. 4(a)` and Nature-style standalone `a, b, ...` letters against caption panel clauses. Wrapped lines, outlines and rasterized text require manual review. Check all tables, chapters, citations, arrow meanings and physical units manually. Text containment is a consistency check, not a pixel comparison.
- Image PPI uses both placement axes and optionally scales them to `print_width_mm`. Default is the figure PDF's own width. The default 300 PPI is a screening threshold, configurable with `review_below_ppi`. It is not a universal venue rule. Inspect the bounding boxes in PDF points, allowing for cropping, interpolation and rotation. Pass any known export warnings from the same run as strings in `export_warnings`.
- The optional SVG scan covers local image elements under its directory. Use unique asset basenames. Supply a manifest with `items` keyed by filename. Missing entries, changed file hashes and usage drift are reported. Inspect masks, inlined vectors, symbols, logos and paths separately. A single manifest can combine multiple origins.

- For local raster images using `preserveAspectRatio="xMidYMid slice"` or other slice alignments, review viewport clipping above `review_slice_loss` (default 0.15, fraction of image area). This estimate uses unitless or px dimensions and excludes masks, earlier crops and later transforms. Check essential content even if the estimate is small.
- Pair an optional uncompressed `drawio` export with its SVG. The comparison flags direct SVG label rotations lost from matching text cells and unusual super/subscript equals signs. Matching is limited to plain text, inline transforms and cell styles. Group rotations, HTML, compressed diagrams and mark visibility still need rendering. These heuristic findings require inspection.

## Evidence records

`crop-assets` accepts `{"source_dir":"shots","crops":[…]}`, with `source_dir` relative to the working directory if supplied. Each crop takes `filename`, `source` and normalized `box` in left, top, right, bottom order plus the fields below. It computes the cropped file's SHA-256. Store these fields directly in other manifest entries as needed.

| Field | Meaning |
|---|---|
| kind, claim, target_figures, sha256 | Use original, generated, measured/measurement, simulation/computed, schematic/architecture/geometry, photo, cad, logo or reused/paper (unified aliases across plan.json and crops.json). Use original for your own source material. For external photos and CAD, supply the complete attribution and verification fields. Give a specific supported claim, list matching figure IDs, and hash the placed file. |
| attribution, source_url, source_panel | Authors and year, primary landing page (or `source`), figure and subpanel (or `panel`). |
| source_title, resolved_title | Expected full paper title and actual title read at the identifier. A mismatch is a conflict to investigate. |
| source_checked, claim_supported | Use booleans (`verified` is accepted as an alias for `source_checked`). Omit if unknown. Use false for a confirmed source or claim contradiction. |
| license, reuse_checked, credit, changes | Record terms (`terms` alias accepted), manual verification (`rights_checked` alias accepted), final credit and transformations. Use true only after checking the individual panel. |
| disclosure | Wording to distinguish generated imagery, simulations and schematics from observations. |

For entirely original or generated assets the source-paper fields are optional. Keep the underlying data or generation record. Use a separate record for each changed crop. No URLs are fetched. A filled form cannot establish scientific validity or reuse rights.

### One file supporting different claims

If the same image appears in several figures, keep its identity and terms on the asset. Use `claims_by_figure` with the exact IDs from `target_figures` whenever the inference differs. Each use needs its own claim and support decision. An absent decision stays open even if another use passes. A file-wide false flag still blocks every use. The tool reports these human findings and does not infer them from pixels. Revisit them after the artwork changes. For repeated uses within one figure, track the individual panel locations manually.

```json
{
  "target_figures": ["Fig. 2", "Fig. 6"],
  "claims_by_figure": {
    "Fig. 2": {"claim": "Simulated trajectory", "claim_supported": true},
    "Fig. 6": {"claim": "Field accuracy", "claim_supported": false, "review_note": "The source shows only simulation."}
  }
}
```

Exit codes are 0 for no detected issue, 1 for a blocking finding or execution error, 2 for manual review. A valid findings file distinguishes a completed audit from a failed run. All outcomes require visual and scientific review.
