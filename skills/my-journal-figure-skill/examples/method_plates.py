"""Four original method plates using JournalCanvas plotting primitives.

All numerical values come directly from ``algorithm_cases.py``.
"""
from pathlib import Path
import sys
import tempfile
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]
from journal_svg_kit import JournalCanvas, sub_element
from algorithm_cases import field, scene, control

INK, BLUE, TEAL, RED = "#162936", "#15569A", "#006F65", "#A5351A"
EDGE, PAPER, GRAY = "#668593", "#FFFFFF", "#DFE9EC"


class Plate(JournalCanvas):
    def __init__(self, height):
        super().__init__(height=height, venue="ieee_double")
        self._ids = 0

    def text(self, x, y, label, size=23, color=INK, anchor="middle"):
        self._ids += 1
        self.label(f"t{self._ids}", x, y, label, fs=size, color=color, anchor=anchor)

    def line(self, pts, color, width=2, dash=None, foreground=True):
        sub_element(
            self.layer_edges if foreground else self.layer_bg,
            "polyline",
            points=" ".join(f"{x:.2f},{y:.2f}" for x, y in pts),
            stroke=color,
            stroke_width=width,
            stroke_dasharray=dash or "none",
            fill="none",
            stroke_linejoin="round",
        )

    def rect(self, x, y, w, h, fill, stroke="none", radius=0, dash=None):
        sub_element(
            self.layer_bg,
            "rect",
            x=x,
            y=y,
            width=w,
            height=h,
            fill=fill,
            stroke=stroke,
            rx=radius,
            stroke_width=1.8,
            stroke_dasharray=dash or "none",
        )

    def dot(self, x, y, r, fill, stroke=INK):
        sub_element(self.layer_edges, "circle", cx=x, cy=y, r=r, fill=fill, stroke=stroke, stroke_width=2.4)

    def arrow(self, points, color=INK, back=False):
        self.free_arrow(
            self.layer_edges,
            points,
            width=2.6,
            dash=(7, 5) if back else None,
            color=color,
            head_size=(12, 9),
        )


