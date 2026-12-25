"""Minimal runnable top-journal organic pipeline demo for ``my-journal-figure-skill``.

Demonstrates the CVPR / IEEE / Chinese top-journal De-AI visual grammar:
  - Top pastel scenario pill + borderless soft strip + broad sky-blue macro arrows
  - Crisp 2.0 px dark-ink boxes (emerald decision hub, mint diamond, lavender executor, white backend)
  - Borderless soft `Algorithm Pool` using official Figo vector logos (`logos/pytorch-icon`, `logos/nvidia`, `logos/python`)
  - 100% planar zero-crossing orthogonal flow and TrueType bilingual + math typography.
"""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from journal_svg_kit import JournalCanvas, PAL


def build_demo_figure(venue: str = "cvpr_double") -> JournalCanvas:
    c = JournalCanvas(height=620, venue=venue)

    # Top centered scenario pill
    c.pill(
        "pill-top",
        410.0,
        12.0,
        480.0,
        36.0,
        "Illustrative Embodied Perception–Control Pipeline",
        fc=PAL["mint_pill"],
        ec="none",
        rx=12.0,
        fs=20.0,
        title_font=True,
    )

    # Top borderless scenario strip
    c.zone("group-top", 20, 56, 1260, 152, style="soft", fc=PAL["mist"], rx=16)
    c.box("node-input", 44, 82, 260, 100, title="Multi-Modal Input", body="{b:z}_{i:t}, {i:q}({i:t})", tone="white", group_id="group-top")
    c.macro_arrow(318, 132, 376, 132, shaft_w=16, head_w=28, head_len=16, fc=PAL["macro_blue"])
    c.box("node-encode", 390, 82, 330, 100, title="Mapping & Estimation", body="{bi:T}_{i:b}^{i:n}, {b:Σ}", tone="sky_strong", group_id="group-top")
    c.macro_arrow(734, 132, 792, 132, shaft_w=16, head_w=28, head_len=16, fc=PAL["macro_blue"])
    c.zone(
        "group-map", 806, 72, 448, 120,
        title="Layered Scene State", style="dashed", fc="#FFFFFF",
        ec=PAL["dash_border"], lw=2.0, rx=14, title_pos="bottom_center", title_fs=19.5,
        parent=c.groups["group-top"],
    )
    c.pill("pill-l1", 832, 92, 184, 52, "Geometry / DEM", tone="sky", ec=PAL["ink"], lw=1.6, fs=19.0, group_id="group-map")
    c.pill("pill-l2", 1044, 92, 184, 52, "Risk & Footprint", tone="cream", ec=PAL["ink"], lw=1.6, fs=19.0, group_id="group-map")

    # Bottom organic control loop (planar 0-crossing layout)
    c.box("node-planner", 44, 268, 204, 104, title="Policy Planner", body="Constraints · {i:R}_{min}", tone="emerald", icon=("tabler/brain", PAL["ink"]), icon_pos="top", icon_size=24.0)
    c.diamond("node-gate", 146, 446, 98, 42, "{i:q}({i:t}) ≥ {i:q}_{min}?", fc=PAL["mint_fill"])
    c.box("node-safe", 44, 518, 204, 54, title="Safe Fallback", tone="cream")

    c.zone("group-pool", 306, 338, 456, 234, title="Algorithm Pool", style="soft", fc=PAL["mist"], rx=16, title_pos="bottom_center", title_fs=19.5)
    c.zoo_tile("tile-pt", 330, 358, 124, 92, label="PyTorch Seg", icon="logos/pytorch-icon", owner="group-pool")
    c.zoo_tile("tile-nv", 472, 358, 124, 92, label="Online ID", icon="logos/nvidia", owner="group-pool")
    c.zoo_tile("tile-py", 614, 358, 124, 92, label="CBF Solver", icon="logos/python", owner="group-pool")
    c.pill("pill-p1", 330, 470, 196, 48, "NMPC / sMPC", tone="white", ec=PAL["ink"], lw=1.6, fs=19.0, group_id="group-pool")
    c.pill("pill-p2", 542, 470, 196, 48, "Factor Graph", tone="white", ec=PAL["ink"], lw=1.6, fs=19.0, group_id="group-pool")

    c.box("node-backend", 856, 244, 180, 62, title="Map Backend", body="Prior · {b:Σ}", tone="white")
    c.box("node-exec", 812, 376, 192, 92, title="Executor", body="Action {bi:u}_{i:t}", tone="lavender")
    c.box("node-output", 1064, 376, 212, 92, title="Executed State", body="Verified Output", tone="sky_strong")

    # Planar zero-crossing edges
    c.edge("e-pl-gate", "node-planner", "node-gate", [(146, 372), (146, 404)])
    c.edge("e-gate-no", "node-gate", "node-safe", [(146, 488), (146, 518)], label="N", label_pos=(126, 502), label_color=PAL["terra"])
    c.edge("e-gate-pool", "node-gate", "group-pool", [(244, 446), (306, 446)], label="Y", label_pos=(264, 466), label_color=PAL["teal"])
    c.edge("e-gate-exec", "node-gate", "node-exec", [(244, 446), (278, 446), (278, 314), (784, 314), (784, 404), (812, 404)], label="Nominal {bi:u}_{i:t}", label_pos=(532, 298), label_color=PAL["navy"])
    c.edge("e-pool-exec", "group-pool", "node-exec", [(762, 442), (812, 442)])
    c.edge("e-map-back", "group-map", "node-backend", [(946, 192), (946, 244)])
    c.edge("e-back-exec", "node-backend", "node-exec", [(946, 306), (946, 376)])
    c.edge("e-exec-out", "node-exec", "node-output", [(1004, 422), (1064, 422)], color=PAL["navy"])
    c.edge("e-fb", "node-exec", "node-planner", [(834, 376), (834, 232), (146, 232), (146, 268)], color=PAL["teal"], dash=(7, 5), label="Closed-Loop Feedback", label_pos=(490, 250), label_color=PAL["teal"])

    c.footer(
        [
            ("arrow", PAL["ink"], None, "Data / Planning Flow"),
            ("arrow", PAL["teal"], (7, 5), "Closed-Loop Feedback"),
        ],
        "Demo Template · figo-deai-figure-skill",
    )
    return c


