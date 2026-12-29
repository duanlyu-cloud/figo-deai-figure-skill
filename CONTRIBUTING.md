# Contributing to `figo-deai-figure-skill`

Contributions that improve top-journal visual quality, add verified venue presets, or harden the SVG/CLI preflight pipeline are welcome!

## Development Guidelines

1. **Zero Private Data**: Never commit manuscript drafts, private local file paths, or API tokens.
2. **Preserve Core De-AI Invariants**:
   - Keep `journal_svg_kit.py` compatible with both Figo (`PaperHarness`) and standalone fallback mode.
   - Never apply `font-weight="bold"` to CJK `SimHei` (prevents Chromium Skia Type 3 fonts).
   - Keep all CLI subcommands writing structured data to `--output` files with concise stdout.
3. **Open-Access Asset Hygiene**: Any example assets added to the repository must be synthetic, `CC0-1.0`, or `CC BY 4.0` with explicit attribution.

## Submitting a Pull Request

1. Fork the repository and create a topic branch (`feat/...` or `fix/...`).
2. Run syntax & preset checks locally:
   ```bash
   python -m unittest discover -s tests -v
   python -m py_compile skills/my-journal-figure-skill/scripts/*.py skills/my-journal-figure-skill/examples/*.py
   python -c "import json; json.load(open('skills/my-journal-figure-skill/references/venue_presets.json', encoding='utf-8'))"
   ```
3. Open a pull request describing the venue preset, visual improvement, or bug fix (attach before/after 300 DPI PNGs for visual changes).
