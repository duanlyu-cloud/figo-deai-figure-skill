# Figo 去 AI 味顶刊科研绘图 Skill (`figo-deai-figure-skill`)

**[下载 v1.1](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/tag/v1.1)** · [相对 v1.0.0 的改进](CHANGELOG.md) · [逐图审稿指南](skills/my-journal-figure-skill/references/reviewer.md) · [检查配置说明](skills/my-journal-figure-skill/references/review_spec.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Built on Figo](https://img.shields.io/badge/Built%20on-Figo%20(PaperHarness)-10b981)](https://github.com/jzx05/PaperHarness)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex-6366f1)](#安装指南)

**[English](./README.md) | [简体中文](./README.zh-CN.md)**

面向中英文论文的科研绘图与审稿技能。可绘制可编辑的流程图、架构图、控制闭环和机理图，也能将已有图件与编译稿逐项比对。v1.1 新增子图标记、公式引用、有效分辨率、裁切、素材用途和部分 draw.io 差异检查。科学论断和复用依据需由审稿人核实。

**具体对象优先使用实体素材。** 设备、部件与环境优先选实物照片、真实观测或已核实的 CAD。必要时引用经典论文和高水平期刊的合适子图，或在允许时调用生图模型生成有明确标注的单体示意。用代码精确处理版式、数据、公式与连线。详见[实体素材选取、生成与验收](skills/my-journal-figure-skill/references/physical_elements.md)。

![顶刊去 AI 味科研绘图示例](./docs/showcase_preview.png)

---

## 核心特色：如何彻底“去 AI 味”？

| 传统 AI 绘图的典型问题 | 本 Skill 的顶刊出版级标准 |
| :--- | :--- |
| 厚彩色顶条/侧边条、阴影、发光渐变、花哨装饰图标 | 纯白 `#FFFFFF` 画布、高对比 `#111827` `2.0 px` 清晰边框、低饱和平面语义色块 |
| 框内塞满大段说明文字与 `(1)(2)(3)` 长句列表 | **每框严控 1–4 个极简短词或核心数学符号**（详细阐释回归 LaTeX 图注） |
| 素材与论断脱节 | 对照正文、原始图注与数据，区分实测、仿真、生成图与作者示意，按印刷尺寸取舍 |
| 字号偏小或导出失真 | 核对 PDF 里的字体嵌入、缺字、印刷尺寸及可编辑版的对应效果 |
| 文字重叠或连线遗漏 | 有 Figo 时运行几何检查，再分别查看独立图件与排版后的整页 |

> **适用边界**：专注**流程图、结构图、架构图、系统闭环图与多面板总览图**；纯统计数据图（柱状图、箱线图、散点分布等）建议搭配 Matplotlib/Seaborn 或统计绘图 Skill 使用。

---

## 仓库目录结构

```text
figo-deai-figure-skill/
├── README.md                          # 英文说明文档
├── README.zh-CN.md                    # 中文主说明文档
├── LICENSE                            # MIT 开源协议
├── install.ps1 / install.sh           # Windows / macOS / Linux 一键安装脚本
├── docs/
│   └── showcase_preview.png           # 300 DPI 中英文顶刊示例图（CVPR 174 mm + 中文 172 mm）
└── skills/
    └── my-journal-figure-skill/       # 标准 Agent Skill 目录（开箱即用）
        ├── SKILL.md                   # 设计、修改、审稿、检查入口
        ├── scripts/
        │   ├── review_figures.py      # 稿件、公式、子图、素材、裁切、可编辑版检查
        │   ├── figure_cli.py          # 9 子命令 CLI（图文审查、环境探测、网格裁图、3D 抠图、门控导出、PDF 预检、拼图、版权报告）
        │   └── journal_svg_kit.py     # 可移植 6 层顶刊 SVG 构图套件（兼容 Figo / 独立降级双模式）
        ├── references/
        │   ├── physical_elements.md   # 实物取材、经典论文选图、生图提示与验收
        │   ├── reviewer.md            # 中文审稿指南
        │   ├── review_spec.md         # 审查清单结构和检测范围
        │   ├── visual_grammar.md      # CVPR / IEEE / Nature / 中文期刊视觉语法与禁令清单
        │   ├── venue_presets.json     # 7 套中英文顶刊/顶会版芯栏宽与字体预设
        │   └── provenance_template.md # 开放获取论文素材版权溯源与 QA 报告模板
        └── examples/
            └── demo_pipeline_figure.py
```

---

## 安装指南

将 [v1.1 完整技能包（含实体素材指南）](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.1/my-journal-figure-skill-v1.1-full.zip) 解压到技能根目录，确认其下直接包含 `my-journal-figure-skill/SKILL.md`。也可以使用下面的仓库安装脚本。安装脚本会替换同名目录，请先保留自己的修改。下文命令从仓库根目录运行。使用压缩包时进入解压后的技能文件夹，并去掉命令中的 `skills/my-journal-figure-skill/` 前缀。

可以用 `uv run` 自动准备脚本依赖，也可使用 Python 3.10+ 并安装 PyMuPDF、Pillow 和 NumPy。在技能目录下执行 `python scripts/figure_cli.py --version` 可确认版本。

### 1. 安装 Skill 到本地 Agent

**Windows（PowerShell）：**
```powershell
git clone https://github.com/duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
.\install.ps1
```
*(默认安装至 `~/.agents/skills/my-journal-figure-skill`；如需安装到 Claude Code 或 Antigravity 全局配置目录，可传 `-Target "$HOME\.claude\skills"` 或 `-Target "$HOME\.gemini\config\skills"`。)*

**macOS / Linux：**
```bash
git clone https://github.com/duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
bash install.sh
```

### 2. 联动 [Figo (`PaperHarness`)](https://github.com/jzx05/PaperHarness) 引擎（强烈推荐）

如需启用完整的 **22 项几何重叠硬门控**、内置官方矢量技术 Logo 库（`logos/*`, `tabler/*`）以及自动 **`.drawio` + TrueType PDF** 导出：
1. 按上游仓库说明在 `./Figo`、`~/Figo` 或任意自定义目录安装 [Figo (`jzx05/PaperHarness`)](https://github.com/jzx05/PaperHarness)（可通过环境变量 `FIGO_HOME` 指定路径）。
2. 用 `detect-env` 核实当前引擎。缺少 Figo 时，`gate-export` 仅输出独立 SVG。现有 PDF 的预检和审稿可单独运行。

---

## 快速上手

### 复核已有论文配图

把本次编译稿、单图 PDF、图注及公式定位词按 [示例](skills/my-journal-figure-skill/references/review_spec.md) 填入 `review.json`。同一素材用于不同论点时，按图号填写 `claims_by_figure`。审查命令离线运行，原文与复用条款由审稿人核查。

```bash
uv run skills/my-journal-figure-skill/scripts/figure_cli.py review-figures --spec review.json --output findings.json
```

每次指定新的输出文件。生成报告后，退出码 1 表示发现必须修正的问题，2 表示有待复核项，0 表示已运行的检查未发现问题。如无报告且退出码为 1，请查看运行错误。运行 `python -m unittest discover -s tests -v` 可复核本地回归用例，需安装 PyMuPDF、Pillow 和 NumPy。

### 方式一：在 AI Agent 对话中直接调用
安装后，在任意论文项目中直接向你的 Agent 提出需求即可触发：
> “请使用 `my-journal-figure-skill`，按 `cvpr_double`（或 `ieee_double` / `aas_double`）预设，基于这篇论文的 Method 帮我重绘架构图：去除 AI 仪表盘感与大段框内文字，核实各面板出处并标明实测与示意的区别，输出可编辑 `.svg`、`.drawio` 与精确栏宽矢量 `.pdf`。”

### 方式二：命令行 CLI 直接调用

```bash
# 1. 探测本地环境与 Figo 硬门控状态
uv run skills/my-journal-figure-skill/scripts/figure_cli.py detect-env --output env.json

# 2. 运行内置顶刊示例：Figo 22 项硬门控 + 导出精确 174.00 mm PDF / SVG / draw.io / 300 DPI PNG
uv run skills/my-journal-figure-skill/scripts/figure_cli.py gate-export \
  --script skills/my-journal-figure-skill/examples/demo_pipeline_figure.py \
  --func build_demo_figure \
  --fig-id demo-cvpr \
  --title "Embodied Perception-Control Pipeline" \
  --venue cvpr_double \
  --out-dir ./fig_out \
  --output ./fig_out/qa.json

# 3. 为论文原始截图叠加 10% 坐标网格，并按 JSON 批量精裁（自动记录论文出处与许可）
uv run skills/my-journal-figure-skill/scripts/figure_cli.py grid-sheet --input-dir ./raw_shots --cols 3 --output ./grid.png
uv run skills/my-journal-figure-skill/scripts/figure_cli.py crop-assets --spec ./crops.json --out-dir ./crops --output ./paper_crops_manifest.json

# 4. 对白底 3D 硬件渲染图执行透明 Alpha 抠图与自动裁边
uv run skills/my-journal-figure-skill/scripts/figure_cli.py matte-3d --input ./raw_3d.png --tolerance 24 --output ./cutout.png

# 5. PyMuPDF 出版级预检 + 300 DPI 审查拼图 + 自动生成版权溯源与 QA 报告
uv run skills/my-journal-figure-skill/scripts/figure_cli.py preflight-pdf --pdf ./fig_out/demo-cvpr.pdf --target-width-mm 174.0 --output ./fig_out/preflight.json
uv run skills/my-journal-figure-skill/scripts/figure_cli.py contact-sheet --inputs ./fig_out/demo-cvpr.pdf --dpi 300 --cols 1 --output ./fig_out/sheet.png
uv run skills/my-journal-figure-skill/scripts/figure_cli.py report --qa-json ./fig_out/qa.json --output ./fig_out/qa_report.md
```

---

## 内置期刊/顶会版芯预设 (`venue_presets.json`)

下表为可调整的初始值。投稿前请核对目标期刊模板与最终稿件的实际排版宽度。

| 预设 ID | 适用期刊 / 顶会 | 版芯宽度 | 字体与防乱码规则 |
| :--- | :--- | :---: | :--- |
| `cvpr_double` | CVPR / ICCV / ECCV | `174.0 mm` | 英文粗体 Serif (`TeX Gyre Termes` / `Times New Roman`) |
| `ieee_double` / `ieee_single` | IEEE Trans. / T-RO / TPAMI / ICRA | `178.0 mm` / `88.0 mm` | 英文粗体 Serif |
| `neurips_full` | NeurIPS / ICML / ICLR | `139.7 mm` | 英文粗体 Serif |
| `nature_double` | Nature / Nature Communications | `180.0 mm` | 简洁无衬线 / 衬线 |
| `aas_double` / `aas_single` | 《自动化学报》及中文核心期刊 | `172.0 mm` / `82.0 mm` | `SimHei`（严禁伪粗，0 Type 3）+ `SimSun` + `Times New Roman`（最小中文字号 `>= 7.0 pt`） |

---

## 致谢与开源协议

- 本项目基于 **[Figo (`jzx05/PaperHarness`)](https://github.com/jzx05/PaperHarness)**（`Apache-2.0` 协议）构建，衷心感谢 Figo 社区提供的确定性 SVG 渲染、22 项几何门控、官方图标库与 `.drawio` 导出底座。
- 示例图中的标志来自 Figo 图标库，使用时请逐项核对适用条款与用途。
- 本仓库代码与文档采用 **[MIT License](./LICENSE)** 开源。