def build_demo_zh() -> JournalCanvas:
    """Chinese-journal preset smoke test (172.00 mm double-column full width)."""
    c = JournalCanvas(height=360, venue="aas_double")
    c.zone("g-zh", 20, 16, 1260, 286, title="中文顶刊排版与防乱码示例", style="pill_header", fc=PAL["mist"], pill_fc=PAL["mint_pill"], title_pos="top_center")
    c.box("n-1", 56, 108, 280, 118, title="多源传感感知", body="{bi:T}_{i:b}^{i:n} · 视觉/雷达", tone="sky", group_id="g-zh")
    c.box("n-2", 506, 108, 288, 118, title="分层约束规划", body="{i:R}_{min} · {i:W}_{i:c}", tone="emerald", group_id="g-zh")
    c.box("n-3", 964, 108, 280, 118, title="安全抗扰执行", body="NMPC + CBF 滤波", tone="lavender", group_id="g-zh")
    c.edge("e-12", "n-1", "n-2", [(336, 167), (506, 167)], label="状态与协方差 {b:Σ}", label_pos=(421, 145))
    c.edge("e-23", "n-2", "n-3", [(794, 167), (964, 167)], color=PAL["navy"], label="指令 {bi:u}_{i:t}", label_pos=(879, 145))
    c.footer([("arrow", PAL["ink"], None, "前向数据流"), ("arrow", PAL["navy"], None, "控制流")], "172.00 mm 中文期刊双栏示例")
    return c
