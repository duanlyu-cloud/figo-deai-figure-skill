# 图面审查与复现 / Visual review

从安装后的技能目录运行。三个新命令均离线工作，选用新的 JSON 路径。用 `python` 时需安装 PyMuPDF、Pillow、NumPy，也可用 `uv run scripts/figure_cli.py`。案例输出见[算例与图注](../examples/README.md)。

## 1. 看参考图，再选表达

先读[参考图拆解](reference_styles.md)和[方法图谱](algorithm_atlas.md)。从本地 PNG、JPEG 或已裁为一张图的单页 PDF 提取一份参考记录。每张参考图独立保存。不同子图可以用不同主线。将观察到的语义用 `--note` 逐项记下。

~~~sh
python scripts/figure_cli.py learn-style --input reference.png --profile scene --note "同一主体按相同方向对照" --note "跨阶段变换用粗箭头，反馈走细线" --output style.json
python scripts/figure_cli.py check-plan --plan examples/scene_plan.json --output plan-check.json
python scripts/figure_cli.py visual-review --pdf current.pdf --profile scene --width-mm 172 --reference style.json --baseline earlier.pdf --plan examples/scene_plan.json --output screen.json
~~~

将示例计划替换为实际内容。没有某项材料时可省去相应选项，交付时说明哪些比对没有完成。请勿将私有参考图、含截取文字的报告、图像生成提示词或待审数据直接提交到公开仓库。

`learn-style` 在白底上测量长宽比、九区平均深浅、近白区、彩色区与候选色。`visual-review` 对比相同顺序的九区，平均差超过 0.16、近白区占比变化超过 28 个百分点或长宽比相对参考图偏离 `[0.65, 1.55]`（`aspect_shift`）时提示复核。照片、版面和印刷限制可合理改变这些值。检查阅读顺序、主体、信号方向和变换内容，不为匹配颜色分布而加色块。脚本不训练模型、不推断物体身份、不判断图像是否由 AI 生成。

## 2. 按模块登记素材

计划文件 `profile`、`claim`、`focus`、`reading_order` 说明整图。修订时加 `revision: true` 和 `retained`、`changed`、`reason`。保留正常的缩写、必要公式、单位、比例尺和例外条件。每条 `panels` 记录有唯一 `id`、`role`、`claim`、`visible`、非空 `assets`。用非空文字描述事实。确认字段使用 JSON 布尔值。

| role | 还需要的字段或证据 |
|---|---|
| method | `method`、`input`、`output`。显示结果、变换、结构或定义式。只用公式时写 `fallback_reason` |
| object | `features`、`view`、`interfaces`。展示实物、CAD、原始观测、文献子图或核实过的生成示意 |
| result | 实测、已运行的计算、仿真或可核的文献结果。不得把生成图写作结果 |
| concept | 有依据的关系、几何或原理。不得只摆标志 |

| assets 的 kind | 核查内容 |
|---|---|
| measurement | `source`、`conditions`、`verified` |
| computed / simulation | `method`、`code`、`inputs`、`parameters`、`seed`、`executed`。确定性方法可写 `"deterministic"` |
| paper | `source`、`panel`、`credit`、`terms`、`changes`、`verified`、`rights_checked`。逐项回原文核对 |
| architecture | `method`、`source`、`structure`、`verified`。核对层、接口、尺寸和训练路径 |
| formula | `equation`、`symbols`、`source`。核对稿件变量与方法定义 |
| photo / cad | 二者均需 `source`、`verified`。照片另需 `terms`、`rights_checked`，CAD 另需 `view` |
| generated | `search`、`model`、`prompt`、`reference`、`structure_check`、`disclosure` 及 `as_data: false` |
| logo | `identity`、`source`、`terms`、`verified`、`rights_checked`。核对实际平台，不能单独替代模块 |
| geometry | `basis`。写清方程、尺寸或几何关系 |

同一实体多次出现时，复用 `object_id`，逐次写明 `variant`、`view` 和固定辨认特征 `anchor`。型号或固定特征变化会提示核查。使用 `sota: true` 时须提供 `benchmark`、`split`、`metric`、`direction`、`comparator`、`date`、`benchmark_source` 和可核对结果。仅有原理图无法证明排名。v1.3 起 `plan.json` 与 `crops.json` 兼容彼此的常见别名（`measured`/`measurement`、`reused`/`paper`、`original`、`schematic`、`verified`/`source_checked`、`rights_checked`/`reuse_checked`、`terms`/`license`、`panel`/`source_panel`）；传入 `--svg` 可交叉核验 SVG 中置入的位图来源（如未声明的 `generated` 位图触发阻断）与单字母子图编号。脚本只能检查声明是否齐全，需亲自核实出处、使用条件及运行记录。稿件级别的 `review-figures` 使用[另一份清单](review_spec.md)。

## 3. 按实际栏宽查找文字堆叠

以下是[可调整的初始值](visual_profiles.json)。它们用于定位风险，不代表某个期刊的投稿要求。