def terrain(z, expanded=None, shade=True):
    """RGB numerical plot of a synthetic field. Iso-lines at 0.1 and optional explored cells."""
    levels = [0, 0.17, 0.36, 0.57, 0.75, 1]
    ramp = [[34, 95, 121], [69, 151, 164], [164, 207, 182], [232, 223, 161], [208, 144, 94], [124, 70, 76]]
    rgb = np.stack([np.interp(z, levels, c) for c in zip(*ramp)], axis=2)
    dy, dx = np.gradient(z)
    rgb *= np.clip(1 + 48 * dx + 26 * dy, 0.68, 1.21)[:, :, None]
    if shade:
        rgb[np.abs(z * 10 - np.round(z * 10)) < 0.033] *= 0.78
    if expanded is not None:
        mask = np.zeros((80, 120), dtype=bool)
        for x, y in expanded:
            mask[y, x] = True
        mask_hi = np.repeat(np.repeat(mask, z.shape[0] // 80, axis=0), z.shape[1] // 120, axis=1)
        rgb[~mask_hi] = [236, 238, 235]
    return np.uint8(np.clip(rgb, 0, 255))


def _terrain_hex(t: float) -> str:
    val = np.full((3, 3), 0.001 + t * 0.998)
    return "#%02x%02x%02x" % tuple(terrain(val, shade=False)[1, 1])


def build_scene():
    data = scene()
    c = Plate(718)
    # Lifetime extends through the gate-export copy step.
    c._plot_dir = tempfile.TemporaryDirectory(prefix="method-field-")
    folder = Path(c._plot_dir.name)
    u, v = np.meshgrid((np.arange(1080) + 0.5) / 1080, (np.arange(720) + 0.5) / 720)
    z = field(u, v)

    def plot(name, x, y, w, expanded=None):
        path = folder / (name + ".png")
        Image.fromarray(terrain(z, expanded)).save(path)
        c.vignette(
            name,
            path,
            x,
            y,
            w=w,
            origin="simulation",
            source_ref="algorithm_cases.py#scene",
            prompt="Dimensionless scalar field. A* visits projected onto the same grid.",
        )
        return lambda node: (x + (node[0] + 0.5) * w / 120, y + (node[1] + 0.5) * w / 120)

    c.text(17, 25, "{b:(a)  Synthetic terrain}", 26, INK, "start")
    c.text(548, 25, "{b:(b)  Expanded cells}", 26, INK, "start")
    c.text(931, 25, "{b:(c)  A* route}", 26, INK, "start")
    c.text(1279, 25, "120 × 80", 21, EDGE, "end")
    plot("relief", 17, 58, 456)
    c.macro_arrow(484, 169, 539, 169)

    c.colorbar(
        "cb-height",
        17,
        369,
        456,
        9,
        _terrain_hex,
        n_steps=60,
        vmin_label="{i:z} = 0",
        vmax_label="{i:z} = 1",
        vmin_color=TEAL,
        vmax_color=RED,
        fs=21,
    )
    c.text(247, 400, "{i:c} = 1 + 9{i:z}^{2}", 30)

    c.text(17, 465, "{b:(d)  Accumulated cost}", 25, INK, "start")
    ax_cost = c.mini_axes(
        "ax-cost",
        92,
        493,
        371,
        156,
        xlim=(0.0, 150.0),
        ylim=(0.0, 156.0 / 0.63),
        xticks=[(0, "0"), (150, "150")],
        yticks=[(0, "0"), (100, "100"), (200, "200")],
        grid_y=True,
        grid_color=GRAY,
        axis_color=INK,
        lw=1.7,
        tick_fs=19,
        tick_pad_x=24,
        tick_pad_y=12,
    )
    c.label("ylbl-cost", 22, 571, "∑ {i:c} Δ{i:s}", fs=20, color=INK, rotate=-90.0)
    c.text(277, 673, "Path length (cells)", 20)

    cx, cy, r = data["disk"]
    c.rect(905, 44, 384, 621, "none", EDGE, 17, "8 6")
    for j, (name, col, tag) in enumerate([("before", BLUE, "Initial"), ("after", RED, "Replanned")]):
        y = 60 + j * 337
        d = data[name]
        pos = plot("visited-" + name, 548, y, 311, d["expanded"])
        view = plot("route-" + name, 923, y, 348)
        c.macro_arrow(865, y + 106, 913, y + 106, shaft_w=11, head_w=24)
        if j:
            for func, w in [(view, 348), (pos, 311)]:
                x0, y0 = func((cx, cy))
                c.dot(x0, y0, r * w / 120, "#FFDEBC", RED)
                for sign in [-1, 1]:
                    c.line([(x0 - 8, y0 - sign * 8), (x0 + 8, y0 + sign * 8)], RED, 3)
            c.line([view(p) for p in data["before"]["path"]], BLUE, 2.8, "6 5")
        pts = [view(p) for p in d["path"]]
        c.line(pts, PAPER, 8.1)
        c.line(pts, col, 4.6)
        c.dot(*pts[0], 6, PAPER, INK)
        c.dot(*pts[-1], 6, INK, PAPER)
        c.text(703, y + 233, f"{len(d['expanded']):,} cells", 22, TEAL)
        c.text(1097, y + 251, f"{{b:{tag}}}     {d['cost']:.1f}", 24, col)

        ix, iy = np.array(d["path"]).T
        steps = np.hypot(np.diff(ix), np.diff(iy))
        cost = data["cost_grid"][iy, ix]
        acc = np.r_[0, np.cumsum(0.5 * (cost[:-1] + cost[1:]) * steps)]
        dist = np.r_[0, np.cumsum(steps)]
        c.plot_line(ax_cost, dist, acc, color=col, width=3.6, dash="8 4" if j else None)
        c.line([(116, 513 + j * 28), (156, 513 + j * 28)], col, 3, "8 4" if j else None)
        c.text(166, 513 + j * 28, tag, 20, col, "start")

    c.arrow([(703, 315), (703, 385)], RED)
    c.text(716, 349, "New obstacle", 21, RED, "start")
    c.arrow([(1097, 332), (1097, 382)], TEAL)
    c.text(1111, 354, "Update", 21, TEAL, "start")

    c.legend_row(
        "leg-scene",
        602,
        691,
        [
            {"kind": "ring", "color": INK, "fill": PAPER, "r": 6.0, "label": "Start"},
            {"kind": "dot", "color": INK, "r": 6.0, "label": "Goal"},
            {"kind": "ring", "color": RED, "fill": "#FFDEBC", "r": 8.5, "label": "Exclusion", "text_color": RED},
            {"kind": "box", "color": EDGE, "fill": "#ECEEEB", "w": 24.0, "h": 19.0, "label": "Unexpanded"},
        ],
        gap=58.0,
        fs=21.0,
    )
    return c


def build_control():
    data = control()
    c = Plate(510)
    states, fan = data["history"], data["fan"]
    c.rect(14, 78, 243, 294, "#E1F2FB", INK, 15)
    c.rect(332, 13, 439, 430, "#FFDBAC", INK, 15)
    c.rect(887, 14, 394, 177, "#E4F4E3", TEAL, 15)
    c.rect(887, 254, 394, 189, "#F8FAFC", INK, 14)

    c.text(135, 109, "{b:Reference}", 26)
    c.text(551, 43, "{b:Receding horizon}", 28)
    c.text(1086, 42, "{b:Residual update}", 25)
    c.text(1086, 280, "{b:Simulated response}", 25)
    c.text(135, 151, "{i:r}({i:k})", 26, BLUE)
    c.text(550, 86, "{i:x}^{+} = 0.88{i:x} + 0.2{i:u} + {i:d}", 27)
    c.text(550, 127, "{i:J} = ∑ [({i:x} − {i:r})^{2} + 0.06{i:u}^{2}]", 26)
    c.text(550, 163, "{i:H} = 8     ·     −1 ≤ {i:u} ≤ 1", 22)
    c.text(1085, 78, "{i:d}^{+} = {i:d} + 0.48 ({i:e} − {i:d})", 25, TEAL)
    c.text(135, 336, "Step at {i:k} = 34", 22)
    c.text(551, 415, "{i:u}* = arg min {i:J}({i:u})", 28)

    c.arrow([(257, 222), (332, 222)])
    c.text(295, 197, "{i:r}", 24, BLUE)
    c.arrow([(771, 341), (887, 341)])
    c.text(829, 319, "{i:u}*", 26)
    c.arrow([(887, 99), (771, 99)], TEAL, True)
    c.text(829, 78, "{i:d}", 25, TEAL)
    c.arrow([(1086, 254), (1086, 191)], TEAL)
    c.text(1107, 220, "{i:e}", 26, TEAL)
    c.arrow([(1189, 443), (1189, 483), (551, 483), (551, 443)], BLUE)
    c.text(863, 463, "{i:x}^{+}", 24, BLUE)
    c.text(16, 482, "Dimensionless simulation", 21, EDGE, "start")

    ks = [r["k"] for r in states]
    targets = [r["target"] for r in states]
    xs_sim = [r["x"] for r in states]
    residuals = [r["residual"] for r in states]
    ds = [r["d"] for r in states]

    ax_ref = c.mini_axes(
        "ax-ref", 51, 171, 180, 119,
        xlim=(0.0, 61.0), ylim=(0.0, 1.0),
        xticks=[(0, "0"), (34, "34"), (61, "61")],
        yticks=[(1.0, "1")],
        grid_y=False, axis_color=INK, lw=1.65, tick_fs=18, tick_pad_x=16, tick_pad_y=12,
    )
    c.plot_line(ax_ref, ks, targets, color=BLUE, width=3.5, dash="8 5", step=True)

    ax_resp = c.mini_axes(
        "ax-resp", 926, 306, 330, 91,
        xlim=(0.0, 61.0), ylim=(0.0, 1.0),
        xticks=[(0, "0"), (34, "34"), (61, "61")],
        yticks=[(1.0, "1")],
        grid_y=False, axis_color=INK, lw=1.65, tick_fs=18, tick_pad_x=16, tick_pad_y=12,
    )
    c.plot_line(ax_resp, ks, targets, color=BLUE, width=3.5, dash="8 5", step=True)
    c.plot_line(ax_resp, ks, xs_sim, color=TEAL, width=3.5)
    c.text(1073, 423, "{i:k}", 21)
    c.text(1001, 374, "{i:x}", 22, TEAL)
    c.text(967, 303, "{i:r}", 21, BLUE)

    ax_res = c.mini_axes(
        "ax-res", 974, 111, 286, 58,
        xlim=(0.0, 61.0), ylim=(-0.10, 0.0),
        yticks=[(0.0, "0"), (-0.085, "−0.085")],
        grid_y=False, draw_frame=False, zero_line_y=True,
        axis_color=INK, tick_fs=18, tick_pad_y=11,
    )
    c.line([(974, 111), (974, 169)], EDGE, 1.4, foreground=False)
    for yv in (0.0, -0.085):
        py = ax_res.map_y(yv)
        c.line([(969, py), (974, py)], EDGE, 1.4, foreground=False)
    c.plot_line(ax_res, ks, residuals, color=INK, width=3.5, dash="6 5", step=True)
    c.plot_line(ax_res, ks, ds, color=TEAL, width=3.5)
    c.line([(1204, 141), (1232, 141)], INK, 2.5, "6 4")
    c.text(1245, 141, "{i:e}", 20, INK)
    c.line([(1204, 166), (1232, 166)], TEAL, 3)
    c.text(1245, 166, "{i:d}", 21, TEAL)

    # Prediction fan at the step drop in the reference
    c.rect(352, 190, 400, 198, "#FFF6E7", "none", 10)
    ax_fan = c.mini_axes(
        "ax-fan", 365, 196, 302, 164,
        xlim=(0.0, 8.0), ylim=(-1.0, 1.0),
        grid_y=False, draw_frame=False, zero_line_y=True,
    )
    c.plot_line(ax_fan, [0.0, 8.0], [0.24, 0.24], color=BLUE, width=2.25, dash="8 5")
    c.text(675, ax_fan.map_y(0.24), "{i:r} = 0.24", 19, BLUE, "start")
    horizon_idx = list(range(9))
    for trial in fan["candidates"][::4]:
        c.plot_line(ax_fan, horizon_idx, trial, color="#CB9462", width=1.8)
    best_trial = fan["candidates"][fan["chosen"]]
    c.plot_line(ax_fan, horizon_idx, best_trial, color=TEAL, width=4.0, markers="circle", marker_r=3.7, marker_fill=PAPER)
    c.text(442, 358, "{i:k} = 34 → 42", 21)
    return c


def build_evidence():
    """Photo and actual feature response. The second placement adds only vector overlays."""
    from algorithm_cases import harris
    result = harris()
    candidates = result["peaks"]
    k = result["shown"]
    photo = HERE / result["frame"]
    c = Plate(537)
    credit = "https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.camera"
    c.text(17, 28, "{b:(a)  Camera}", 26, INK, "start")
    c.text(651, 28, "{b:(b)  Harris response}", 26)
    c.text(857, 28, "{b:(c)  Local maxima}", 26, INK, "start")
    for x, key in [(17, "input"), (857, "output")]:
        c.vignette(
            key,
            photo,
            x,
            56,
            w=426,
            origin="photo",
            source_ref=credit,
            prompt="Camera, Lav Varshney, CC0. Unmodified grayscale frame.",
        )
    c.rect(487, 65, 326, 152, "#E0F1FB", BLUE, 13)
    c.text(650, 99, "{i:M} = ⟨∇{i:I} ∇{i:I}^{T}⟩", 29)
    c.text(650, 147, "{i:R} = det {i:M} − 0.04 tr^{2} {i:M}", 26)
    c.text(650, 188, "5 × 5 window", 24)
    c.macro_arrow(447, 140, 483, 140, shaft_w=10, head_w=24)
    c.arrow([(650, 217), (650, 250)])

    c.text(650, 273, "Peak rank", 24)
    n_cand = len(candidates)
    ax_rank = c.mini_axes(
        "ax-rank",
        513,
        300,
        285,
        136,
        xlim=(1.0, float(n_cand)),
        ylim=(0.0, 1.05),
        xticks=[(1.0, "1"), (float(n_cand), str(n_cand))],
        yticks=[(0.0, "0"), (1.0, "1")],
        grid_y=False,
        axis_color=INK,
        lw=1.8,
        tick_fs=24,
        tick_pad_x=20,
        tick_pad_y=12,
    )
    ranks = [float(i + 1) for i in range(n_cand)]
    norm_vals = [v / candidates[0][2] for _, _, v in candidates]
    c.plot_line(ax_rank, ranks, norm_vals, color=EDGE, width=2.4)
    c.plot_line(ax_rank, ranks[:k], norm_vals[:k], color=RED, width=3.6)
    cut_x = ax_rank.map_x(float(k))
    c.line([(cut_x, 309), (cut_x, 436)], RED, 2.0, "5 4")
    c.text(cut_x + 14, 310, str(k), 24, RED, "start")
    c.text(687, 337, "{i:R} / {i:R}_{max}", 32, INK)
    c.macro_arrow(807, 359, 851, 359, shaft_w=11, head_w=25)

    for u, v, _ in candidates[:k]:
        x, y = 857 + 426 * (u + 0.5) / 512, 56 + 426 * (v + 0.5) / 512
        c.dot(x, y, 5.4, "none", "#122133")
        c.dot(x, y, 4.2, "none", "#FFB029")
    c.text(17, 510, "Lav Varshney   ·   CC0", 24, INK, "start")
    c.text(652, 510, "13 × 13 peak window", 24, EDGE)
    c.text(1070, 510, "Top 24 responses", 24, INK)
    return c


def build_lora():
    """Synthetic rank-two adaptation. Both paths use the same held-out vector."""
    from algorithm_cases import lora
    d = lora()
    c = Plate(527)
    c.text(87, 34, "{b:Input}   {i:x}", 26)
    c.text(469, 34, "{b:Frozen}   {i:W}_{0}    8 × 12", 25)
    c.text(1095, 34, "{b:Output channels}", 26)
    c.rect(205, 257, 532, 209, "#F0F7F5", TEAL, 15)
    c.text(221, 283, "{b:LoRA}     {i:r} = 2", 25, TEAL, "start")
    c.text(720, 283, "{i:α} / {i:r} = 1", 23, TEAL, "end")

    c.line([(87, 76), (87, 431)], EDGE, 1.6)
    for j, value in enumerate(d["x"]):
        y = 84 + 30 * j
        c.line([(87, y), (87 + 34 * value, y)], INK, 3)
        c.dot(87 + 34 * value, y, 4, INK, INK)
    for x, lab in [(19, "−2"), (87, "0"), (155, "2")]:
        c.text(x, 450, lab, 21)
    c.line([(19, 431), (155, 431)], EDGE, 1.6)
    c.line([(178, 147), (178, 374)], INK, 2.6)
    c.arrow([(144, 243), (178, 243)])
    c.dot(178, 243, 4, INK)
    c.arrow([(178, 147), (319, 147)])
    c.arrow([(178, 374), (246, 374)])
    c.arrow([(617, 147), (795, 147)])
    c.arrow([(531, 374), (611, 374)], TEAL)
    c.text(568, 354, "{i:Ax}", 23, TEAL)
    c.arrow([(666, 374), (817, 374), (817, 169)], TEAL)
    c.text(710, 124, "{i:W}_{0}{i:x}", 25)
    c.text(795, 332, "{i:BAx}", 23, TEAL, "end")
    c.dot(817, 147, 21, PAPER)
    for dx, dy in [(11, 0), (0, 11)]:
        c.line([(817 - dx, 147 - dy), (817 + dx, 147 + dy)], INK, 2.7)
    c.arrow([(838, 147), (901, 147)])
    c.text(868, 124, "{i:y}", 26)
    c.text(387, 324, "{i:A}    2 × 12", 23)
    c.text(640, 447, "{i:B}    8 × 2", 23)

    def div_color(value):
        end = np.array([22, 85, 147] if value < 0 else [180, 68, 20])
        start = np.array([249, 248, 239])
        return "#%02X%02X%02X" % tuple(np.rint(start + (end - start) * min(1.0, abs(value) / 0.75)).astype(int))

    c.matrix_heatmap("mat-W0", 324, 55, d["W0"], cell_w=24, cell_h=23, color_fn=div_color, border_color=INK)
    c.matrix_heatmap("mat-A", 249, 348, d["A"], cell_w=23, cell_h=26, color_fn=div_color, border_color=INK)
    c.matrix_heatmap("mat-B", 615, 304, d["B"], cell_w=24, cell_h=15, color_fn=div_color, border_color=INK)

    c.text(23, 499, "Synthetic weights", 23, INK, "start")
    c.colorbar(
        "cb-weights",
        271,
        492,
        292,
        14,
        lambda t: div_color(-0.75 + 1.5 * t),
        n_steps=65,
        vmin_label="−0.75",
        vmax_label="0.75",
        label_pos="sides",
        center_tick=True,
        fs=21,
    )
    c.text(798, 499, "{i:y} = {i:W}_{0}{i:x} + {i:BAx}", 27)

    c.legend_row(
        "leg-lora",
        961,
        82,
        [
            {"kind": "ring", "color": BLUE, "fill": PAPER, "r": 6.0, "label": "Frozen", "text_color": BLUE},
            {"kind": "dot", "color": TEAL, "r": 6.0, "label": "Adapted", "text_color": TEAL},
        ],
        gap=58.0,
        fs=22.0,
    )
    for x, txt in [(949, "−1"), (1108, "0"), (1267, "1")]:
        c.line([(x, 110), (x, 436)], EDGE if txt == "0" else GRAY, 1.5, "5 5")
        c.text(x, 456, txt, 22)
    for k, (a, b) in enumerate(zip(d["base_y"], d["y"])):
        y = 126 + 42 * k
        c.text(926, y, str(k + 1), 21)
        c.line([(949, y), (1267, y)], GRAY, 1.4, foreground=False)
        u, v = 1108 + 159 * a, 1108 + 159 * b
        c.line([(u, y), (v, y)], INK, 2.7)
        c.dot(u, y, 7.6, PAPER, BLUE)
        c.dot(v, y, 4.8, TEAL, TEAL)
    c.text(1108, 499, "One held-out vector", 22, EDGE)
    return c
