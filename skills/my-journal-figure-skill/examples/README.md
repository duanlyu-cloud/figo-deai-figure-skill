# 四张可复现的方法图 / Four reproducible figures

在 `my-journal-figure-skill` 目录中运行。四个图件构建器和第五个独立的滤波算例都可离线运行。它们只演示方法，不代表某篇论文的实验或性能。下列命令使用新的输出目录。已安装依赖时也可以用 `python` 运行 CLI。

~~~sh
python examples/algorithm_cases.py --output out/cases.json
uv run scripts/figure_cli.py check-plan --plan examples/scene_plan.json --output out/plan-check.json
uv run scripts/figure_cli.py gate-export --script examples/method_plates.py --func build_scene --fig-id scene --title "A* replanning" --venue ieee_double --profile scene --plan examples/scene_plan.json --out-dir out --output out/scene.json
uv run scripts/figure_cli.py gate-export --script examples/method_plates.py --func build_control --fig-id control --title "Receding horizon" --venue ieee_double --profile control --plan examples/control_plan.json --out-dir out --output out/control.json
uv run scripts/figure_cli.py gate-export --script examples/method_plates.py --func build_evidence --fig-id evidence --title "Harris corners" --venue ieee_double --width-mm 130 --profile evidence --plan examples/evidence_plan.json --out-dir out --output out/evidence.json
uv run scripts/figure_cli.py gate-export --script examples/method_plates.py --func build_lora --fig-id lora --title "Low-rank branch" --venue ieee_double --profile control --plan examples/lora_plan.json --out-dir out --output out/lora.json
~~~

Figo 完整导出 PDF、SVG、PNG 和 draw.io。保留 SVG 旁的 `assets` 目录。draw.io 可单独编辑文字，部分图元会按图层组合。逐个修改曲线、矩阵和标记请用 SVG 或构建脚本。无 Figo 可导出 SVG，以上请求 PDF 检查的命令会报告 `NOT_RUN` 并返回 2。需要离线验证时，先安装 Python 3.10+、PyMuPDF、Pillow、NumPy。`uv run` 首次启动可能下载依赖。参见[视觉审查](../references/visual_review.md)。

## 图注与复算要点 / Suggested captions and checks

**A* · scene**  同一 120 × 80 栅格的初始路径与加入圆形禁入区后的重规划。初始与新路径总代价约为 221.9 和 228.8。蓝色虚线叠加旧路径。扩展集含终点。图示为合成地形，每步代价由两端格点代价的均值乘以八邻域步长得到，禁止贴角穿越。起终点位置不变，禁入半径为 14 个网格单位。色条为归一化高度，光照仅辅助读图。

*The same synthetic cost grid before and after a circular exclusion. Compare the expanded cells, path geometry and cumulative cost. Both paths can be checked with the zero-heuristic solver.*

**滚动时域控制 · control**  无量纲标量仿真。目标在第 34 步从 0.85 变为 0.24，实际对象在第 14 至 44 步有 −0.085 的偏置。每次优化在 41 个恒定输入中，选择未来 8 步平方跟踪误差与输入惩罚之和最小者，只执行一步。中图显示第 34 步的一组候选轨迹和选定轨迹。实测状态在本例中取自仿真器。残差 `e = x⁺ − 0.88x − 0.2u` 更新偏置估计 `d`。这是线性模型的简化算例。

*Reference change, candidate predictions, chosen action and simulated state feedback. The black dashed residual and green estimate in the upper-right plot use a common scale. The prediction horizon is eight steps.*

**Harris · evidence**  左右使用[同一张 CC0 照片](data/NOTICE.md)。以 5 × 5 邻域计算梯度二阶矩，系数 0.04，局部极大值窗口为 13 × 13，响应阈值为最大值的 1%。中间曲线显示归一化峰值排序，右图标出最高的 24 个角点响应。所有点均从原始灰度值算出，无语义标签或人工真值。

*Harris responses on the unmodified camera photograph by Lav Varshney, CC0. The two views share the same frame. The highlighted locations are computed features.*

**LoRA · lora**  根据 [Hu 等的低秩适配关系，式 (3)](https://arxiv.org/pdf/2106.09685#page=4) 独立构图。冻结 8 × 12 合成矩阵，支路秩为 2，缩放为 1，B 从零开始。以 64 个合成向量对已知线性映射进行 120 步批量梯度下降，学习率 0.3。三张权重图共享色标，左侧与右侧均使用同一个留出向量。右图按通道比较两个分支求和前后的值。该图没有使用预训练模型权重。

*The frozen and low-rank branches use a common input. The matrix colors and before/after values come from a seeded, synthetic linear fit. This is an original numerical illustration of the LoRA equation.*

**间歇观测 · Kalman**  `cases.json` 另含 50 步随机游走模型的滤波记录，观测源为加噪正弦，随机种子为 13。第 15 至 28 步只有预测，`sigma` 为模型后验标准差。可用这些序列绘制预测、观测、缺测及恢复。不要将模型协方差解释为实测误差。

## Customization

Figo may group drawing elements into artwork layers in draw.io. For per-element edits use the SVG or the Python builders. Use one of the four plan files as a starting point. Replace its claims, data, conditions and source records before using it in another manuscript. Each builder reads the numerical routine directly. `cases.json` is a reproducibility record, so editing it will not change the drawing. Keep the image attribution and font notices when sharing rendered examples. The older [bilingual pipeline demo](demo_pipeline_figure.py) remains available.
