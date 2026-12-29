# Figo scientific figure skill · v1.2

[简体中文](README.zh-CN.md) · [GitHub release](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/tag/v1.2) · [Installable ZIP](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.2/my-journal-figure-skill-v1.2.zip) · [Editable examples](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.2/figure-examples-v1.2.zip) · [Changelog](CHANGELOG.md)

[![License MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Built on Figo](https://img.shields.io/badge/Built%20on-Figo%20(PaperHarness)-10b981)](https://github.com/jzx05/PaperHarness)

**Show the transformation before naming the method.** Design, revise and review Chinese or English figures for scientific manuscripts. Use this skill for method diagrams, architecture, control, physical mechanisms and multi-panel reviews. Pair it with a plotting library for statistical charts.

![A* on a synthetic cost field, showing the expanded sets and routes before and after a new exclusion](docs/method-scene.png)

The same synthetic field, coordinates and endpoints serve both A* runs. The figure exposes expanded cells, the blocked region, actual routes and accumulated costs. The [numerical examples](skills/my-journal-figure-skill/examples/algorithm_cases.py) generate the underlying records offline.

## What changes in v1.2

| Task | Workflow |
|---|---|
| Study a strong reference | [Read each reference](skills/my-journal-figure-skill/references/reference_styles.md) for the focal subject, viewpoint, inputs, transformations and returns. Transfer only relationships justified in the new paper. |
| Show a physical subject | [Source and verify](skills/my-journal-figure-skill/references/physical_elements.md) a real view, measurement, CAD model, authorized paper panel or public photograph. When a conceptual view is missing, an agent can use an available image tool for an individual object, check its interfaces and disclose the illustration. |
| Explain a method | Prefer real observations and executed outputs. Consider a verified paper panel or accurate adaptation, a recognizable structure or the defining equation. A genuine mark may identify the platform. See the [algorithm atlas](skills/my-journal-figure-skill/references/algorithm_atlas.md). |
| Reduce visual clutter | [Four profiles](skills/my-journal-figure-skill/references/visual_review.md) flag prose density, long lines, repeated text boxes and possible strokes across labels. Compare drafts at equal print width for shrinking type, loss of imagery and new prose. |
| Review the paper | Retain [v1.1 manuscript checks](skills/my-journal-figure-skill/references/review_spec.md) for panels, equation references, asset claims, effective PPI, crop loss and selected draw.io differences. Verify scientific meaning and credit separately with the [reviewer guide](skills/my-journal-figure-skill/references/reviewer.md). |

## More reproducible examples

**Feedback and optimization.** The selected prediction, simulated response and residual update are computed together.

![A scalar receding horizon control example with candidate trajectories and a disturbance estimate](docs/method-control.png)

**Photo and observable result.** The same [CC0 photograph by Lav Varshney](skills/my-journal-figure-skill/examples/data/NOTICE.md) appears twice. A Harris detector supplies the ranked peaks and their locations on the right.

![Source photograph, Harris response, rank curve and 24 detected peaks](docs/method-evidence.png)

**A named architecture.** This small synthetic linear fit illustrates the [LoRA equation](https://arxiv.org/pdf/2106.09685#page=4). The same held-out input is evaluated with the frozen matrix and the adapted projection.

![Low-rank factors, frozen branch and eight matched output components](docs/method-lora.png)

[Build all four figures and read their captions](skills/my-journal-figure-skill/examples/README.md) · [Original bilingual pipeline](docs/showcase_preview.png) · [Skill entry point](skills/my-journal-figure-skill/SKILL.md)

## Installation

Extract the [complete skill ZIP](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.2/my-journal-figure-skill-v1.2.zip) into the agent's skills directory, typically `~/.agents/skills`. It should contain `my-journal-figure-skill/SKILL.md`. Alternatively, clone the repository. Save local edits before running the repository installers because they replace the target directory.

~~~sh
git clone https://github.com/duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
~~~

Run `.\install.ps1` in Windows PowerShell or `bash install.sh` on macOS or Linux. Pass `-Target "$HOME\.claude\skills"` or the first Bash argument to choose a different skills directory.

Use Python 3.10+ with `pymupdf>=1.24`, `pillow>=10` and `numpy>=1.26`, or `uv run scripts/figure_cli.py` for inline dependencies. For the full geometry gate, PDF, draw.io, SVG and 300 dpi PNG exports, set up [Figo / PaperHarness](https://github.com/jzx05/PaperHarness). Discovery checks `./Figo`, `../Figo` and `~/Figo`. Use `FIGO_HOME`, `--figo-root` or a local `~/.config/my-journal-figure-skill/figo-root.txt` for other locations. Keep each delivered SVG with its `assets` directory.

## Quick start

Ask an agent such as Codex, Claude Code or Antigravity to use the installed skill.

> Use my-journal-figure-skill to compare this draft with the reference. Preserve the evidence and conditions. Replace algorithm descriptions with matched outputs or the defining equation. Compare the versions at journal width and deliver the editable figure and review records.

Run these commands from the installed skill directory. Use a new diagnostic path each time. Replace sample filenames and plans with those of the current project.

~~~sh
python scripts/figure_cli.py --version
python scripts/figure_cli.py detect-env --output env.json
python scripts/figure_cli.py learn-style --input reference.png --profile scene --note "Compare the same subject at equal scale" --output style.json
python scripts/figure_cli.py check-plan --plan examples/scene_plan.json --output plan-check.json
python scripts/figure_cli.py visual-review --pdf new.pdf --profile scene --width-mm 172 --baseline old.pdf --reference style.json --output visual.json
python scripts/figure_cli.py review-figures --spec review.json --output findings.json
~~~

The other seven commands are `grid-sheet`, `crop-assets`, `matte-3d`, `gate-export`, `preflight-pdf`, `contact-sheet` and `report`. Use `--help` on a subcommand for options. The [print presets](skills/my-journal-figure-skill/references/venue_presets.json) include AAS 172/82 mm, IEEE 178/88 mm, CVPR 174 mm, NeurIPS 139.7 mm and Nature 180 mm. Check the publication's current template and final placement.

**Interpreting results.** For completed review reports, 0 means implemented checks are clear, 1 signals a block and 2 requests review. Errors may also return a nonzero code without a report. Without Figo, export still provides an SVG. An export requesting PDF checks via `--profile` reports `NOT_RUN` and returns 2 in this mode. Use `visual-review --final` to bind a manual inspection to the exact PDF hash. Local measurements cannot establish authorship, scientific validity or permission. Reference capture performs no training or OCR. Retrieval and image generation depend on the agent's available tools.

## Development and credits

Run `python -m unittest discover -s tests -v` in the repository root. See [Contributing](CONTRIBUTING.md).

Repository code is licensed under [MIT](LICENSE). Thanks to [Figo / PaperHarness](https://github.com/jzx05/PaperHarness) for geometry checks, fonts and export support. Image, font and logo terms remain separate. The examples use synthetic data and an attributed CC0 frame. User-provided reference figures and private papers are excluded.
