# Figo 科研绘图与审稿 Skill · v1.2

[English](README.md) · [发行页](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/tag/v1.2) · [完整安装包](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.2/my-journal-figure-skill-v1.2.zip) · [可编辑示例包](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.2/figure-examples-v1.2.zip) · [更新记录](CHANGELOG.md)

**先让读者看见变化，再给出方法名。** 这个中英文科研绘图技能适合架构图、方法流程、控制闭环、实物机理图和综述多面板图。v1.2 增加参考图拆解、实体素材选择、经典方法示例和同宽新旧图复核，保留 v1.1 的稿件核对与可编辑导出。

![合成地形上的 A* 重规划，初始和重规划路径使用同一视角与尺度](docs/method-scene.png)

**同一场景的前后对照**　图中栅格、扩展集、路径和累计代价由同一段 A* 算例生成。圆形禁入区加入前后的总代价可分别复算。原始迭代数据随示例包提供。

## v1.2 的五项工作

| 要解决的问题 | 具体做法 |
|---|---|
| 如何学习顶刊图的风格 | [拆解参考图](skills/my-journal-figure-skill/references/reference_styles.md)中的主视觉、对象、变化、视角、信号与反馈。逐图保存本地记录，迁移适合当前主张的关系 |
| 如何选择真实实体 | 先查作者实物照片、原始观察、CAD、论文面板和公开来源。只有缺少外观示意且投稿允许时，才调用可用生图工具生成单个无字元素，核查接口并披露。[实体指南](skills/my-journal-figure-skill/references/physical_elements.md) |
| 如何展示算法 | 优先真实实测或运行结果、可核实的论文图及忠实改绘、具体结构或定义式。标志只辅助辨认实际平台。[经典方法图谱](skills/my-journal-figure-skill/references/algorithm_atlas.md) |
| 如何控制文字与模板感 | [四种配置](skills/my-journal-figure-skill/references/visual_review.md)分别检查文字面积、单位面积字数、长句、同构说明框和线条穿字。新旧图同宽比较，定位缩字、图像丢失与说明膨胀 |
| 如何防止改图损害论文 | [逐图审稿](skills/my-journal-figure-skill/references/reviewer.md)复核子图、图注、条件、公式编号、素材、印刷尺寸及可编辑导出。[稿件检查格式](skills/my-journal-figure-skill/references/review_spec.md)保持兼容 |

## 实例

**控制闭环**　将目标、候选预测、仿真响应和反馈更新放在信号经过的位置。

![滚动时域控制的参考信号、实际候选序列、响应和残差更新](docs/method-control.png)

**实体图与算法输出**　同一张 [Lav Varshney 的 CC0 照片](skills/my-journal-figure-skill/examples/data/NOTICE.md)作为输入和对照。圈出的是实际算出的 Harris 局部极大值。

![Harris 特征的原图、定义、响应排序及回标结果](docs/method-evidence.png)

**经典网络结构**　按 [LoRA 的定义式](https://arxiv.org/pdf/2106.09685#page=4)构造一个可复算的线性算例。展示冻结权重、两层低秩支路和相加后的输出。权重来自合成数据。

![秩二适配的输入、两条分支、共享色标与输出分量对照](docs/method-lora.png)

[四张图的构建命令、图注与参数](skills/my-journal-figure-skill/examples/README.md) · [五个数值算例，含间歇观测卡尔曼滤波](skills/my-journal-figure-skill/examples/algorithm_cases.py) · [保留的中英文示例](docs/showcase_preview.png)

## 安装

把[完整安装包](https://github.com/duanlyu-cloud/figo-deai-figure-skill/releases/download/v1.2/my-journal-figure-skill-v1.2.zip)解压到 Agent 的技能根目录，如 `~/.agents/skills`。确认其下直接包含 `my-journal-figure-skill/SKILL.md`。也可克隆仓库。仓库安装脚本会替换已有同名目录，升级前保存本地修改。

~~~sh
git clone https://github.com/duanlyu-cloud/figo-deai-figure-skill.git
cd figo-deai-figure-skill
~~~

Windows PowerShell 运行 `.\install.ps1`，可用 `-Target "$HOME\.claude\skills"` 指定目录。macOS 或 Linux 运行 `bash install.sh`，可把技能根目录作为首个参数传入。

在技能目录中使用 Python 3.10+，安装 `pymupdf>=1.24`、`pillow>=10` 与 `numpy>=1.26`，也可用 `uv run scripts/figure_cli.py` 处理依赖。完整导出使用 [Figo / PaperHarness](https://github.com/jzx05/PaperHarness)。当前目录、上级目录或用户目录下的 `Figo` 可自动识别。其他路径用 `FIGO_HOME`、`--figo-root` 或本机 `~/.config/my-journal-figure-skill/figo-root.txt` 指定。

## 用法

对 Agent 说

> 用 my-journal-figure-skill 审读参考图和我的图，先列出必须保留的图证。把算法长句换成同一输入上的输出或关键公式，标明素材来源。在原栏宽复核前后版本，交付可编辑图和检查记录。

以下命令从 `my-journal-figure-skill` 文件夹运行。将示例文件名换成实际路径，新检查请选用新 JSON 文件。

~~~sh
python scripts/figure_cli.py --version
python scripts/figure_cli.py detect-env --output env.json
python scripts/figure_cli.py learn-style --input reference.png --profile scene --note "同视角输入输出" --output style.json
python scripts/figure_cli.py check-plan --plan examples/scene_plan.json --output plan-check.json
python scripts/figure_cli.py visual-review --pdf new.pdf --baseline old.pdf --profile scene --width-mm 172 --reference style.json --output visual.json
python scripts/figure_cli.py review-figures --spec review.json --output findings.json
~~~

12 个命令还包括 `grid-sheet`、`crop-assets`、`matte-3d`、`gate-export`、`preflight-pdf`、`contact-sheet` 和 `report`。用子命令 `--help` 查看参数。[版芯预设](skills/my-journal-figure-skill/references/venue_presets.json)包括中文 172/82 mm、IEEE 178/88 mm、CVPR 174 mm、NeurIPS 139.7 mm 和 Nature 180 mm。以实际投稿模板为准。

**如何解读检查结果**　有报告时，0 表示已运行的检查未发现问题，1 表示阻断，2 表示待核。无 Figo 时保留独立 SVG 导出，指定 `--profile` 的导出会标记 PDF 检查未运行并返回 2。`visual-review --final` 可核对人工检查是否对应同一份 PDF。脚本不训练模型、不鉴定 AI 来源，也无法自动确认科学结论与图片授权。素材搜索和生图由具备相应工具的 Agent 执行。

## 开发与许可

在仓库根目录运行 `python -m unittest discover -s tests -v`。详见[贡献指南](CONTRIBUTING.md)和[技能入口](skills/my-journal-figure-skill/SKILL.md)。数据统计图可以配合专门的绘图库完成，再进行同宽复核。

仓库代码采用 [MIT](LICENSE)。感谢 [Figo / PaperHarness](https://github.com/jzx05/PaperHarness) 提供图形检查、字体和导出支持。照片、字体、论文图片及标志按各自的许可与署名要求处理。公开示例未包含用户参考图和未发表稿件。