| profile | 文本行框并集 | 每 100 cm² 文字单位 | 单行单位 | 相似文字框起查数 | 纯文字模块盒起查数 | 单幅位图上限 |
|---|---:|---:|---:|---:|---:|---:|
| scene 多视图 | 11.5% | 110 | 16 | 4 | 3 | 55% |
| control 控制与模块 | 14.5% | 130 | 16 | 5 | 3 | 45% |
| evidence 实物对照 | 10% | 90 | 15 | 4 | 3 | 95% |
| quantitative 定量图 | 20% | 155 | 20 | 6 | 4 | 65% |

- 文字框面积取单页 PDF 可提取行框的近似并集，含公式和刻度。中文、日文假名和韩文音节按每字 1 单位计，分词文字中至少两字母的词按 2 单位计。纯公式（数学算子与短符号变量）计 0 单位，含 `× / = / →` 的短英文标签（如 `5 × 5 window`、`Step at k = 34`）按实际英文词计入。公式仍占空间。报告附位置与样例，需识别错误分行、多栏合并或字体编码异常。
- 超过面积或密度初值进入复核。若超过初值的 1.45 倍且叙述性文字框超过图面的 8%，或至少 4 行过长，则阻断。多张近似同尺寸多行说明框（`repeated_cards`）、无内嵌图像或曲线的多行纯文字模块盒（`text_only_boxes`），以及直线或贝塞尔曲线穿过标签中段（`line_through_label`，已按绘制顺序排除白底/不透明标签胶囊遮罩）会单独提示。
- `--width-mm` 以实际刊印宽度计算面积和字号，默认取 PDF 物理宽度。`--baseline` 把旧图归一到同一宽度。新文字量同时超过旧图 120% 且增加超过 12 单位时阻断。行框占比增加超过 3.5 个百分点、文字中位字号降至旧版 90% 以下、位图占比显著降低时复核。换成忠实矢量结果可以解释位图减少。
- 无可提取文字或位图覆盖超过 90% 时需人工辨读。局部截图、转曲和混合图尤其需要检查。程序不做 OCR。不要通过缩字、转曲、拆句、栅格化或扩大空白降低数值。优先把说明变成可核对的输入输出、局部放大、关键关系或短公式，保留必要的定义。
- `gate-export` 支持显式覆盖 `--min-latin-pt`、`--min-script-pt`、`--max-image-share`、`--pdf-version 1.5`（默认输出 LaTeX 友好的 PDF 1.5）、`--embed-svg`（生成单文件 Base64 SVG）与 `--check-drawio`（逐标签渲染可见性核验），并在 QA JSON 的 `thresholds_source` 中记录阈值来源；`audit_pdf()` 将正文拉丁字号与上下标字号分开核验。

## 4. 人工签核和复查

先读 `screen.json` 并修图。遮住名称看作用，灰度看分支，缩至实际宽度看公式和细节，复核正文引用及可编辑版本。逐项记录实际检查结果。完成后在计划副本中写入 `metrics.pdf_sha256` 的值作为顶层 `pdf_sha256`，填写 `inspection` 对象。需有 `science`、`sources`、`label_hidden`、`grayscale`、`print`、`caption`、`editable` 七个布尔字段和具体的 `observation` 文字。缺项待核，任何明确失败或文件指纹改变会阻断。修订图还须提供旧版比对。不要预填通过。

~~~sh
python scripts/figure_cli.py visual-review --pdf current.pdf --width-mm 172 --profile scene --reference style.json --baseline earlier.pdf --plan inspected.json --final --output final-audit.json
~~~

可选的 `scores` 使用配置文件中全部八个键，各按 0–5 人工打分。科学准确性和变换可见性各占 20 分，素材质量与方法特异性各 15 分，层次与视觉工艺各 10 分，图文一致性与印刷编辑各 5 分。0 表示缺失或矛盾，3 表示可以独立核实，5 表示在实际栏宽仍能清楚解释且经逐项验证。科学准确性或图文一致性低于 3 时总分不能抵消问题。勿把总分报告为自动审稿意见。

成功生成报告时，`0 CHECKS_CLEAR` 表示所运行的检查未发现问题，`2 REVIEW` 表示仍需复核，`1 BLOCK` 表示阻断。命令或参数错误也可能返回 1 或 2 且没有报告。Figo 不可用时导出 SVG，指定 `--profile` 的导出会返回 `2 NOT_RUN`，可另用实际 PDF 运行 `visual-review`。已有技术检查、视觉检查和人工审稿分别报告。

## English quick guide

Choose a profile per visual task. Use `learn-style` to measure a local reference and add your own notes about what changes. Declare each panel and its source with `check-plan`. Compare a standalone PDF against the earlier version at equal width with `visual-review`. Review the reported text boxes, visual loss and signal routes. Preserve provenance and scientific qualifiers. Bind the seven inspection fields and an observation to the exact PDF hash before running `--final`. See [runnable examples](../examples/README.md) and [profile settings](visual_profiles.json).
