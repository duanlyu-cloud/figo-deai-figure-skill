# 经典方法的图示选择 / Algorithm atlas

## 先决定读者必须看见的变化

1. **首选实测和实际运行结果**。从同一任务取原始输入、可解释的中间量与对应输出。公开数据也要记录版本和样本编号。可在可复现的小算例上运行经典方法，明确写出简化条件。
2. **再选典型论文图**。定位原始论文中的方法、结构或结果子图。逐图核实数据、工况、图号、裁改、署名与复用条件。可直接采用获准图片，或按原文关系改编并标明改动。仅有文献链接时，先查原图，不能凭记忆伪造。下表链接只定位方法来源，不授予图片复用权。
3. **结构和公式**。无合用结果图时，依据原始定义画能辨认的内部结构、信息交互或几何关系。若没有可信图示，放一条真正决定输出的公式和最少必要变量。保留方法名与条件，推导移至正文。连方程都无依据时，缩小主张或标待核。
4. **标志与图标**。当模型、工具或平台身份有科学意义时，可配经核实的官方标志，如实际用到的框架、仿真器或机器人中间件。优先从官方品牌资源、原论文或用户许可素材中取得，并核对版本、署名与使用条款。不得凭图标推断算法、虚构合作或让图标单独承担科学操作。优先用权重连接、真实输出或关键公式表达算法。避免重新生成商标。
5. **性能边界**。经典实现、借用的论文结果和本文结果分别说明。声称达到 SOTA 时需要相同任务、时间、数据划分、指标方向、对照方法和可核对的评测来源。示意图不给性能排序。比较时只改变待比较因素。

## 选择具体画法

| 方法与一手入口 | 建议展示 | 容易造成的误读 |
|---|---|---|
| [Harris](https://www.bmva-archive.org.uk/bmvc/1988/avc-88-023.html) | 同帧灰度、响应排序、局部极大值回标 | 角点被读作语义目标 |
| [U-Net](https://arxiv.org/abs/1505.04597) | 编解码分辨率、同尺度跳连与真实掩膜 | 只展示 U 形轮廓，掩膜与输入无关 |
| [ResNet](https://arxiv.org/abs/1512.03385) | 主分支和捷径在相加点汇合，核对维度 | 把相加画成拼接 |
| [SAM](https://arxiv.org/abs/2304.02643) | 原图、点或框提示、同图候选掩膜 | 提示或真值被误当预测 |
| [Transformer](https://arxiv.org/abs/1706.03762) | Q、K、V 的来源、归一化轴、实际权重或加权关系 | 随机热图暗示模型解释 |
| [ViT](https://arxiv.org/abs/2010.11929) | 同张图分块、序列位置与输出读出 | 随意改变块顺序 |
| [LoRA](https://arxiv.org/abs/2106.09685) | 冻结权重与低秩支路、秩和相加位置 | 把微调画成重新训练全部权重 |
| [GCN](https://arxiv.org/abs/1609.02907) | 固定节点位置，标邻域、消息和聚合后状态 | 层数与邻域跳数不一致 |
| [KAN](https://arxiv.org/abs/2404.19756) | 边上的可学习函数与节点汇合 | 将普通 MLP 直接改名 |
| [DQN](https://arxiv.org/abs/1312.5602) / [PPO](https://arxiv.org/abs/1707.06347) | 状态、动作、环境下一帧和奖励，区分训练路径与推理路径 | 两类方法共用不适用的回放或更新机制 |
| [CLIP](https://arxiv.org/abs/2103.00020) / [RT-2](https://arxiv.org/abs/2307.15818) | 图文对齐与相似度，或观测、指令、动作序列和实际执行 | 将图文匹配当作真实执行 |
| [DDPM](https://arxiv.org/abs/2006.11239) | 同一样本同一链路的若干去噪时刻，标记方向 | 多张独立生成图拼成采样过程 |
| [NeRF](https://arxiv.org/abs/2003.08934) / [3DGS](https://arxiv.org/abs/2308.04079) | 相机视角、射线采样或投影椭球、同一留出视图 | 混淆体渲染、点云与高斯投影 |
| [ORB-SLAM3](https://arxiv.org/abs/2007.11898) | 关键帧、特征、位姿图和闭环前后轨迹 | 未对齐坐标系就比较误差 |
| [A*](https://doi.org/10.1109/TSSC.1968.300136) / Dijkstra | 同栅格起终点、代价、扩展集和回溯路径 | 将扩展区误作可行解或漏掉车体边界 |
| 卡尔曼滤波 | 预测、实际观测、更新、失测与协方差 | 误把模型协方差当实测精度 |
| MPC / NMPC | 预测时域内候选、目标、约束、选定序列和第一个执行量 | 对线性模型标 NMPC，或把预测当执行 |
| CBF | 名义与修正输入、同一边界、受约束对象 | 只凭一条轨迹宣称全局安全 |
| [高斯过程回归](https://gaussianprocess.org/gpml/chapters/) | 样本、后验均值和带宽，注明潜函数或预测观测 | 阴影来源不明 |
| 数字孪生与硬件在环 | 物理对象、同步的虚拟状态、真实接口和时钟方向 | 普通仿真被画成真实硬件试验 |

## 官方标志的使用位置

当读者需要知道运行平台时，从官方入口核对标志和条件，例如 [PyTorch 品牌资源](https://pytorch.org/brand-guidelines/)、[TensorFlow 指南](https://www.tensorflow.org/extras/tensorflow_brand_guidelines.pdf)、[ROS 商标指南](https://www.ros.org/imgs/TrademarkRulesAndGuidelines2022.pdf)。在实际框架或接口旁只标一次。记录具体版本、下载地址与条款。删除标志后应能凭计算路径认出操作。若平台身份与结论无关，直接省略。图标库缺失、许可不明或标志缩印不清时保留准确短名。

## 公式退路与标注

- 注意力可用 `softmax(QKᵀ/√dₖ)V`，仅表示相应的缩放点积运算。具体掩码和多头处理按原模型补全。
- A* 可用 `f(n) = g(n) + h(n)`。配一小段真实展开与回溯路径通常比再加一行步骤更有信息。
- 线性观测更新可用 `x⁺ = x⁻ + K(z − Hx⁻)`，旁边保留量测和不确定性变化。
- MPC 可展示 `u₀*` 如何从约束优化序列送到执行端。目标、动力学和约束引用正文的实际定义。公式不可从不相关方法借用。

## 可运行素材

[离线算例](../examples/algorithm_cases.py)含 A*、滚动时域控制、间歇观测卡尔曼滤波、Harris 角点和 LoRA。[图件构建器](../examples/method_plates.py)给出四种可编辑组合。按[复现说明](../examples/README.md)生成数值与图件。新增方法时沿用相同记录结构。把可复用的公开素材与项目私有输入分开，保留原文件、数据、参数、运行环境和作者确认过的使用场景。

**English rule.** Prefer matched measurements or executed results. Then consider a verified reusable paper panel, an accurate method-specific structure or the defining equation. A verified official mark may identify the platform. It cannot establish the method or performance. Preserve input identity and state which quantities are measured, inferred, computed or illustrative.
