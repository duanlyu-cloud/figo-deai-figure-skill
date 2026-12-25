# Figo 去 AI 味顶刊科研绘图 Skill (`figo-deai-figure-skill`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Built on Figo](https://img.shields.io/badge/Built%20on-Figo%20(PaperHarness)-10b981)](https://github.com/jzx05/PaperHarness)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex-6366f1)](#安装指南)

**[English](./README.md) | [简体中文](./README.zh-CN.md)**

一个基于开源科研绘图框架 **[Figo (`PaperHarness`)](https://github.com/jzx05/PaperHarness)** 封装的 **Agent Skill**，专门面向 **科研流程图、结构图、系统架构图、闭环控制框图与机理示意图** 绘制。

针对现有 AI 科研绘图普遍存在的“**AI 仪表盘味重、满屏空心模块块、框内堆砌长句、乱造机制、中文字体变 Type 3 乱码**”等痛点，本 Skill 沉淀了一套可直接复用的 **“去 AI 味、强具象、面向中英文顶刊”** 工程工作流（适配 **CVPR / NeurIPS / ICRA / IEEE Transactions / Nature / 《自动化学报》** 等）。

![顶刊去 AI 味科研绘图示例](./docs/showcase_preview.png)

---

## 核心特色：如何彻底“去 AI 味”？

| 传统 AI 绘图的典型问题 | 本 Skill 的顶刊出版级标准 |
| :--- | :--- |
| 厚彩色顶条/侧边条、阴影、发光渐变、花哨装饰图标 | 纯白 `#FFFFFF` 画布、高对比 `#111827` `2.0 px` 清晰边框、低饱和平面语义色块 |
| 框内塞满大段说明文字与 `(1)(2)(3)` 长句列表 | **每框严控 1–4 个极简短词或核心数学符号**（详细阐释回归 LaTeX 图注） |
| 成熟经典算法或真实场景全靠抽象空心矩形硬画 | **三层具象素材优先**：① 开放获取前沿论文实测/仿真图（CC BY 4.0 / arXiv）→ ② 官方矢量技术 Logo（PyTorch、NVIDIA、Python 等）构建 `Algorithm/Model Pool` → ③ 缺失实体硬件再用零文字白底 3D 渲染 + 自动 Alpha 抠图 |
| 静态不可编辑 PNG、中文伪粗体触发 Type 3 缺字/乱码 | 同时交付可编辑 **`.svg`** + **`.drawio`** + 精确期刊栏宽无损矢量 **`.pdf`**（`174 mm` / `178 mm` / `172 mm` / `180 mm`），**100% TrueType 嵌入、0 乱码** |
| 一次生成即交差，隐蔽文字重叠与连线交叉 | **Figo 22 项几何/重叠/溯源硬门控**（0 Error / 0 Warning）+ **PyMuPDF 出版预检** + 强制**至少两轮 300 DPI 目检闭环** |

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
        ├── SKILL.md                   # 4 阶段顶刊去 AI 绘图工作流、硬约束与避坑指南
        ├── scripts/
        │   ├── figure_cli.py          # 8 子命令 CLI（环境探测、网格裁图、3D 抠图、门控导出、PDF 预检、拼图、版权报告）
        │   └── journal_svg_kit.py     # 可移植 6 层顶刊 SVG 构图套件（兼容 Figo / 独立降级双模式）
        ├── references/
        │   ├── visual_grammar.md      # CVPR / IEEE / Nature / 中文期刊视觉语法与禁令清单
        │   ├── venue_presets.json     # 7 套中英文顶刊/顶会版芯栏宽与字体预设
        │   └── provenance_template.md # 开放获取论文素材版权溯源与 QA 报告模板
        └── examples/
            └── demo_pipeline_figure.py
```

---

## 安装指南

### 1. 安装 Skill 到本地 Agent

**Windows（PowerShell）：**
```powershell
git clone git@github.com:duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
.\install.ps1
```
*(默认安装至 `~/.agents/skills/my-journal-figure-skill`；如需安装到 Claude Code 或 Antigravity 全局配置目录，可传 `-Target "$HOME\.claude\skills"` 或 `-Target "$HOME\.gemini\config\skills"`。)*

**macOS / Linux：**
```bash
git clone git@github.com:duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
bash install.sh
```

### 2. 联动 [Figo (`PaperHarness`)](https://github.com/jzx05/PaperHarness) 引擎（强烈推荐）

如需启用完整的 **22 项几何重叠硬门控**、内置官方矢量技术 Logo 库（`logos/*`, `tabler/*`）以及自动 **`.drawio` + TrueType PDF** 导出：
1. 按上游仓库说明在 `./Figo`、`~/Figo` 或任意自定义目录安装 [Figo (`jzx05/PaperHarness`)](https://github.com/jzx05/PaperHarness)（可通过环境变量 `FIGO_HOME` 指定路径）。
2. `figure_cli.py` 会按 `--figo-root` → `FIGO_HOME` → `./Figo` → `~/Figo` 自动探测并切换至 Figo 隔离 `.venv` 执行；若当前机器未安装 Figo，将自动友好提示并优雅降级为独立 SVG 导出 + PyMuPDF 预检。

---

## 快速上手

### 方式一：在 AI Agent 对话中直接调用
安装后，在任意论文项目中直接向你的 Agent 提出需求即可触发：
> “请使用 `my-journal-figure-skill`，按 `cvpr_double`（或 `ieee_double` / `aas_double`）预设，基于这篇论文的 Method 帮我重绘架构图：去除 AI 仪表盘感与大段框内文字，成熟模块优先采用前沿开放获取实测图与官方 Logo，输出可编辑 `.svg`、`.drawio` 与精确栏宽矢量 `.pdf`。”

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
- 示例图中展示的技术 Logo（`PyTorch`、`NVIDIA`、`Python`）来自 Figo 内置图标库（`CC0-1.0`）。
- 本仓库代码与文档采用 **[MIT License](./LICENSE)** 开源。
