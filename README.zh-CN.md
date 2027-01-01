# Figo 科研绘图与审稿 Skill (`my-journal-figure-skill`) · v1.3

[English](README.md) · [GitHub 发行页](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/tag/v1.3) · [完整安装包](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.3/my-journal-figure-skill-v1.3.zip) · [可编辑示例包](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.3/figure-examples-v1.3.zip) · [更新记录](CHANGELOG.md)

[![License MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Built on Figo](https://img.shields.io/badge/Built%20on-Figo%20(PaperHarness)-10b981)](https://github.com/jzx05/PaperHarness)
[![CI](https://github.com/duanlyu-cloud/figo-deai-figure-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/duanlyu-cloud/figo-deai-figure-skill/actions/workflows/ci.yml)

**先让读者看见变化，再给出方法名。** 这是一套面向中英文顶刊论文的端到端科研绘图与配图审稿 Agent Skill（内置 14 个离线工程 CLI 命令），覆盖架构图、机理图、控制闭环、方法流水线与综述多面板图的设计、迭代、可编辑交付与整稿图文核查。纯统计数据图可配合专门的绘图库完成，再接入本技能做同宽视觉与印刷复核。

![合成地形上的 A* 重规划，初始和重规划路径使用同一视角与尺度](docs/method-scene.png)

*同一合成代价场、同一坐标与起终点上的两次 A\* 求解：直接展示扩展前沿、圆形禁入区、初始与重规划路径及累计代价曲线，全部数值由 [algorithm_cases.py](skills/my-journal-figure-skill/examples/algorithm_cases.py) 离线可复现生成。*

---

## 为什么选择本 Skill？核心创新与优势

常见 AI 科研绘图流程往往停留在“一次性出 PNG 示意图”——充斥大段文字框、廉价仪表盘装饰、不可编辑、中文 Type 3 字体报错、虚构实验曲线或错乱图号引用。本 Skill 将**顶刊去 AI 化视觉语法**、**实物与可复算图证优先**、**多格式可编辑工程导出**以及**离线整稿科学审稿门禁**整合成完整闭环：

| 常见 AI 绘图痛点 | 本 Skill 的顶刊工程标准 |
|---|---|
| **“AI 味”重**（粗彩条标题、阴影、高饱和渐变、花哨卡片） | 纯 `#FFFFFF` 画布、`2.0 px` `#111827` 利落描边、低饱和语义填充，严格 **6 层 SVG 堆叠顺序**（`bg → groups → nodes → assets → edges → text`）。 |
| **文字框堆叠 / 卡片墙**（用长句代替方法原理） | **先展示变换，再命名方法**：用成组输入输出、真实仿真/算例曲线或定义式承担解释；内置 `JournalCanvas` 科研绘图原语，并以 `text_only_boxes`、文字占比与长行门禁硬性把关。 |
| **几何方块凑设备 / 生图冒充实验结果** | **实体素材优先与严格证据边界**：按“作者实拍/CAD/原始观测 → 经核验的 OA 顶刊原图（`grid-sheet` + `crop-assets` + `matte-3d`）→ 公开实物 → 单体无字生成示意”分级取材；生成图必须核验结构、就近披露且强制 `as_data: false`。 |
| **照抄参考图或无章法排版** | **参考图结构迁移**：借助 [reference_styles.md](skills/my-journal-figure-skill/references/reference_styles.md)（5 篇顶刊经典图逐图拆解）、[algorithm_atlas.md](skills/my-journal-figure-skill/references/algorithm_atlas.md)（20+ 经典算法画法与避坑图谱）与 `learn-style`，只迁移阅读顺序、主次和信号流向，不复制原图和商标。 |
| **不可编辑 PNG、中文缺字/Type 3 或 LaTeX PDF 版本警告** | **三格式高保真可编辑交付**：同时输出外链 SVG 与单文件 Base64 `.standalone.svg`、自动修复后的 `.drawio`（HTML 富文本公式、中英文字体、旋转文本还原、内嵌 SVG 描边留白、逐标签渲染可见性核验）、精确栏宽 **PDF ≤ 1.5**（100% TrueType 嵌入、规避 SimHei 伪粗体 Type 3、零豆腐块）及 300 DPI PNG。 |
| **图号/式号脱节、同图混用论断、版权不清** | **离线整稿图文与溯源审稿**（`review-figures`）：按编译稿 SHA-256 锁定版本，双向核验子图字母（支持 `(a)`、`图 4(a)` 与 Nature 无括号风格）、图内及图注公式区间（`式(1)至式(4)`、`Eq. (4) to (7)`）、印刷有效 PPI、SVG 裁切损失、同图多用分图论断 `claims_by_figure`，并生成 Markdown 质检与 OA 署名台账。 |
| **“命令返回 0 = 图画好了”的假安全感** | **同宽回归 + 灰度/遮字校样 + 哈希绑定人工签核**：新旧图按真实刊印宽度做退化回归（`--baseline`）；一键输出**灰度图与纯文字擦除的遮字验收图**（`--grayscale --hide-text`）验证“遮住名称仍能读懂”；`--final` 将 7 项人工复核结论绑定到最终 PDF 的精确 SHA-256。 |

---

## 全流程能力架构（6 大核心阶段，能力持续累积）

每一版迭代都在原有底座上增量加固，不覆盖既有核心能力：

| 阶段 | 核心能力 | 对应指南与 CLI |
|---|---|---|
| **1. 参考图拆解与证据规划** | 不复制原图与商标，只提取参考图的主视觉、视角、输入输出与反馈路径；本地记录构图分布与观察笔记；提供 4 种可调视觉配置（`scene` / `control` / `evidence` / `quantitative`）和 20+ 经典方法图示规范；绘图前先用 `plan.json` 逐子图声明论断、来源、`object_id` 跨视角一致性及 SOTA 基准边界。 | [reference_styles.md](skills/my-journal-figure-skill/references/reference_styles.md)、[algorithm_atlas.md](skills/my-journal-figure-skill/references/algorithm_atlas.md)、[visual_profiles.json](skills/my-journal-figure-skill/references/visual_profiles.json)<br>`learn-style`、`check-plan` |
| **2. 实物与文献素材制备** | 遵循“先定实物、再排版”原则，区分实拍/CAD、OA 文献原图、公开图库与单体无字生成示意，提供结构化单体生图提示词与披露规范；支持 10% 网格辅助精确裁图、批量裁取并自动计算 SHA-256 写入溯源清单、白底 3D 渲染边缘羽化抠图（RGBA）。 | [physical_elements.md](skills/my-journal-figure-skill/references/physical_elements.md)<br>`grid-sheet`、`crop-assets`、`matte-3d` |
| **3. 可编辑矢量构图与绘图原语** | 双模式 [JournalCanvas](skills/my-journal-figure-skill/scripts/journal_svg_kit.py) 引擎（接入 Figo 原生能力，无 Figo 时自动回退零依赖独立模式）；严格 6 层堆叠、中英文富文本数学公式（`{bi:T}_{i:b}^{i:n}`、`^{2}`、`^{+}`、`^{T}`）、SimHei 防伪粗体保护、语义色板，以及 8 个轻量科研绘图原语（`mini_axes`、`plot_line`、`plot_band`、`colorbar`、`scale_bar`、`legend_row`、`callout_leader`、`matrix_heatmap`）。 | [visual_grammar.md](skills/my-journal-figure-skill/references/visual_grammar.md)、[venue_presets.json](skills/my-journal-figure-skill/references/venue_presets.json)、[examples/README.md](skills/my-journal-figure-skill/examples/README.md) |
| **4. 几何硬门禁与多格式导出** | 接入 Figo 22 项几何与溯源 Hard Gate（无 Figo 仍可交付 SVG），缩放到精确刊印毫米宽并输出 XeTeX/pdfLaTeX 友好的 **PDF ≤ 1.5**；`gate-export` 默认自动修复 `.drawio`（锁定白底画布、HTML 上下标与粗斜体、中英文字体映射、还原丢失的旋转标签、补足内嵌 SVG 描边与箭头留白），可选 `--check-drawio` 像素级标签可见性与结构复核、`--embed-svg` 单文件 Base64 内嵌 SVG。 | [export_utils.py](skills/my-journal-figure-skill/scripts/export_utils.py)<br>`gate-export`、`bundle-svg`、`repair-drawio`、`preflight-pdf` |
| **5. 同宽视觉去冗与多维校样** | 按实际栏宽检测文本行框占比、每 100 cm² 文字单位、超长行、重复卡片、**纯文字模块盒（`text_only_boxes`）**、直线与贝塞尔曲线穿字（识别白底文本遮罩）、长宽比偏移及相对 `--baseline` 的文字膨胀/缩字/丢图退化；支持 `--svg` 与 `plan.json` 的置入文件频次及子图字母交叉核验；一键输出彩色/灰度/遮字（`--hide-text`）并排校样；`--final` 绑定人工签核到最终 PDF 哈希。 | [visual_review.md](skills/my-journal-figure-skill/references/visual_review.md)<br>`visual-review`、`contact-sheet` |
| **6. 整稿逐图审稿与溯源报告** | 内置结构化论文配图审稿流程（遮注盲读 → 逐子图建账 → 分图型科学追问 → 图文双向勾对 → 印刷与可编辑复核）；`review-figures` 离线核对编译稿 SHA-256、子图字母、图内与图注公式引用（`caption_equation_refs`）、考虑旋转的有效印刷 PPI、SVG `slice` 裁切损失、draw.io 旋转/基线与 `claims_by_figure`；`report` 生成技术检查 + 视觉诊断 + OA 版权署名 Markdown 报告。 | [reviewer.md](skills/my-journal-figure-skill/references/reviewer.md)、[review_spec.md](skills/my-journal-figure-skill/references/review_spec.md)、[provenance_template.md](skills/my-journal-figure-skill/references/provenance_template.md)<br>`review-figures`、`report` |

---

## 可复现方法图示例

以下示例全部由离线数值算例（[algorithm_cases.py](skills/my-journal-figure-skill/examples/algorithm_cases.py)，另含间歇观测卡尔曼滤波算例）驱动，通过 `JournalCanvas` 绘图原语（[method_plates.py](skills/my-journal-figure-skill/examples/method_plates.py)）生成，并全部通过 Figo Hard Gate、PDF 1.5 预检、修复后 `.drawio` 可见性校验及 `visual-review --svg --plan`：

**滚动时域控制闭环（`control` 配置）**：同一算例联动展示参考阶跃、候选预测轨迹、选定控制量、仿真响应与残差扰动估计更新。

![滚动时域控制的参考信号、实际候选序列、响应和残差更新](docs/method-control.png)

**真实照片与算法输出对照（`evidence` 配置）**：左右使用同一张未修改的 [Lav Varshney CC0 照片](skills/my-journal-figure-skill/examples/data/NOTICE.md)，中间给出 Harris 响应定义与排序曲线，右侧回标最高的 24 个局部极大值。

![Harris 特征的原图、定义、响应排序及回标结果](docs/method-evidence.png)

**经典架构的数值可视化（`control` 配置）**：按 [LoRA 定义式](https://arxiv.org/pdf/2106.09685#page=4)构造可复算线性算例，展示冻结矩阵 $W_0$、秩二分支 $A/B$、共享双色标与同一留出向量在 8 个输出通道上的适配前后对照。

![秩二适配的输入、两条分支、共享色标与输出分量对照](docs/method-lora.png)

另见：[四张图的构建命令、图注与复算参数](skills/my-journal-figure-skill/examples/README.md) · [原有中英文去 AI 化流水线样图](docs/showcase_preview.png) · [Skill 入口文档 (`SKILL.md`)](skills/my-journal-figure-skill/SKILL.md)

---

## 全部 14 个离线 CLI 命令一览

在安装后的 `my-journal-figure-skill` 目录下运行（`python scripts/figure_cli.py <子命令> --help` 或 `uv run scripts/figure_cli.py <子命令>`）。所有诊断命令均要求写入新的 `--output` 路径，自动拒绝覆盖输入文件、旧基线与历史报告。

| 分类 | 命令 | 核心功能 |
|---|---|---|
| **环境探测** | `detect-env` | 探测 Python、PyMuPDF、Pillow、NumPy、本机 Figo `.venv`、Chromium 缓存及可用期刊预设。 |
| **参考与规划** | `learn-style` | 从单张本地参考图提取长宽比、九区密度、留白/彩色占比与候选色，并记录人工构图观察笔记。 |
| | `check-plan` | 在排版前核查各子图角色、实测/算例/文献/生成图声明、`object_id` 身份一致性与 SOTA 基准字段。 |
| **素材制备** | `grid-sheet` | 在原始论文截图上叠加 10% 归一化网格，辅助精确读取裁剪框坐标。 |
| | `crop-assets` | 按归一化框批量裁取 OA 文献子图，自动计算 SHA-256 并输出溯源清单 JSON（可选拼图预览）。 |
| | `matte-3d` | 从四周连通去除 3D 渲染纯白背景，边缘柔化羽化并自动紧裁为透明 RGBA PNG。 |
| **构建与导出** | `gate-export` | 运行 `JournalCanvas` 脚本通过 Figo 22 项硬门禁（或独立 SVG 回退），输出精确栏宽 PDF（支持 `--pdf-version 1.5`）、自动修复 `.drawio`、可选 `--check-drawio`、`--embed-svg` 与 `--profile` 视觉检查。 |
| | `bundle-svg` | 将 SVG 引用的本地位图与 TrueType 字体内嵌为 Base64 单文件 `.standalone.svg`，保留 `data-bundled-from` 溯源属性。 |
| | `repair-drawio` | 修复原始或压缩 `.drawio`（白底页框、HTML 上下标、中英文字体、旋转文本还原、内嵌 SVG 描边留白），可选 `--check-visibility` 逐标签渲染核验。 |
| **印刷与视觉审查** | `preflight-pdf` | 审计 PDF 尺寸、字体嵌入/Type 3、缺字豆腐块、正文与上下标拉丁/中文字号、单幅位图占比及 `--max-pdf-version 1.5`。 |
| | `visual-review` | 按真实栏宽审查文字占比、文字密度、长行、`text_only_boxes`、重复卡片、直线与贝塞尔穿字、相对 `--baseline` 的退化、相对 `--reference` 的偏移、`--svg` + `--plan` 交叉核验及 `--final` 人工签核。 |
| | `contact-sheet` | 将多张 PDF/PNG 渲染为带中文标题的多栏审稿拼图，支持 `--grayscale`、`--hide-text`（遮字核验）与 `--side-by-side`。 |
| **整稿审稿与报告** | `review-figures` | 将编译稿 PDF（可锁定 SHA-256）与单图 PDF、SVG、`.drawio`、图注和溯源清单交叉核对，检查子图字母、图内与图注公式引用、有效印刷 PPI、SVG 裁切损失及 `claims_by_figure`。 |
| | `report` | 汇总 `gate-export` JSON 与素材清单，生成包含技术检查、视觉审查与 OA 署名台账的 Markdown 报告。 |

---

## 期刊版芯预设与视觉配置

### 7 种刊物版芯预设（[venue_presets.json](skills/my-journal-figure-skill/references/venue_presets.json)）

| 预设 ID | 适用刊物 / 会议 | 刊印宽度 | 字体栈与排印保护 |
|---|---|---:|---|
| `aas_double` | 《自动化学报》等中文双栏通栏 | `172.0 mm` | `PH Termes` + `SimHei`（**严禁加粗，仅字重 400**，杜绝 Chromium Type 3）+ `SimSun`，中文 ≥ `7.0 pt`，拉丁 ≥ `6.5 pt` |
| `aas_single` | 《自动化学报》等中文单栏 | `82.0 mm` | 中文单栏紧凑版芯（`canvas_w=680`），中文 ≥ `7.0 pt`，拉丁 ≥ `6.5 pt` |
| `ieee_double` | IEEE Trans. / T-RO / TPAMI / ICRA 通栏 | `178.0 mm` | `PH Termes` / `Times New Roman` 粗体标题，拉丁 ≥ `6.5 pt` |
| `ieee_single` | IEEE Trans. / ICRA 单栏 | `88.0 mm` | IEEE 标准 `3.46 in` 单栏，拉丁 ≥ `6.5 pt` |
| `cvpr_double` | CVPR / ICCV / ECCV 通栏 | `174.0 mm` | `6.875 in` 方法总览图版芯，拉丁 ≥ `6.5 pt` |
| `neurips_full` | NeurIPS / ICML / ICLR 单栏满宽 | `139.7 mm` | `5.5 in` 全文宽预设，拉丁 ≥ `6.5 pt` |
| `nature_double` | Nature / Nature Communications 通栏 | `180.0 mm` | 清晰无衬线/衬线混排（`Arial` / `PH Termes`），小写加粗子图字母（`a, b, c`），拉丁 ≥ `6.0 pt` |

### 4 种视觉审查配置（[visual_profiles.json](skills/my-journal-figure-skill/references/visual_profiles.json)）

| 配置名 | 适用图型 | 文本行框上限 | 每 100 cm² 文字单位 | 纯文字框起查数 | 单幅位图上限 |
|---|---|---:|---:|---:|---:|
| `scene` | 多视图任务、导航规划、分割重建、前后对照 | `11.5%` | `110` | `3` | `55%` |
| `control` | 模型优化、MPC/CBF、多尺度闭环控制 | `14.5%` | `130` | `3` | `45%` |
| `evidence` | 现场观测、显微/正射影像、实物对照 | `10.0%` | `90` | `3` | `95%` |
| `quantitative` | 公式图解、曲线区间、几何与集合证明 | `20.0%` | `155` | `4` | `65%` |

---

## 版本演进（v1.0 → v1.3 能力累积）

| 版本 | 核心里程碑（向下兼容、能力累积） |
|---|---|
| **v1.0.0** | 奠定去 AI 化 6 层 `JournalCanvas` 矢量架构、7 种期刊版芯预设、SimHei 字重 400 防 Type 3 机制、Figo 22 项硬门禁与独立回退、以及 `detect-env` / `grid-sheet` / `crop-assets` / `matte-3d` / `gate-export` / `preflight-pdf` / `contact-sheet` / `report`。 |
| **v1.1** | 新增离线整稿审稿引擎（`review-figures`、`reviewer.md`、`review_spec.md`）、同图不同论断 `claims_by_figure`、印刷有效 PPI 与 SVG `slice` 裁切损失检测、draw.io 旋转/基线检查，以及**实物素材优先**取材指南（`physical_elements.md`）。 |
| **v1.2** | 新增参考图结构迁移（`learn-style`、`reference_styles.md`）、20+ 经典方法图示图谱（`algorithm_atlas.md`）、排版前证据核验（`check-plan`）、同宽视觉去冗与新旧退化回归（`visual-review`、`--final` 哈希签核），以及 4 张离线可复算方法图 + 卡尔曼滤波算例。 |
| **v1.3** | 将生产验证后的导出与审稿能力全面回流至 CLI：`export_utils.py`、`bundle-svg`、`repair-drawio`（含旋转还原与逐标签渲染可见性校验）、LaTeX 友好 PDF 1.5、8 个 `JournalCanvas` 科研绘图原语、`contact-sheet --grayscale --hide-text --side-by-side`、`text_only_boxes` 与贝塞尔穿字检测、统一 plan/manifest 词表与 `--svg` 频次核验、正文/上下标字号分层及 `caption_equation_refs`。 |

---

## 安装与配置

### 方式一：直接解压发行包（推荐）
下载 [my-journal-figure-skill-v1.3.zip](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.3/my-journal-figure-skill-v1.3.zip)，解压到 Agent 技能根目录（通常为 `~/.agents/skills` 或 `~/.claude/skills`），确保其下直接包含 `my-journal-figure-skill/SKILL.md`。

### 方式二：克隆仓库并运行安装脚本
安装脚本会替换同名目录，升级前请备份本地修改：

~~~sh
git clone https://github.com/duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
~~~

- **Windows PowerShell**：`.\install.ps1`（可用 `-Target "$HOME\.claude\skills"` 指定目录）
- **macOS / Linux**：`bash install.sh`（可把目标目录作为首个参数传入）

### 运行依赖与可选 Figo 引擎
- **核心 CLI**：Python 3.10+，安装 `pymupdf>=1.24`、`pillow>=10`、`numpy>=1.26`（也可用 `uv run scripts/figure_cli.py` 自动处理依赖）。
- **完整硬门禁与 PDF / draw.io 导出（推荐）**：配置 [Figo / PaperHarness](https://github.com/jzx05/PaperHarness)。自动查找 `./Figo`、`../Figo`、`~/Figo`，也支持 `FIGO_HOME`、`--figo-root` 或 `~/.config/my-journal-figure-skill/figo-root.txt`。无 Figo 时仍可正常导出外链及 `--embed-svg` 独立 SVG，并诚实将 PDF/draw.io 检查标为 `NOT_RUN`。

---

## 快速开始

### 在编程 Agent 中用自然语言调用（Codex / Claude Code / Antigravity）
- **新建或优化论文配图**：
  > 用 `my-journal-figure-skill` 拆解这张参考图并重绘我的草图。保留科学限定条件与证据边界，用 `JournalCanvas` 绘图原语将文字框改为真实输出或定义式，导出 172 mm 宽的 PDF 1.5、修复后的 `.drawio` 与单文件内嵌 SVG，并附上灰度与遮字验收校样。
- **对整篇论文做配图审稿**：
  > 用 `my-journal-figure-skill` 对这份编译稿的全部插图进行图文一致性、式号、分辨率与素材溯源审稿。不要修改原稿，按严重程度给出逐图问题与最小修改方案。

### 直接通过 CLI 运行

~~~sh
# 1. 核对版本与本地 Figo 环境
python scripts/figure_cli.py --version
python scripts/figure_cli.py detect-env --output env.json

# 2. 提取参考图构图并在排版前核验素材计划
python scripts/figure_cli.py learn-style --input reference.png --profile scene --note "同视角输入输出" --output style.json
python scripts/figure_cli.py check-plan --plan examples/scene_plan.json --output plan-check.json

# 3. 经 Figo 硬门禁导出（PDF 1.5 + draw.io 自动修复与可见性检查 + 单文件内嵌 SVG）
python scripts/figure_cli.py gate-export --script examples/method_plates.py --func build_scene \
  --fig-id scene --title "A* replanning" --venue ieee_double --profile scene \
  --plan examples/scene_plan.json --pdf-version 1.5 --embed-svg --check-drawio \
  --out-dir out --output out/qa.json

# 4. 同宽回归审查、输出灰度/遮字校样与整稿图文核对
python scripts/figure_cli.py visual-review --pdf out/scene.pdf --svg out/scene.svg --profile scene \
  --width-mm 178 --baseline old.pdf --reference style.json --plan examples/scene_plan.json --output out/visual.json
python scripts/figure_cli.py contact-sheet --inputs out/scene.pdf --dpi 300 --grayscale --hide-text --side-by-side --output out/proof.png
python scripts/figure_cli.py review-figures --spec review.json --output out/findings.json
python scripts/figure_cli.py report --qa-json out/qa.json --manifest crops.json --output out/report.md
~~~

**如何解读退出码与检查边界**：完整报告中，`0`（`CHECKS_CLEAR`）表示已执行检查无异常，`1`（`BLOCK`）表示阻断性问题或命令错误，`2`（`REVIEW` / `NOT_RUN`）表示仍需人工复核。离线脚本不训练模型、不做 OCR、不联网抓取论文，也不能替代人工确认科学结论与图片复用授权。

---

## 仓库结构、测试与致谢

~~~text
figo-deai-figure-skill/
├── docs/                                # 可复现示例图预览（scene, control, evidence, lora, pipeline）
├── skills/my-journal-figure-skill/
│   ├── SKILL.md                         # 精简技能入口与任务-参考文档路由表
│   ├── references/                      # 8 份核心指南与配置（参考图、算法图谱、实物取材、视觉语法、审稿规范、版芯预设）
│   ├── scripts/                         # figure_cli.py, journal_svg_kit.py, export_utils.py, visual_review.py, review_figures.py
│   └── examples/                        # 5 组离线算例、4 张方法图脚本、4 份计划模板与中英文流水线示例
├── tests/                               # 68 项离线回归与单元测试（test_examples, test_review, test_visual, test_v13）
├── install.ps1 / install.sh             # 跨平台安装脚本（自动清理 __pycache__）
└── .github/workflows/ci.yml             # GitHub Actions Python 3.10 & 3.12 自动测试
~~~

在仓库根目录运行全套测试：

~~~sh
python -m unittest discover -s tests -v
~~~

详见 [贡献指南](CONTRIBUTING.md) 与 [更新记录](CHANGELOG.md)。仓库代码采用 [MIT 协议](LICENSE)。感谢 [Figo / PaperHarness](https://github.com/jzx05/PaperHarness)（Apache 2.0）提供的确定性 SVG 渲染、22 项几何门禁、字体包与 `.drawio` 导出能力。照片、字体、论文插图与官方标志按各自许可与署名要求处理；公开示例仅含合成数据与已署名的 CC0 照片，不包含任何私人稿件或用户参考图。
