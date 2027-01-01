"""Portable top-journal CVPR / IEEE / Nature / Chinese-journal semantic SVG builder.

Dual-mode engine for ``my-journal-figure-skill``:
  - **Figo mode** (when ``figo`` / PaperHarness is importable): uses Figo's native
    ``IconLibrary`` (official tech logos + curated SVG icons), ``figo.vector.arrows``,
    and ``font_face_css`` for 100% compatibility with Figo's 22-check Hard Gate & draw.io export.
  - **Standalone fallback mode** (when ``figo`` is absent): uses zero-dependency built-in
    SVG arrows, snapping, and TrueType font stacks so every builder script still runs cleanly.

Strict visual & typographic invariants:
  - 6-layer stacking order (back to front):
      layer-bg -> layer-groups -> layer-nodes -> layer-assets -> layer-edges -> layer-text
  - Pure #FFFFFF canvas, crisp #111827 2.0 px borders, vivid-yet-clean flat pastel fills,
    zero AI dashboard top/left bars or drop shadows.
  - NEVER applies ``font-weight="bold"`` to CJK ``SimHei`` (prevents Chromium Skia Type 3
    fonts); automatically applies crisp bold to pure-Latin English titles.
"""
from __future__ import annotations

import json
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Optional, Sequence, Tuple, Union

from PIL import Image

SKILL_ROOT = Path(__file__).resolve().parent.parent
VENUE_PRESETS_PATH = SKILL_ROOT / "references" / "venue_presets.json"

# ---------------------------------------------------------------------------
# Optional Figo native imports with clean standalone fallbacks
# ---------------------------------------------------------------------------
try:
    from figo.assets.icons import IconLibrary, icon_element
    from figo.canvas.geometry import BBox
    from figo.canvas.svg import SVG_NS, serialize, sub_element, svg_number
    from figo.fonts.faces import font_face_css
    from figo.vector.arrows import Arrow, Markers, draw as draw_figo_arrow, snap as snap_arrow

    HAS_FIGO = True
except ImportError:
    HAS_FIGO = False
    SVG_NS = "http://www.w3.org/2000/svg"

    @dataclass(frozen=True)
    class BBox:  # type: ignore[no-redef]
        x: float
        y: float
        width: float
        height: float

        @property
        def cx(self) -> float:
            return self.x + self.width / 2.0

        @property
        def cy(self) -> float:
            return self.y + self.height / 2.0

    def svg_number(val: float) -> str:  # type: ignore[no-redef]
        s = f"{float(val):.2f}".rstrip("0").rstrip(".")
        return "0" if s in ("", "-0") else s

    def sub_element(parent: ET.Element, tag: str, **kwargs: Any) -> ET.Element:  # type: ignore[no-redef]
        attrs = {}
        for k, v in kwargs.items():
            if v is None:
                continue
            attrs[k.replace("_", "-")] = str(v)
        return ET.SubElement(parent, f"{{{SVG_NS}}}{tag}", attrs)

    def serialize(root: ET.Element) -> str:  # type: ignore[no-redef]
        return ET.tostring(root, encoding="unicode")

    def font_face_css(_family: str = "serif") -> str:  # type: ignore[no-redef]
        return ""

    class Markers:  # type: ignore[no-redef]
        def __init__(self, defs: ET.Element) -> None:
            self.defs = defs
            self._ids: Dict[Tuple[str, float, float, str], str] = {}

        def ensure(self, color: str, length: float, width: float, head: str = "filled") -> str:
            key = (color, round(length, 1), round(width, 1), head)
            if key in self._ids:
                return self._ids[key]
            mid = f"mk-{len(self._ids) + 1}"
            m = sub_element(
                self.defs,
                "marker",
                id=mid,
                viewBox=f"0 0 {svg_number(length)} {svg_number(width)}",
                refX=svg_number(length * 0.9),
                refY=svg_number(width / 2.0),
                markerWidth=svg_number(length),
                markerHeight=svg_number(width),
                orient="auto-start-reverse",
                markerUnits="userSpaceOnUse",
            )
            pts = f"0,0 {svg_number(length)},{svg_number(width / 2.0)} 0,{svg_number(width)}"
            sub_element(
                m,
                "polygon",
                points=pts,
                fill=color if head == "filled" else "#FFFFFF",
                stroke=color if head != "filled" else "none",
                stroke_width="1.2" if head != "filled" else None,
            )
            self._ids[key] = mid
            return mid

    @dataclass
    class Arrow:  # type: ignore[no-redef]
        points: List[Tuple[float, float]]
        color: str = "#111827"
        width: float = 2.0
        dash: Optional[Tuple[float, float]] = None
        head: str = "filled"
        both: bool = False
        curve: bool = False
        head_size: Tuple[float, float] = (10.0, 6.8)

    def snap_arrow(  # type: ignore[no-redef]
        points: Sequence[Tuple[float, float]],
        src: Optional[BBox],
        dst: Optional[BBox],
    ) -> List[Tuple[float, float]]:
        _ = (src, dst)
        return list(points)

    def draw_figo_arrow(parent: ET.Element, arrow: Arrow, markers: Markers) -> ET.Element:  # type: ignore[no-redef]
        pts = arrow.points
        if arrow.curve and len(pts) >= 3:
            d = cubic_path(pts, closed=False)
        else:
            d = "M " + " L ".join(f"{svg_number(x)} {svg_number(y)}" for x, y in pts)
        mid = markers.ensure(arrow.color, arrow.head_size[0], arrow.head_size[1], arrow.head)
        attrs: Dict[str, str] = {
            "d": d,
            "fill": "none",
            "stroke": arrow.color,
            "stroke-width": svg_number(arrow.width),
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
            "marker-end": f"url(#{mid})",
        }
        if arrow.both:
            attrs["marker-start"] = f"url(#{mid})"
        if arrow.dash:
            attrs["stroke-dasharray"] = f"{svg_number(arrow.dash[0])} {svg_number(arrow.dash[1])}"
        return ET.SubElement(parent, f"{{{SVG_NS}}}path", attrs)

ET.register_namespace("", SVG_NS)

# ---------------------------------------------------------------------------
# 1. Venue Presets & Reference Palette
# ---------------------------------------------------------------------------
def load_venue_presets() -> Dict[str, Dict[str, Any]]:
    if VENUE_PRESETS_PATH.is_file():
        return json.loads(VENUE_PRESETS_PATH.read_text(encoding="utf-8")).get("presets", {})
    return {}


def get_venue_preset(venue: str = "cvpr_double") -> Dict[str, Any]:
    presets = load_venue_presets()
    if venue in presets:
        return presets[venue]
    return {
        "label": venue,
        "language": "en",
        "width_mm": 174.0,
        "canvas_w": 1300,
        "min_cjk_pt": 7.0,
        "min_latin_pt": 6.5,
        "font_title": "'PH Termes', 'Times New Roman', serif",
        "font_body": "'PH Termes', 'Times New Roman', serif",
        "font_math": "'Times New Roman', serif",
        "max_single_image_share": 0.35,
    }


PAL: Dict[str, str] = {
    "bg": "#FFFFFF",
    "white": "#FFFFFF",
    "mist": "#F3F4F6",
    "zone_bg": "#FAFBFC",
    "surface": "#F8FAFC",
    "border": "#CBD5E1",
    "border_strong": "#334155",
    "dash_border": "#1E3A5F",
    "ink": "#111827",
    "slate": "#1F2937",
    "muted": "#4B5563",
    "emerald_fill": "#63CAA7",
    "emerald_border": "#111827",
    "mint_fill": "#B8EAD8",
    "mint_border": "#0F766E",
    "mint_pill": "#CBEFE5",
    "lavender_fill": "#E9D9F9",
    "lavender_border": "#5B4B8A",
    "sky_fill": "#8CCBF5",
    "sky_soft": "#DFF1FD",
    "sky_strong": "#8CCBF5",
    "sky_border": "#1D4ED8",
    "cream_fill": "#FDECC8",
    "cream_border": "#92400E",
    "coral_fill": "#FDE2E2",
    "coral_border": "#B91C1C",
    "macro_blue": "#90CCF8",
    "macro_teal": "#9DE0CA",
    "macro_amber": "#FBD696",
    "macro_lavender": "#D7C3F4",
    "navy": "#1E3A8A",
    "navy_mid": "#2563EB",
    "navy_fill": "#E0EEFC",
    "teal": "#0F766E",
    "teal_fill": "#CCF0E4",
    "terra": "#B91C1C",
    "terra_fill": "#FDE2E2",
    "ochre": "#B45309",
    "ochre_fill": "#FDECC8",
    "purple": "#5B21B6",
    "purple_fill": "#E9D9F9",
}

TONE_PRESETS: Dict[str, Tuple[str, str]] = {
    "white": ("#FFFFFF", PAL["ink"]),
    "mist": (PAL["mist"], PAL["slate"]),
    "emerald": (PAL["emerald_fill"], PAL["ink"]),
    "mint": (PAL["mint_fill"], PAL["mint_border"]),
    "sky": (PAL["sky_soft"], PAL["navy"]),
    "sky_strong": (PAL["sky_fill"], PAL["ink"]),
    "lavender": (PAL["lavender_fill"], PAL["lavender_border"]),
    "cream": (PAL["cream_fill"], PAL["cream_border"]),
    "coral": (PAL["coral_fill"], PAL["coral_border"]),
    "navy": (PAL["navy_fill"], PAL["navy"]),
    "teal": (PAL["teal_fill"], PAL["teal"]),
    "ochre": (PAL["ochre_fill"], PAL["ochre"]),
    "terra": (PAL["terra_fill"], PAL["terra"]),
    "purple": (PAL["purple_fill"], PAL["purple"]),
}


# ---------------------------------------------------------------------------
# 2. Provenance Records & Geometry Utilities
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class AssetSpec:
    asset_id: str
    source_path: Path
    dest_filename: str
    href: str
    x: float
    y: float
    width: float
    height: float
    framed: bool = False
    caption: str = ""
    prompt: str = ""
    owner: Optional[str] = None
    origin: str = "generated"
    source_ref: str = ""


@dataclass(frozen=True)
class IconSpec:
    icon_id: str
    ref: str
    url: str = ""
    license: str = ""
    author: str = ""


@dataclass(frozen=True)
class AxesBox:
    """Coordinate mapper returned by ``JournalCanvas.mini_axes``."""

    aid: str
    x: float
    y: float
    w: float
    h: float
    xlim: Tuple[float, float]
    ylim: Tuple[float, float]
    owner: Optional[str] = None

    def map_x(self, vx: float) -> float:
        x0, x1 = self.xlim
        return self.x + (float(vx) - x0) / (x1 - x0) * self.w

    def map_y(self, vy: float) -> float:
        y0, y1 = self.ylim
        return self.y + self.h - (float(vy) - y0) / (y1 - y0) * self.h

    def map(self, vx: float, vy: float) -> Tuple[float, float]:
        return self.map_x(vx), self.map_y(vy)


def fmt_pts(pts: Sequence[Tuple[float, float]]) -> str:
    return " ".join(f"{svg_number(x)},{svg_number(y)}" for x, y in pts)


def cubic_path(pts: Sequence[Tuple[float, float]], closed: bool = False) -> str:
    if len(pts) < 2:
        return ""
    if len(pts) == 2:
        d = f"M {svg_number(pts[0][0])} {svg_number(pts[0][1])} L {svg_number(pts[1][0])} {svg_number(pts[1][1])}"
        return d + (" Z" if closed else "")
    padded = [pts[0], *pts, pts[-1]]
    parts = [f"M {svg_number(pts[0][0])} {svg_number(pts[0][1])}"]
    for p0, p1, p2, p3 in zip(padded, padded[1:], padded[2:], padded[3:]):
        c1 = (p1[0] + (p2[0] - p0[0]) / 6.0, p1[1] + (p2[1] - p0[1]) / 6.0)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6.0, p2[1] - (p3[1] - p1[1]) / 6.0)
        parts.append(
            f"C {svg_number(c1[0])} {svg_number(c1[1])} "
            f"{svg_number(c2[0])} {svg_number(c2[1])} "
            f"{svg_number(p2[0])} {svg_number(p2[1])}"
        )
    if closed:
        parts.append("Z")
    return " ".join(parts)


# ---------------------------------------------------------------------------
# 3. Inline Rich Math / Bilingual TrueType Text Engine
# ---------------------------------------------------------------------------
_TOKEN_RE = re.compile(r"(\{(?:b|i|bi):[^{}]+\}|_\{[^{}]+\}|\^\{[^{}]+\})")


def _has_cjk(text: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def _strip_rich_markup(line: str) -> str:
    out: List[str] = []
    for tok in _TOKEN_RE.split(line):
        if not tok:
            continue
        if tok.startswith(("{bi:", "{b:", "{i:")) and tok.endswith("}"):
            out.append(tok.split(":", 1)[1][:-1])
        elif tok.startswith(("_{", "^{")) and tok.endswith("}"):
            inner = tok[2:-1]
            out.append(inner[2:] if inner.startswith("i:") else inner)
        else:
            out.append(tok)
    return "".join(out)


def estimate_text_width(text: str, fs: float) -> float:
    max_w = 0.0
    for raw_line in text.split("\n"):
        plain = _strip_rich_markup(raw_line)
        w = 0.0
        for ch in plain:
            if "\u4e00" <= ch <= "\u9fff" or "\u3000" <= ch <= "\u303f" or "\uff00" <= ch <= "\uffef":
                w += fs * 1.02
            elif ch in "WM@%":
                w += fs * 0.85
            elif ch in "ilI1.,;:!|()[]/ ":
                w += fs * 0.36
            else:
                w += fs * 0.56
        max_w = max(max_w, w)
    return max_w


def append_rich_text(
    parent: ET.Element,
    x: float,
    y: float,
    text: str,
    *,
    fs: float = 20.0,
    fill: str = PAL["ink"],
    family: str = "'PH Termes', 'Times New Roman', serif",
    math_family: str = "'Times New Roman', serif",
    bold: bool = False,
    anchor: str = "middle",
    owner: Optional[str] = None,
    elem_id: Optional[str] = None,
    role: Optional[str] = None,
    line_height: float = 1.30,
    rotate: Optional[float] = None,
) -> List[ET.Element]:
    """Emit one TrueType <text> element per line (safe for draw.io & Figo bbox checks).

    CRITICAL: Never emits ``font-weight="bold"`` when the line contains CJK characters
    (Chromium Skia turns faux-bold SimHei into unembedded Type 3 fonts).
    """
    lines = text.split("\n")
    step = fs * line_height
    y0 = y - step * (len(lines) - 1) / 2.0
    created: List[ET.Element] = []

    for idx, line in enumerate(lines):
        ly = y0 + idx * step
        attrs: Dict[str, str] = {
            "x": svg_number(x),
            "y": svg_number(ly),
            "font-size": svg_number(fs),
            "font-family": family,
            "fill": fill,
            "text-anchor": anchor,
            "dominant-baseline": "central",
        }
        if bold and not _has_cjk(line):
            attrs["font-weight"] = "bold"
        if owner:
            attrs["ph-owner"] = owner
        if elem_id:
            attrs["id"] = elem_id if len(lines) == 1 else f"{elem_id}-l{idx + 1}"
        if role:
            attrs["ph-role"] = role
        if rotate is not None:
            attrs["transform"] = f"rotate({svg_number(rotate)} {svg_number(x)} {svg_number(ly)})"

        el = ET.SubElement(parent, f"{{{SVG_NS}}}text", attrs)
        tokens = [t for t in _TOKEN_RE.split(line) if t]
        if not tokens:
            el.text = line
        else:
            prev_shift = 0.0
            for tok in tokens:
                if tok.startswith("{bi:") and tok.endswith("}"):
                    ts = ET.SubElement(
                        el, f"{{{SVG_NS}}}tspan",
                        {"font-family": math_family, "font-style": "italic", "font-weight": "bold"},
                    )
                    if prev_shift != 0.0:
                        ts.set("dy", svg_number(-prev_shift))
                        prev_shift = 0.0
                    ts.text = tok[4:-1]
                elif tok.startswith("{b:") and tok.endswith("}"):
                    ts = ET.SubElement(
                        el, f"{{{SVG_NS}}}tspan",
                        {"font-family": math_family, "font-weight": "bold"},
                    )
                    if prev_shift != 0.0:
                        ts.set("dy", svg_number(-prev_shift))
                        prev_shift = 0.0
                    ts.text = tok[3:-1]
                elif tok.startswith("{i:") and tok.endswith("}"):
                    ts = ET.SubElement(
                        el, f"{{{SVG_NS}}}tspan",
                        {"font-family": math_family, "font-style": "italic"},
                    )
                    if prev_shift != 0.0:
                        ts.set("dy", svg_number(-prev_shift))
                        prev_shift = 0.0
                    ts.text = tok[3:-1]
                elif tok.startswith(("_{", "^{")) and tok.endswith("}"):
                    is_sub = tok.startswith("_{")
                    inner = tok[2:-1]
                    italic = inner.startswith("i:")
                    if italic:
                        inner = inner[2:]
                    dy_target = round((fs * 0.24) if is_sub else (-fs * 0.28), 1)
                    ts = ET.SubElement(
                        el, f"{{{SVG_NS}}}tspan",
                        {
                            "font-family": math_family,
                            "font-size": svg_number(round(fs * 0.72, 1)),
                            "dy": svg_number(dy_target - prev_shift),
                        },
                    )
                    if italic:
                        ts.set("font-style", "italic")
                    prev_shift = dy_target
                    ts.text = inner
                else:
                    if prev_shift != 0.0:
                        ts = ET.SubElement(el, f"{{{SVG_NS}}}tspan", {"dy": svg_number(-prev_shift)})
                        prev_shift = 0.0
                        ts.text = tok
                    elif len(el) == 0:
                        el.text = (el.text or "") + tok
                    else:
                        el[-1].tail = (el[-1].tail or "") + tok
        created.append(el)
    return created


# ---------------------------------------------------------------------------
# 4. JournalCanvas: Venue-Aware 6-Layer Semantic SVG Builder
# ---------------------------------------------------------------------------
class JournalCanvas:
    """Builds a top-journal semantic SVG compliant with Figo Hard-Gate & draw.io export."""

    def __init__(
        self,
        height: int,
        width: Optional[int] = None,
        *,
        venue: str = "cvpr_double",
        assets_dirs: Optional[Sequence[Union[str, Path]]] = None,
        refs: Optional[Dict[str, str]] = None,
    ) -> None:
        self.preset = get_venue_preset(venue)
        self.venue = venue
        self.width = int(width if width is not None else self.preset.get("canvas_w", 1300))
        self.height = int(height)
        self.font_title: str = str(self.preset.get("font_title", "'PH Termes', 'Times New Roman', serif"))
        self.font_body: str = str(self.preset.get("font_body", "'PH Termes', 'Times New Roman', serif"))
        self.font_math: str = str(self.preset.get("font_math", "'Times New Roman', serif"))
        self.is_english: bool = str(self.preset.get("language", "en")).startswith("en")
        self.refs: Dict[str, str] = dict(refs or {})
        self.assets_dirs: List[Path] = [Path(p).resolve() for p in (assets_dirs or [])]

        # Pre-load any paper_crops_manifest.json files inside configured asset directories
        self._manifest_meta: Dict[str, Dict[str, Any]] = {}
        for d in self.assets_dirs:
            for cand in (d / "paper_crops_manifest.json", d / "assets_manifest.json"):
                if cand.is_file():
                    try:
                        data = json.loads(cand.read_text(encoding="utf-8"))
                        items = data.get("items") or data.get("assets_by_filename") or {}
                        if isinstance(items, dict):
                            self._manifest_meta.update(items)
                    except Exception:
                        pass

        self.root = ET.Element(
            f"{{{SVG_NS}}}svg",
            {
                "viewBox": f"0 0 {self.width} {self.height}",
                "width": str(self.width),
                "height": str(self.height),
                "font-family": self.font_body,
            },
        )
        self.defs = sub_element(self.root, "defs")
        css = font_face_css("serif")
        if css:
            style_el = sub_element(self.defs, "style")
            style_el.text = css
        self.markers = Markers(self.defs)

        sub_element(
            self.root, "rect",
            x="0", y="0", width=str(self.width), height=str(self.height), fill=PAL["bg"],
        )

        self.layer_bg = sub_element(self.root, "g", id="layer-bg")
        self.layer_groups = sub_element(self.root, "g", id="layer-groups")
        self.layer_nodes = sub_element(self.root, "g", id="layer-nodes")
        self.layer_assets = sub_element(self.root, "g", id="layer-assets")
        self.layer_edges = sub_element(self.root, "g", id="layer-edges")
        self.layer_text = sub_element(self.root, "g", id="layer-text")

        self.boxes: Dict[str, BBox] = {}
        self.groups: Dict[str, ET.Element] = {}
        self.placed_assets: List[AssetSpec] = []
        self.placed_icons: List[IconSpec] = []
        self._used_asset_ids: set[str] = set()
        self._clip_counter = 0
        self._icon_lib: Any = None

    def resolve_asset_path(self, src: Union[str, Path]) -> Path:
        p = Path(src)
        if p.is_file():
            return p.resolve()
        for base in self.assets_dirs:
            for cand in (base / str(src), base / f"{src}.png", base / "paper_crops" / str(src)):
                if cand.is_file():
                    return cand.resolve()
        raise FileNotFoundError(f"Asset not found: {src!r} (searched {self.assets_dirs})")

    def add_clip_rect(self, x: float, y: float, w: float, h: float, rx: float = 0.0) -> str:
        self._clip_counter += 1
        cid = f"clip-{self._clip_counter}"
        cp = sub_element(self.defs, "clipPath", id=cid)
        attrs = {"x": svg_number(x), "y": svg_number(y), "width": svg_number(w), "height": svg_number(h)}
        if rx > 0:
            attrs["rx"] = svg_number(rx)
        sub_element(cp, "rect", **attrs)
        return f"url(#{cid})"

    def zone(
        self,
        gid: str,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str = "",
        *,
        style: Literal["dashed", "soft", "pill_header", "outline"] = "dashed",
        fc: Optional[str] = None,
        ec: Optional[str] = None,
        lw: Optional[float] = None,
        rx: float = 16.0,
        dash: Optional[str] = None,
        title_pos: Literal["top_left", "top_center", "bottom_center", "bottom_left"] = "top_left",
        title_fs: float = 20.5,
        title_color: Optional[str] = None,
        pill_fc: Optional[str] = None,
        pill_pad_x: float = 18.0,
        pill_h: float = 34.0,
        parent: Optional[ET.Element] = None,
    ) -> ET.Element:
        host = parent if parent is not None else self.layer_groups
        g = sub_element(host, "g", id=gid, ph_role="group")

        if style in ("soft", "pill_header"):
            fill_col = fc if fc is not None else PAL["mist"]
            stroke_col = ec if ec is not None else "none"
            stroke_w = lw if lw is not None else (0.0 if stroke_col == "none" else 1.5)
            dash_pat = dash
        elif style == "outline":
            fill_col = fc if fc is not None else "#FFFFFF"
            stroke_col = ec if ec is not None else PAL["border"]
            stroke_w = lw if lw is not None else 1.5
            dash_pat = dash
        else:
            fill_col = fc if fc is not None else PAL["zone_bg"]
            stroke_col = ec if ec is not None else PAL["dash_border"]
            stroke_w = lw if lw is not None else 2.0
            dash_pat = dash if dash is not None else "7 5"

        frame_attrs: Dict[str, str] = {
            "x": svg_number(x), "y": svg_number(y),
            "width": svg_number(w), "height": svg_number(h),
            "rx": svg_number(rx), "fill": fill_col, "stroke": stroke_col,
            "ph-frame": "true",
        }
        if stroke_col != "none" and stroke_w > 0:
            frame_attrs["stroke-width"] = svg_number(stroke_w)
        if dash_pat and stroke_col != "none":
            frame_attrs["stroke-dasharray"] = dash_pat
        ET.SubElement(g, f"{{{SVG_NS}}}rect", frame_attrs)

        if title:
            tc = title_color or PAL["ink"]
            if style == "pill_header":
                pw = min(w - 20.0, estimate_text_width(title, title_fs) + 2.0 * pill_pad_x)
                ph = max(pill_h, title_fs * 1.48)
                px = x + (w - pw) / 2.0 if title_pos in ("top_center", "bottom_center") else x + 16.0
                py = (y + h - ph - 10.0) if title_pos.startswith("bottom") else (y + 10.0)
                ET.SubElement(g, f"{{{SVG_NS}}}rect", {
                    "x": svg_number(px), "y": svg_number(py),
                    "width": svg_number(pw), "height": svg_number(ph),
                    "rx": svg_number(min(10.0, ph / 2.0)),
                    "fill": pill_fc or PAL["mint_pill"], "stroke": "none",
                })
                append_rich_text(
                    self.layer_text, px + pw / 2.0, py + ph / 2.0, title,
                    fs=title_fs, fill=tc, family=self.font_title, math_family=self.font_math,
                    bold=True, anchor="middle", owner=gid, elem_id=f"title-{gid}", role="title",
                )
            else:
                pos_map = {
                    "top_center": (x + w / 2.0, y + 22.0, "middle"),
                    "bottom_center": (x + w / 2.0, y + h - 20.0, "middle"),
                    "bottom_left": (x + 18.0, y + h - 20.0, "start"),
                    "top_left": (x + 18.0, y + 22.0, "start"),
                }
                tx, ty, anch = pos_map[title_pos]
                append_rich_text(
                    self.layer_text, tx, ty, title,
                    fs=title_fs, fill=tc, family=self.font_title, math_family=self.font_math,
                    bold=True, anchor=anch, owner=gid, elem_id=f"title-{gid}", role="title",
                )

        self.boxes[gid] = BBox(x, y, w, h)
        self.groups[gid] = g
        return g

    def box(
        self,
        nid: str,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        title: str = "",
        body: str = "",
        label: Optional[str] = None,
        tone: Optional[str] = None,
        fc: Optional[str] = None,
        ec: Optional[str] = None,
        lw: float = 2.0,
        dash: Optional[str] = None,
        rx: float = 10.0,
        title_fs: float = 20.5,
        body_fs: float = 19.0,
        title_color: Optional[str] = None,
        body_color: str = PAL["ink"],
        align: Literal["center", "left"] = "center",
        pad_x: float = 14.0,
        role: str = "node",
        group_id: Optional[str] = None,
        icon: Optional[Union[str, Tuple[str, str]]] = None,
        icon_size: float = 26.0,
        icon_pos: Literal["top", "left", "top_left"] = "top",
        colored_border: bool = False,
    ) -> ET.Element:
        host = self.groups[group_id] if group_id else self.layer_nodes
        lbl = label or title or body.replace("\n", " ")[:32] or nid
        g = sub_element(host, "g", id=nid, ph_role=role, ph_label=lbl)

        preset_fc, preset_accent = TONE_PRESETS.get(tone or "white", ("#FFFFFF", PAL["ink"]))
        fill_col = fc if fc is not None else preset_fc
        stroke_col = ec if ec is not None else (preset_accent if colored_border else PAL["ink"])

        frame_attrs: Dict[str, str] = {
            "x": svg_number(x), "y": svg_number(y),
            "width": svg_number(w), "height": svg_number(h),
            "rx": svg_number(rx), "fill": fill_col,
            "stroke": stroke_col, "stroke-width": svg_number(lw),
            "ph-frame": "true",
        }
        if dash:
            frame_attrs["stroke-dasharray"] = dash
        ET.SubElement(g, f"{{{SVG_NS}}}rect", frame_attrs)

        icon_ref, icon_col = (icon if isinstance(icon, tuple) else (icon, preset_accent)) if icon else (None, preset_accent)
        tc = title_color or PAL["ink"]
        n_title = len(title.split("\n")) if title else 0
        n_body = len(body.split("\n")) if body else 0
        title_h = n_title * title_fs * 1.24 if title else 0.0
        body_h = n_body * body_fs * 1.26 if body else 0.0
        tb_gap = max(5.0, min(9.0, (h - title_h - body_h) * 0.25)) if (title and body) else 0.0
        text_total_h = title_h + tb_gap + body_h

        text_left, text_right, text_cy = x + pad_x, x + w - pad_x, y + h / 2.0
        if icon_ref is not None:
            if icon_pos == "top":
                icon_gap = 6.0 if text_total_h > 0 else 0.0
                stack_h = icon_size + icon_gap + text_total_h
                top_y = y + max(6.0, (h - stack_h) / 2.0)
                self.place_icon(g, f"icon-{nid}", icon_ref, x + (w - icon_size) / 2.0, top_y, icon_size, icon_size, icon_col)
                text_cy = top_y + icon_size + icon_gap + text_total_h / 2.0
            elif icon_pos == "left":
                ix = x + pad_x
                self.place_icon(g, f"icon-{nid}", icon_ref, ix, y + (h - icon_size) / 2.0, icon_size, icon_size, icon_col)
                text_left = ix + icon_size + 10.0
            else:
                ix = x + pad_x
                self.place_icon(g, f"icon-{nid}", icon_ref, ix, y + 10.0, icon_size, icon_size, icon_col)
                text_left = ix + icon_size + 8.0

        tx = (text_left + text_right) / 2.0 if align == "center" else text_left
        anch = "middle" if align == "center" else "start"

        if title and body:
            append_rich_text(
                self.layer_text, tx, text_cy - text_total_h / 2.0 + title_h / 2.0, title,
                fs=title_fs, fill=tc, family=self.font_title, math_family=self.font_math,
                bold=True, anchor=anch, owner=nid, line_height=1.24,
            )
            append_rich_text(
                self.layer_text, tx, text_cy + text_total_h / 2.0 - body_h / 2.0, body,
                fs=body_fs, fill=body_color, family=self.font_body, math_family=self.font_math,
                anchor=anch, owner=nid, line_height=1.26,
            )
        elif title:
            append_rich_text(
                self.layer_text, tx, text_cy, title,
                fs=title_fs, fill=tc, family=self.font_title, math_family=self.font_math,
                bold=True, anchor=anch, owner=nid, line_height=1.24,
            )
        elif body:
            append_rich_text(
                self.layer_text, tx, text_cy, body,
                fs=body_fs, fill=body_color, family=self.font_body, math_family=self.font_math,
                anchor=anch, owner=nid, line_height=1.26,
            )

        self.boxes[nid] = BBox(x, y, w, h)
        return g

    def pill(
        self,
        pid: str,
        x: float,
        y: float,
        w: float,
        h: float,
        text: str,
        *,
        tone: str = "sky_strong",
        fc: Optional[str] = None,
        ec: Optional[str] = None,
        lw: float = 1.6,
        rx: Optional[float] = None,
        fs: float = 19.5,
        text_color: Optional[str] = None,
        title_font: bool = True,
        as_node: bool = False,
        group_id: Optional[str] = None,
    ) -> ET.Element:
        preset_fc, _ = TONE_PRESETS.get(tone, (PAL["sky_strong"], PAL["ink"]))
        fill_col = fc if fc is not None else preset_fc
        stroke_col = ec if ec is not None else (PAL["ink"] if as_node else "none")
        radius = rx if rx is not None else min(10.0, h / 2.0)

        if as_node:
            return self.box(
                pid, x, y, w, h,
                title=text if title_font else "", body="" if title_font else text,
                fc=fill_col, ec=stroke_col, lw=lw, rx=radius,
                title_fs=fs, body_fs=fs, title_color=text_color or PAL["ink"],
                body_color=text_color or PAL["ink"], group_id=group_id,
            )

        host = self.groups[group_id] if group_id else self.layer_nodes
        attrs: Dict[str, str] = {
            "id": pid, "x": svg_number(x), "y": svg_number(y),
            "width": svg_number(w), "height": svg_number(h),
            "rx": svg_number(radius), "fill": fill_col, "stroke": stroke_col,
        }
        if stroke_col != "none" and lw > 0:
            attrs["stroke-width"] = svg_number(lw)
        el = ET.SubElement(host, f"{{{SVG_NS}}}rect", attrs)
        append_rich_text(
            self.layer_text, x + w / 2.0, y + h / 2.0, text,
            fs=fs, fill=text_color or PAL["ink"],
            family=self.font_title if title_font else self.font_body,
            math_family=self.font_math, bold=title_font, anchor="middle",
            owner=group_id, elem_id=f"txt-{pid}", role="label" if group_id is None else None,
        )
        self.boxes[pid] = BBox(x, y, w, h)
        return el

    def diamond(
        self,
        nid: str,
        cx: float,
        cy: float,
        rx_w: float,
        ry_h: float,
        text: str,
        *,
        ec: str = PAL["ink"],
        fc: str = PAL["mint_fill"],
        lw: float = 2.0,
        fs: float = 19.0,
        group_id: Optional[str] = None,
    ) -> ET.Element:
        host = self.groups[group_id] if group_id else self.layer_nodes
        g = sub_element(host, "g", id=nid, ph_role="node", ph_label=text.replace("\n", " "))
        pts = [(cx, cy - ry_h), (cx + rx_w, cy), (cx, cy + ry_h), (cx - rx_w, cy)]
        sub_element(g, "polygon", points=fmt_pts(pts), fill=fc, stroke=ec, stroke_width=svg_number(lw), ph_frame="true")
        append_rich_text(
            self.layer_text, cx, cy, text, fs=fs, fill=PAL["ink"],
            family=self.font_title, math_family=self.font_math, bold=True, owner=nid,
        )
        self.boxes[nid] = BBox(cx - rx_w, cy - ry_h, rx_w * 2, ry_h * 2)
        return g

    def circle_node(
        self,
        nid: str,
        cx: float,
        cy: float,
        r: float,
        text: str,
        *,
        ec: str = PAL["ink"],
        fc: str = "#FFFFFF",
        lw: float = 2.0,
        fs: float = 19.0,
        text_color: Optional[str] = None,
        title_font: bool = True,
        group_id: Optional[str] = None,
    ) -> ET.Element:
        host = self.groups[group_id] if group_id else self.layer_nodes
        g = sub_element(host, "g", id=nid, ph_role="node", ph_label=text.replace("\n", " "))
        sub_element(g, "circle", cx=svg_number(cx), cy=svg_number(cy), r=svg_number(r), fill=fc, stroke=ec, stroke_width=svg_number(lw), ph_frame="true")
        append_rich_text(
            self.layer_text, cx, cy, text, fs=fs, fill=text_color or PAL["ink"],
            family=self.font_title if title_font else self.font_body,
            math_family=self.font_math, bold=title_font, owner=nid, line_height=1.22,
        )
        self.boxes[nid] = BBox(cx - r, cy - r, r * 2, r * 2)
        return g

    def place_icon(
        self,
        parent: ET.Element,
        icon_id: str,
        ref: str,
        x: float,
        y: float,
        w: float,
        h: float,
        color: str = PAL["ink"],
    ) -> None:
        """Embed a Figo IconLibrary SVG logo/icon (or minimal geometric badge in fallback mode)."""
        if HAS_FIGO:
            if self._icon_lib is None:
                self._icon_lib = IconLibrary.default()
            svg_text, icon_meta = self._icon_lib.svg(ref)
            el = ET.fromstring(
                icon_element(svg_text, element_id=icon_id, source=f"icon:{ref}", box=(x, y, w, h), color=color)
            )
            parent.append(el)
            self.placed_icons.append(
                IconSpec(icon_id=icon_id, ref=ref, url=icon_meta.url, license=icon_meta.license, author=icon_meta.author)
            )
        else:
            # Graceful fallback badge when Figo IconLibrary is not installed
            sub_element(
                parent, "rect",
                id=icon_id, x=svg_number(x), y=svg_number(y),
                width=svg_number(w), height=svg_number(h), rx="6",
                fill=PAL["sky_soft"], stroke=color, stroke_width="1.5",
            )
            short = ref.split("/")[-1][:3].upper()
            append_rich_text(
                self.layer_text, x + w / 2.0, y + h / 2.0, short,
                fs=max(10.0, min(w, h) * 0.36), fill=color, family=self.font_math, bold=True,
            )

    def vignette(
        self,
        vid: str,
        src: Union[str, Path],
        x: float,
        y: float,
        w: Optional[float] = None,
        h: Optional[float] = None,
        *,
        framed: bool = False,
        rx: float = 8.0,
        frame_color: str = PAL["ink"],
        frame_lw: float = 1.5,
        frame_bg: str = "#FFFFFF",
        fit: Optional[Literal["contain", "cover", "stretch"]] = None,
        caption: str = "",
        caption_fs: float = 19.0,
        caption_color: str = PAL["ink"],
        caption_gap: float = 15.0,
        owner: Optional[str] = None,
        group_id: Optional[str] = None,
        layer: Literal["assets", "backdrop"] = "assets",
        as_node: bool = False,
        prompt: str = "",
        origin: Optional[str] = None,
        source_ref: str = "",
        opacity: Optional[float] = None,
    ) -> BBox:
        if vid in self._used_asset_ids:
            raise ValueError(f"Duplicate vignette id: {vid!r}")
        self._used_asset_ids.add(vid)

        src_path = self.resolve_asset_path(src)
        with Image.open(src_path) as im:
            nat_w, nat_h = im.size
        if w is None and h is None:
            raise ValueError(f"vignette({vid!r}) requires w or h")
        if w is not None and h is None:
            h = float(w) * (float(nat_h) / float(nat_w))
        elif h is not None and w is None:
            w = float(h) * (float(nat_w) / float(nat_h))
        w_f, h_f = float(w), float(h)

        dest_filename = src_path.name
        meta = self._manifest_meta.get(src_path.name, {})
        origin = origin or meta.get("kind") or ("reused" if meta.get("source_url") else "generated")
        if origin not in {"original", "generated", "measured", "simulation", "schematic", "reused", "photo", "cad"}:
            raise ValueError(f"Invalid image origin: {origin}")
        source_ref = source_ref or str(meta.get("source_url") or "")
        href = f"assets/{origin}/{dest_filename}"
        if any(a.href.casefold() == href.casefold() and a.source_path != src_path for a in self.placed_assets):
            raise ValueError(f"Conflicting asset names: {dest_filename}")
        if not prompt and src_path.name in self._manifest_meta:
            m = self._manifest_meta[src_path.name]
            attr = m.get("attribution") or m.get("prompt") or src_path.name
            lic = m.get("license")
            prompt = f"{attr} [{lic}]" if lic else str(attr)

        eff_owner = owner if owner is not None else group_id
        eff_fit = fit if fit is not None else ("cover" if framed else "contain")
        par = {"contain": "xMidYMid meet", "cover": "xMidYMid slice", "stretch": "none"}[eff_fit]
        clip_url = self.add_clip_rect(x, y, w_f, h_f, rx=rx) if framed else None

        img_id = f"{vid}-img" if as_node else vid
        img_attrs: Dict[str, str] = {
            "id": img_id, "href": href,
            "x": svg_number(x), "y": svg_number(y),
            "width": svg_number(w_f), "height": svg_number(h_f),
            "preserveAspectRatio": par, "ph-source": source_ref or f"{origin}:{img_id}", "data-origin": origin,
        }
        if clip_url:
            img_attrs["clip-path"] = clip_url
        if opacity is not None:
            img_attrs["opacity"] = svg_number(opacity)

        if as_node:
            g_attrs: Dict[str, str] = {"id": vid, "ph-role": "node", "ph-label": caption or vid}
            if eff_owner:
                g_attrs["ph-owner"] = eff_owner
            host = ET.SubElement(self.layer_assets, f"{{{SVG_NS}}}g", g_attrs)
            if framed:
                sub_element(host, "rect", x=svg_number(x), y=svg_number(y), width=svg_number(w_f), height=svg_number(h_f), rx=svg_number(rx), fill=frame_bg, stroke=frame_color, stroke_width=svg_number(frame_lw), ph_frame="true")
            ET.SubElement(host, f"{{{SVG_NS}}}image", img_attrs)
            if framed:
                sub_element(host, "rect", x=svg_number(x), y=svg_number(y), width=svg_number(w_f), height=svg_number(h_f), rx=svg_number(rx), fill="none", stroke=frame_color, stroke_width=svg_number(frame_lw))
        else:
            host = self.groups[eff_owner] if (layer == "backdrop" and eff_owner and eff_owner in self.groups) else (self.layer_bg if layer == "backdrop" else self.layer_assets)
            need_owner = (layer != "backdrop") and bool(eff_owner)
            if need_owner and eff_owner:
                img_attrs["ph-owner"] = eff_owner
            if framed and frame_bg != "none":
                bg_a = {"x": svg_number(x), "y": svg_number(y), "width": svg_number(w_f), "height": svg_number(h_f), "rx": svg_number(rx), "fill": frame_bg, "stroke": "none"}
                if need_owner and eff_owner:
                    bg_a["ph-owner"] = eff_owner
                ET.SubElement(host, f"{{{SVG_NS}}}rect", bg_a)
            ET.SubElement(host, f"{{{SVG_NS}}}image", img_attrs)
            if framed:
                br_a = {"x": svg_number(x), "y": svg_number(y), "width": svg_number(w_f), "height": svg_number(h_f), "rx": svg_number(rx), "fill": "none", "stroke": frame_color, "stroke-width": svg_number(frame_lw)}
                if need_owner and eff_owner:
                    br_a["ph-owner"] = eff_owner
                ET.SubElement(host, f"{{{SVG_NS}}}rect", br_a)

        if caption:
            append_rich_text(
                self.layer_text, x + w_f / 2.0, y + h_f + caption_gap, caption,
                fs=caption_fs, fill=caption_color, family=self.font_body, math_family=self.font_math,
                anchor="middle", owner=eff_owner, elem_id=f"cap-{vid}",
            )

        bbox = BBox(x, y, w_f, h_f)
        self.boxes[vid] = bbox
        self.placed_assets.append(
            AssetSpec(
                asset_id=img_id, source_path=src_path, dest_filename=dest_filename,
                href=href, x=x, y=y, width=w_f, height=h_f, framed=framed,
                caption=caption, prompt=prompt, owner=eff_owner, origin=origin, source_ref=source_ref,
            )
        )
        return bbox

    def zoo_tile(
        self,
        tid: str,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        label: str,
        icon: Optional[Union[str, Tuple[str, str]]] = None,
        img_src: Optional[Union[str, Path]] = None,
        badge_fc: str = "#FFFFFF",
        badge_ec: str = PAL["border"],
        fs: float = 19.0,
        owner: Optional[str] = None,
        prompt: str = "",
    ) -> BBox:
        """Compact `Model Zoo` / `Algorithm Pool` tile (thumbnail or official logo + 1 short label)."""
        host = self.groups[owner] if (owner and owner in self.groups) else self.layer_nodes
        label_h = 26.0
        vis_h = max(24.0, h - label_h)
        if img_src is not None:
            self.vignette(
                f"{tid}-vis", img_src, x, y, w=w, h=vis_h,
                framed=True, rx=8.0, frame_color=badge_ec, frame_lw=1.3, owner=owner, prompt=prompt,
            )
        else:
            sub_element(
                host, "rect",
                x=svg_number(x), y=svg_number(y), width=svg_number(w), height=svg_number(vis_h),
                rx="10", fill=badge_fc, stroke=badge_ec, stroke_width="1.3",
            )
            if icon is not None:
                iref, icol = icon if isinstance(icon, tuple) else (icon, PAL["ink"])
                isize = min(w - 14.0, vis_h - 10.0, 38.0)
                self.place_icon(host, f"icon-{tid}", iref, x + (w - isize) / 2.0, y + (vis_h - isize) / 2.0, isize, isize, icol)
        append_rich_text(
            self.layer_text, x + w / 2.0, y + vis_h + label_h / 2.0 + 1.0, label,
            fs=fs, fill=PAL["ink"], family=self.font_body, math_family=self.font_math,
            anchor="middle", owner=owner, elem_id=f"lbl-{tid}", role="label" if owner is None else None,
        )
        bbox = BBox(x, y, w, h)
        self.boxes[tid] = bbox
        return bbox

    def macro_arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        *,
        shaft_w: float = 16.0,
        head_w: float = 30.0,
        head_len: float = 18.0,
        fc: str = PAL["macro_blue"],
        ec: str = "none",
        lw: float = 0.0,
    ) -> ET.Element:
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        ux, uy = dx / dist, dy / dist
        nx, ny = -uy, ux
        hl = min(head_len, dist * 0.48)
        neck_x, neck_y = x2 - ux * hl, y2 - uy * hl
        hs, hw = shaft_w / 2.0, head_w / 2.0
        pts = [
            (x1 + nx * hs, y1 + ny * hs),
            (neck_x + nx * hs, neck_y + ny * hs),
            (neck_x + nx * hw, neck_y + ny * hw),
            (x2, y2),
            (neck_x - nx * hw, neck_y - ny * hw),
            (neck_x - nx * hs, neck_y - ny * hs),
            (x1 - nx * hs, y1 - ny * hs),
        ]
        attrs = {"points": fmt_pts(pts), "fill": fc, "stroke": ec}
        if ec != "none" and lw > 0:
            attrs["stroke-width"] = svg_number(lw)
        return ET.SubElement(self.layer_edges, f"{{{SVG_NS}}}polygon", attrs)

    def edge(
        self,
        eid: str,
        src: str,
        dst: str,
        points: Sequence[Tuple[float, float]],
        *,
        color: str = PAL["ink"],
        width: float = 2.2,
        dash: Optional[Tuple[float, float]] = None,
        head: str = "filled",
        both: bool = False,
        curve: bool = False,
        head_size: Tuple[float, float] = (10.0, 6.8),
        snap_ends: bool = True,
        label: str = "",
        label_pos: Optional[Tuple[float, float]] = None,
        label_fs: float = 19.0,
        label_color: Optional[str] = None,
        label_anchor: str = "middle",
    ) -> ET.Element:
        pts = snap_arrow(list(points), self.boxes.get(src), self.boxes.get(dst)) if snap_ends else list(points)
        g = sub_element(self.layer_edges, "g", id=eid, ph_role="edge", ph_from=src, ph_to=dst)
        draw_figo_arrow(
            g,
            Arrow(points=pts, color=color, width=width, dash=dash, head=head, both=both, curve=curve, head_size=head_size),
            self.markers,
        )
        if label:
            lx, ly = label_pos if label_pos else ((pts[0][0] + pts[-1][0]) / 2.0, (pts[0][1] + pts[-1][1]) / 2.0 - 14.0)
            append_rich_text(
                self.layer_text, lx, ly, label, fs=label_fs, fill=label_color or color,
                family=self.font_body, math_family=self.font_math, anchor=label_anchor, owner=eid,
            )
        return g

    def free_arrow(
        self,
        parent: ET.Element,
        points: Sequence[Tuple[float, float]],
        *,
        color: str = PAL["ink"],
        width: float = 2.0,
        dash: Optional[Tuple[float, float]] = None,
        head: str = "filled",
        both: bool = False,
        curve: bool = False,
        head_size: Tuple[float, float] = (9.5, 6.4),
    ) -> ET.Element:
        return draw_figo_arrow(
            parent,
            Arrow(points=list(points), color=color, width=width, dash=dash, head=head, both=both, curve=curve, head_size=head_size),
            self.markers,
        )

    def label(
        self,
        lid: str,
        x: float,
        y: float,
        text: str,
        *,
        fs: float = 19.0,
        color: str = PAL["ink"],
        title_font: bool = False,
        anchor: str = "middle",
        owner: Optional[str] = None,
        line_height: float = 1.26,
        rotate: Optional[float] = None,
        bg_pill: Optional[Tuple[float, float, str, str]] = None,
    ) -> None:
        if bg_pill is not None:
            pw, ph, pfc, pec = bg_pill
            px = x - pw / 2.0 if anchor == "middle" else (x if anchor == "start" else x - pw)
            p_attrs = {
                "x": svg_number(px), "y": svg_number(y - ph / 2.0),
                "width": svg_number(pw), "height": svg_number(ph),
                "rx": "5", "fill": pfc, "stroke": pec, "stroke-width": "1.0" if pec != "none" else "0",
            }
            if owner:
                p_attrs["ph-owner"] = owner
            ET.SubElement(self.layer_edges, f"{{{SVG_NS}}}rect", p_attrs)
        append_rich_text(
            self.layer_text, x, y, text, fs=fs, fill=color,
            family=self.font_title if title_font else self.font_body,
            math_family=self.font_math, bold=title_font, anchor=anchor,
            owner=owner, elem_id=lid, role="label" if owner is None else None,
            line_height=line_height, rotate=rotate,
        )

    def footer(
        self,
        left_items: Sequence[Tuple[str, str, Optional[Tuple[float, float]], str]],
        right_note: str,
        y: Optional[float] = None,
    ) -> None:
        fy = y if y is not None else self.height - 22.0
        sub_element(
            self.layer_bg, "line",
            x1="24", y1=svg_number(fy - 18), x2=svg_number(self.width - 24), y2=svg_number(fy - 18),
            stroke=PAL["border"], stroke_width="1.0", opacity="0.7",
        )
        cur_x = 28.0
        for kind, col, dash, text in left_items:
            if kind == "arrow":
                self.free_arrow(self.layer_bg, [(cur_x, fy), (cur_x + 34, fy)], color=col, width=2.0, dash=dash, head_size=(8.5, 5.5))
                cur_x += 42.0
            elif kind == "box":
                sub_element(self.layer_bg, "rect", x=svg_number(cur_x), y=svg_number(fy - 7), width="22", height="14", rx="3", fill=PAL["sky_soft"], stroke=col, stroke_width="1.8")
                cur_x += 30.0
            append_rich_text(
                self.layer_text, cur_x, fy, text, fs=19.0, fill=PAL["muted"],
                family=self.font_body, math_family=self.font_math, anchor="start",
            )
            cur_x += estimate_text_width(text, 19.0) + 24.0
        append_rich_text(
            self.layer_text, self.width - 28.0, fy, right_note, fs=19.0, fill=PAL["muted"],
            family=self.font_body, math_family=self.font_math, anchor="end",
        )

    def draw_hatch_polygon(
        self,
        parent: ET.Element,
        pts: Sequence[Tuple[float, float]],
        *,
        fc: str,
        ec: str,
        lw: float = 1.8,
        dash: Optional[str] = None,
        hatch_step: float = 14.0,
        hatch_opacity: float = 0.45,
    ) -> None:
        attrs = {"points": fmt_pts(pts), "fill": fc, "stroke": ec, "stroke-width": svg_number(lw)}
        if dash:
            attrs["stroke-dasharray"] = dash
        ET.SubElement(parent, f"{{{SVG_NS}}}polygon", attrs)
        k = 0.72
        n = len(pts)
        cs = [p[0] + k * p[1] for p in pts]
        step_c = hatch_step * math.hypot(1.0, k)
        c_val = min(cs) + step_c * 0.55
        while c_val < max(cs) - 1.0:
            hits: List[Tuple[float, float]] = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                f1, f2 = x1 + k * y1 - c_val, x2 + k * y2 - c_val
                if (f1 <= 0.0 < f2) or (f2 <= 0.0 < f1):
                    t = -f1 / (f2 - f1)
                    hits.append((x1 + t * (x2 - x1), y1 + t * (y2 - y1)))
            hits.sort(key=lambda p: p[1])
            for j in range(0, len(hits) - 1, 2):
                p0, p1 = hits[j], hits[j + 1]
                sub_element(parent, "line", x1=svg_number(p0[0]), y1=svg_number(p0[1]), x2=svg_number(p1[0]), y2=svg_number(p1[1]), stroke=ec, stroke_width="1.1", opacity=svg_number(hatch_opacity))
            c_val += step_c

    # -----------------------------------------------------------------------
    # Lightweight Scientific Plotting & Annotation Primitives (v1.3)
    # -----------------------------------------------------------------------
    def mini_axes(
        self,
        aid: str,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        xlim: Tuple[float, float] = (0.0, 1.0),
        ylim: Tuple[float, float] = (0.0, 1.0),
        xticks: Optional[Sequence[Union[float, Tuple[float, str]]]] = None,
        yticks: Optional[Sequence[Union[float, Tuple[float, str]]]] = None,
        xlabel: str = "",
        ylabel: str = "",
        title: str = "",
        grid_x: bool = False,
        grid_y: bool = True,
        bg: Optional[str] = None,
        bg_rx: float = 0.0,
        axis_color: str = PAL["ink"],
        grid_color: str = "#DFE9EC",
        grid_dash: Optional[str] = None,
        lw: float = 1.7,
        tick_fs: float = 19.0,
        label_fs: float = 20.0,
        title_fs: float = 22.0,
        tick_pad_x: float = 18.0,
        tick_pad_y: float = 14.0,
        axis_arrows: bool = False,
        zero_line_y: bool = False,
        zero_line_x: bool = False,
        draw_frame: bool = True,
        owner: Optional[str] = None,
    ) -> AxesBox:
        """Create a compact vector data-axes frame and return an ``AxesBox`` mapper."""
        if w <= 0 or h <= 0:
            raise ValueError(f"mini_axes({aid!r}) requires positive w and h")
        if not math.isfinite(xlim[0]) or not math.isfinite(xlim[1]) or xlim[0] == xlim[1]:
            raise ValueError(f"mini_axes({aid!r}) requires distinct finite xlim")
        if not math.isfinite(ylim[0]) or not math.isfinite(ylim[1]) or ylim[0] == ylim[1]:
            raise ValueError(f"mini_axes({aid!r}) requires distinct finite ylim")

        ax = AxesBox(aid=aid, x=float(x), y=float(y), w=float(w), h=float(h), xlim=xlim, ylim=ylim, owner=owner)
        if bg is not None:
            attrs: Dict[str, str] = {
                "x": svg_number(x), "y": svg_number(y),
                "width": svg_number(w), "height": svg_number(h),
                "fill": bg, "stroke": "none",
            }
            if bg_rx > 0:
                attrs["rx"] = svg_number(bg_rx)
            ET.SubElement(self.layer_bg, f"{{{SVG_NS}}}rect", attrs)

        def _norm_ticks(items: Sequence[Union[float, Tuple[float, str]]]) -> List[Tuple[float, str]]:
            out: List[Tuple[float, str]] = []
            for item in items:
                if isinstance(item, tuple):
                    out.append((float(item[0]), str(item[1])))
                else:
                    v = float(item)
                    out.append((v, str(int(v)) if v.is_integer() else svg_number(v)))
            return out

        if yticks:
            for idx, (val, txt) in enumerate(_norm_ticks(yticks)):
                py = ax.map_y(val)
                if grid_y:
                    sub_element(
                        self.layer_bg, "line",
                        x1=svg_number(x), y1=svg_number(py), x2=svg_number(x + w), y2=svg_number(py),
                        stroke=grid_color, stroke_width="1.4",
                        stroke_dasharray=grid_dash if grid_dash else None,
                    )
                if txt:
                    append_rich_text(
                        self.layer_text, x - tick_pad_y, py, txt,
                        fs=tick_fs, fill=axis_color, family=self.font_body, math_family=self.font_math,
                        anchor="end", owner=owner, elem_id=f"{aid}-yt-{idx}",
                    )

        if xticks:
            for idx, (val, txt) in enumerate(_norm_ticks(xticks)):
                px = ax.map_x(val)
                if grid_x:
                    sub_element(
                        self.layer_bg, "line",
                        x1=svg_number(px), y1=svg_number(y), x2=svg_number(px), y2=svg_number(y + h),
                        stroke=grid_color, stroke_width="1.4",
                        stroke_dasharray=grid_dash if grid_dash else None,
                    )
                if txt:
                    append_rich_text(
                        self.layer_text, px, y + h + tick_pad_x, txt,
                        fs=tick_fs, fill=axis_color, family=self.font_body, math_family=self.font_math,
                        anchor="middle", owner=owner, elem_id=f"{aid}-xt-{idx}",
                    )

        if zero_line_y and min(ylim) <= 0.0 <= max(ylim):
            py0 = ax.map_y(0.0)
            sub_element(
                self.layer_bg, "line",
                x1=svg_number(x), y1=svg_number(py0), x2=svg_number(x + w), y2=svg_number(py0),
                stroke=PAL["muted"], stroke_width="1.4", stroke_dasharray="5 5",
            )
        if zero_line_x and min(xlim) <= 0.0 <= max(xlim):
            px0 = ax.map_x(0.0)
            sub_element(
                self.layer_bg, "line",
                x1=svg_number(px0), y1=svg_number(y), x2=svg_number(px0), y2=svg_number(y + h),
                stroke=PAL["muted"], stroke_width="1.4", stroke_dasharray="5 5",
            )

        if draw_frame:
            if axis_arrows:
                self.free_arrow(self.layer_bg, [(x, y + h), (x + w + 8.0, y + h)], color=axis_color, width=lw, head_size=(8.0, 5.5))
                self.free_arrow(self.layer_bg, [(x, y + h), (x, y - 6.0)], color=axis_color, width=lw, head_size=(8.0, 5.5))
            else:
                sub_element(
                    self.layer_bg, "polyline",
                    points=fmt_pts([(x, y), (x, y + h), (x + w, y + h)]),
                    fill="none", stroke=axis_color, stroke_width=svg_number(lw),
                    stroke_linejoin="round", stroke_linecap="round",
                )

        if title:
            append_rich_text(
                self.layer_text, x + w / 2.0, y - 20.0, title,
                fs=title_fs, fill=axis_color, family=self.font_title, math_family=self.font_math,
                bold=True, anchor="middle", owner=owner, elem_id=f"{aid}-title",
            )
        if xlabel:
            append_rich_text(
                self.layer_text, x + w / 2.0, y + h + tick_pad_x + (label_fs * 1.15 if xticks else 4.0), xlabel,
                fs=label_fs, fill=axis_color, family=self.font_body, math_family=self.font_math,
                anchor="middle", owner=owner, elem_id=f"{aid}-xlbl",
            )
        if ylabel:
            append_rich_text(
                self.layer_text, x - tick_pad_y - (label_fs * 1.5 if yticks else 8.0), y + h / 2.0, ylabel,
                fs=label_fs, fill=axis_color, family=self.font_body, math_family=self.font_math,
                anchor="middle", rotate=-90.0, owner=owner, elem_id=f"{aid}-ylbl",
            )

        self.boxes[aid] = BBox(x, y, w, h)
        return ax

    def plot_line(
        self,
        ax: AxesBox,
        xs: Sequence[float],
        ys: Sequence[float],
        *,
        color: str = PAL["navy_mid"],
        width: float = 2.8,
        dash: Optional[str] = None,
        step: bool = False,
        smooth: bool = False,
        halo_color: Optional[str] = None,
        halo_width: Optional[float] = None,
        markers: Optional[Literal["circle", "dot"]] = None,
        marker_r: float = 3.6,
        marker_fill: str = "#FFFFFF",
        marker_step: int = 1,
        clip: bool = False,
        layer: Literal["bg", "edges"] = "edges",
    ) -> ET.Element:
        """Plot a 2D curve inside ``ax`` (supports step, smooth cubic, white halo, markers)."""
        if len(xs) != len(ys) or len(xs) < 2:
            raise ValueError("plot_line requires equal-length xs and ys with at least 2 points")
        pts = [ax.map(xv, yv) for xv, yv in zip(xs, ys)]
        draw_pts = (
            [pts[0]] + [p for a, b in zip(pts, pts[1:]) for p in ((b[0], a[1]), b)]
            if step else pts
        )
        host = self.layer_edges if layer == "edges" else self.layer_bg
        clip_url = self.add_clip_rect(ax.x - 1.0, ax.y - 1.0, ax.w + 2.0, ax.h + 2.0) if clip else None

        def _emit(stroke_col: str, stroke_w: float, stroke_dash: Optional[str]) -> ET.Element:
            if smooth and not step and len(draw_pts) >= 3:
                attrs: Dict[str, str] = {
                    "d": cubic_path(draw_pts, closed=False),
                    "fill": "none", "stroke": stroke_col,
                    "stroke-width": svg_number(stroke_w),
                    "stroke-linejoin": "round", "stroke-linecap": "round",
                }
                if stroke_dash:
                    attrs["stroke-dasharray"] = stroke_dash
                if clip_url:
                    attrs["clip-path"] = clip_url
                return ET.SubElement(host, f"{{{SVG_NS}}}path", attrs)
            attrs = {
                "points": fmt_pts(draw_pts),
                "fill": "none", "stroke": stroke_col,
                "stroke-width": svg_number(stroke_w),
                "stroke-linejoin": "round",
            }
            if stroke_dash:
                attrs["stroke-dasharray"] = stroke_dash
            if clip_url:
                attrs["clip-path"] = clip_url
            return ET.SubElement(host, f"{{{SVG_NS}}}polyline", attrs)

        if halo_color:
            _emit(halo_color, halo_width if halo_width is not None else width + 3.2, None)
        el = _emit(color, width, dash)

        if markers:
            step_k = max(1, int(marker_step))
            m_fill = color if markers == "dot" else marker_fill
            for px, py in pts[::step_k]:
                sub_element(
                    host, "circle",
                    cx=svg_number(px), cy=svg_number(py), r=svg_number(marker_r),
                    fill=m_fill, stroke=color, stroke_width="2.0",
                )
        return el

    def plot_band(
        self,
        ax: AxesBox,
        xs: Sequence[float],
        y_lo: Sequence[float],
        y_hi: Sequence[float],
        *,
        fill: str = "#B6DADB",
        opacity: float = 0.65,
        stroke: str = "none",
        stroke_width: float = 0.0,
        clip: bool = False,
        layer: Literal["bg", "edges"] = "bg",
    ) -> ET.Element:
        """Plot a shaded confidence / uncertainty band between ``y_lo`` and ``y_hi``."""
        if not (len(xs) == len(y_lo) == len(y_hi)) or len(xs) < 2:
            raise ValueError("plot_band requires equal-length xs, y_lo, y_hi with >= 2 points")
        upper = [ax.map(xv, yv) for xv, yv in zip(xs, y_hi)]
        lower = [ax.map(xv, yv) for xv, yv in zip(reversed(xs), reversed(y_lo))]
        host = self.layer_bg if layer == "bg" else self.layer_edges
        attrs: Dict[str, str] = {
            "points": fmt_pts(upper + lower),
            "fill": fill,
            "fill-opacity": svg_number(opacity),
            "stroke": stroke,
        }
        if stroke != "none" and stroke_width > 0:
            attrs["stroke-width"] = svg_number(stroke_width)
        if clip:
            attrs["clip-path"] = self.add_clip_rect(ax.x, ax.y, ax.w, ax.h)
        return ET.SubElement(host, f"{{{SVG_NS}}}polygon", attrs)

    def colorbar(
        self,
        cid: str,
        x: float,
        y: float,
        w: float,
        h: float,
        colors: Union[Sequence[str], Callable[[float], str]],
        *,
        n_steps: int = 60,
        vmin_label: str = "",
        vmax_label: str = "",
        center_tick: bool = False,
        title: str = "",
        label_pos: Literal["below", "sides", "above"] = "below",
        fs: float = 20.0,
        vmin_color: str = PAL["ink"],
        vmax_color: str = PAL["ink"],
        title_color: str = PAL["ink"],
        border_color: str = "none",
        border_lw: float = 1.2,
        owner: Optional[str] = None,
    ) -> BBox:
        """Render a crisp vector horizontal colorbar (safe in PDF and draw.io)."""
        if w <= 0 or h <= 0:
            raise ValueError(f"colorbar({cid!r}) requires positive w and h")
        if callable(colors):
            n = max(2, int(n_steps))
            ramp = [colors(j / (n - 1)) for j in range(n)]
        else:
            ramp = list(colors)
            if len(ramp) < 2:
                raise ValueError("colorbar requires at least 2 colors")
        step_w = w / len(ramp)
        for j, col in enumerate(ramp):
            seg_w = step_w + (0.35 if j + 1 < len(ramp) else 0.0)
            sub_element(
                self.layer_bg, "rect",
                x=svg_number(x + j * step_w), y=svg_number(y),
                width=svg_number(seg_w), height=svg_number(h),
                fill=col, stroke="none",
            )
        if border_color != "none" and border_lw > 0:
            sub_element(
                self.layer_bg, "rect",
                x=svg_number(x), y=svg_number(y), width=svg_number(w), height=svg_number(h),
                fill="none", stroke=border_color, stroke_width=svg_number(border_lw),
            )
        if center_tick:
            cx = x + w / 2.0
            sub_element(
                self.layer_edges, "line",
                x1=svg_number(cx), y1=svg_number(y - 5.0),
                x2=svg_number(cx), y2=svg_number(y + h + 5.0),
                stroke=PAL["ink"], stroke_width="1.5",
            )

        if label_pos == "sides":
            cy = y + h / 2.0
            if vmin_label:
                append_rich_text(
                    self.layer_text, x - 12.0, cy, vmin_label,
                    fs=fs, fill=vmin_color, family=self.font_body, math_family=self.font_math,
                    anchor="end", owner=owner, elem_id=f"{cid}-vmin",
                )
            if vmax_label:
                append_rich_text(
                    self.layer_text, x + w + 12.0, cy, vmax_label,
                    fs=fs, fill=vmax_color, family=self.font_body, math_family=self.font_math,
                    anchor="start", owner=owner, elem_id=f"{cid}-vmax",
                )
            if title:
                append_rich_text(
                    self.layer_text, x + w / 2.0, y - 16.0, title,
                    fs=fs, fill=title_color, family=self.font_body, math_family=self.font_math,
                    anchor="middle", owner=owner, elem_id=f"{cid}-title",
                )
        else:
            ly = (y + h + fs * 0.95) if label_pos == "below" else (y - fs * 0.85)
            if vmin_label:
                append_rich_text(
                    self.layer_text, x, ly, vmin_label,
                    fs=fs, fill=vmin_color, family=self.font_body, math_family=self.font_math,
                    anchor="start", owner=owner, elem_id=f"{cid}-vmin",
                )
            if vmax_label:
                append_rich_text(
                    self.layer_text, x + w, ly, vmax_label,
                    fs=fs, fill=vmax_color, family=self.font_body, math_family=self.font_math,
                    anchor="end", owner=owner, elem_id=f"{cid}-vmax",
                )
            if title:
                append_rich_text(
                    self.layer_text, x + w / 2.0, ly, title,
                    fs=fs, fill=title_color, family=self.font_body, math_family=self.font_math,
                    anchor="middle", owner=owner, elem_id=f"{cid}-title",
                )

        bbox = BBox(x, y, w, h)
        self.boxes[cid] = bbox
        return bbox

    def scale_bar(
        self,
        sid: str,
        x: float,
        y: float,
        length_px: float,
        label: str = "",
        *,
        bar_color: str = PAL["ink"],
        halo_color: Optional[str] = "#FFFFFF",
        lw: float = 2.2,
        halo_lw: float = 4.4,
        end_ticks: float = 0.0,
        label_pos: Literal["above", "below", "right"] = "above",
        label_fs: float = 19.0,
        label_color: Optional[str] = None,
        owner: Optional[str] = None,
    ) -> BBox:
        """Draw a high-contrast physical scale bar with optional halo and label."""
        if length_px <= 0:
            raise ValueError(f"scale_bar({sid!r}) requires positive length_px")
        if halo_color:
            sub_element(
                self.layer_edges, "line",
                x1=svg_number(x - 1.0), y1=svg_number(y),
                x2=svg_number(x + length_px + 1.0), y2=svg_number(y),
                stroke=halo_color, stroke_width=svg_number(halo_lw), stroke_linecap="butt",
            )
        sub_element(
            self.layer_edges, "line",
            x1=svg_number(x), y1=svg_number(y),
            x2=svg_number(x + length_px), y2=svg_number(y),
            stroke=bar_color, stroke_width=svg_number(lw), stroke_linecap="butt",
        )
        if end_ticks > 0:
            ht = end_ticks / 2.0
            for tx in (x, x + length_px):
                sub_element(
                    self.layer_edges, "line",
                    x1=svg_number(tx), y1=svg_number(y - ht),
                    x2=svg_number(tx), y2=svg_number(y + ht),
                    stroke=bar_color, stroke_width=svg_number(max(1.4, lw * 0.8)),
                )
        if label:
            lc = label_color or bar_color
            if label_pos == "right":
                lx, ly, anch = x + length_px + 10.0, y, "start"
            elif label_pos == "below":
                lx, ly, anch = x + length_px / 2.0, y + label_fs * 0.85, "middle"
            else:
                lx, ly, anch = x + length_px / 2.0, y - label_fs * 0.80, "middle"
            append_rich_text(
                self.layer_text, lx, ly, label,
                fs=label_fs, fill=lc, family=self.font_body, math_family=self.font_math,
                anchor=anch, owner=owner, elem_id=f"{sid}-lbl",
            )
        bbox = BBox(x, y - max(lw, end_ticks) / 2.0, length_px, max(lw, end_ticks))
        self.boxes[sid] = bbox
        return bbox

    def legend_row(
        self,
        lid: str,
        x: float,
        y: float,
        items: Sequence[Dict[str, Any]],
        *,
        gap: float = 28.0,
        fs: float = 20.0,
        text_color: str = PAL["ink"],
        swatch_w: float = 34.0,
        owner: Optional[str] = None,
    ) -> BBox:
        """Render a horizontal legend row with consistent swatch alignment.

        Each item dict supports:
          - ``label`` (required str)
          - ``kind``: ``"line"`` (default), ``"dot"``, ``"ring"``, ``"box"``, ``"line_marker"``, ``"triangle"``
          - ``color`` (stroke/accent), ``fill`` (optional), ``dash`` (optional), ``lw`` (optional),
            ``r`` (optional radius), ``text_color`` (optional override).
        """
        if not items:
            raise ValueError(f"legend_row({lid!r}) requires at least one item")
        cur_x = float(x)
        for idx, item in enumerate(items):
            kind = str(item.get("kind", "line"))
            col = str(item.get("color", PAL["ink"]))
            fill = str(item.get("fill", "#FFFFFF"))
            dash = item.get("dash")
            lw = float(item.get("lw", 2.8))
            r = float(item.get("r", 5.5))
            lbl = str(item["label"])
            tcol = str(item.get("text_color", text_color))

            if kind == "line":
                sub_element(
                    self.layer_edges, "line",
                    x1=svg_number(cur_x), y1=svg_number(y),
                    x2=svg_number(cur_x + swatch_w), y2=svg_number(y),
                    stroke=col, stroke_width=svg_number(lw),
                    stroke_dasharray=dash if dash else None,
                )
                cur_x += swatch_w + 10.0
            elif kind == "line_marker":
                sub_element(
                    self.layer_edges, "line",
                    x1=svg_number(cur_x), y1=svg_number(y),
                    x2=svg_number(cur_x + swatch_w), y2=svg_number(y),
                    stroke=col, stroke_width=svg_number(lw),
                    stroke_dasharray=dash if dash else None,
                )
                sub_element(
                    self.layer_edges, "circle",
                    cx=svg_number(cur_x + swatch_w), cy=svg_number(y), r=svg_number(r),
                    fill=fill, stroke=col, stroke_width="2.4",
                )
                cur_x += swatch_w + r + 10.0
            elif kind in ("dot", "ring"):
                cx = cur_x + r
                sub_element(
                    self.layer_edges, "circle",
                    cx=svg_number(cx), cy=svg_number(y), r=svg_number(r),
                    fill=col if kind == "dot" else fill,
                    stroke=col, stroke_width=svg_number(2.4 if kind == "ring" else 1.5),
                )
                cur_x += 2.0 * r + 10.0
            elif kind == "box":
                bw = float(item.get("w", 24.0))
                bh = float(item.get("h", 17.0))
                sub_element(
                    self.layer_bg, "rect",
                    x=svg_number(cur_x), y=svg_number(y - bh / 2.0),
                    width=svg_number(bw), height=svg_number(bh),
                    fill=fill, stroke=col, stroke_width=svg_number(float(item.get("lw", 1.6))),
                    stroke_dasharray=dash if dash else None,
                )
                cur_x += bw + 10.0
            elif kind == "triangle":
                pts = [(cur_x, y + 7.0), (cur_x + 8.0, y - 7.0), (cur_x + 16.0, y + 7.0)]
                sub_element(
                    self.layer_edges, "polygon",
                    points=fmt_pts(pts), fill=fill if fill != "#FFFFFF" else col,
                    stroke=col, stroke_width="1.5",
                )
                cur_x += 24.0
            else:
                raise ValueError(f"Unsupported legend item kind: {kind!r}")

            append_rich_text(
                self.layer_text, cur_x, y, lbl,
                fs=fs, fill=tcol, family=self.font_body, math_family=self.font_math,
                anchor="start", owner=owner, elem_id=f"{lid}-{idx}",
            )
            cur_x += estimate_text_width(lbl, fs) + (gap if idx + 1 < len(items) else 0.0)

        bbox = BBox(float(x), float(y) - fs * 0.6, max(1.0, cur_x - float(x)), fs * 1.2)
        self.boxes[lid] = bbox
        return bbox

    def callout_leader(
        self,
        cid: str,
        anchor_xy: Tuple[float, float],
        elbow_xy: Tuple[float, float],
        end_xy: Optional[Tuple[float, float]] = None,
        text: str = "",
        *,
        color: str = PAL["ink"],
        lw: float = 1.8,
        dash: Optional[str] = None,
        dot_r: float = 0.0,
        text_fs: float = 20.0,
        text_color: Optional[str] = None,
        text_bold: bool = False,
        text_anchor: str = "start",
        text_dx: float = 10.0,
        text_dy: float = 0.0,
        owner: Optional[str] = None,
    ) -> ET.Element:
        """Draw a crisp bent scientific callout leader with optional dot and label."""
        pts = [anchor_xy, elbow_xy] + ([end_xy] if end_xy is not None else [])
        el = sub_element(
            self.layer_edges, "polyline",
            id=cid, points=fmt_pts(pts), fill="none", stroke=color,
            stroke_width=svg_number(lw), stroke_linejoin="round",
            stroke_dasharray=dash if dash else None,
        )
        if dot_r > 0:
            sub_element(
                self.layer_edges, "circle",
                cx=svg_number(anchor_xy[0]), cy=svg_number(anchor_xy[1]),
                r=svg_number(dot_r), fill=color, stroke="#FFFFFF", stroke_width="1.2",
            )
        if text:
            tip = pts[-1]
            append_rich_text(
                self.layer_text, tip[0] + text_dx, tip[1] + text_dy, text,
                fs=text_fs, fill=text_color or color,
                family=self.font_title if text_bold else self.font_body,
                math_family=self.font_math, bold=text_bold, anchor=text_anchor,
                owner=owner, elem_id=f"{cid}-lbl",
            )
        return el

    def matrix_heatmap(
        self,
        mid: str,
        x: float,
        y: float,
        matrix: Sequence[Sequence[float]],
        *,
        cell_w: float = 24.0,
        cell_h: float = 24.0,
        color_fn: Optional[Callable[[float], str]] = None,
        vmin: Optional[float] = None,
        vmax: Optional[float] = None,
        border_color: str = PAL["ink"],
        border_lw: float = 1.8,
        cell_gap: float = 0.8,
        bg: str = "#FFFFFF",
        title: str = "",
        title_pos: Literal["top", "bottom"] = "top",
        title_fs: float = 22.0,
        owner: Optional[str] = None,
    ) -> BBox:
        """Render a 2D numeric matrix as crisp vector cells with optional diverging colormap."""
        rows = [list(r) for r in matrix]
        if not rows or not rows[0]:
            raise ValueError(f"matrix_heatmap({mid!r}) requires a non-empty 2D matrix")
        n_rows, n_cols = len(rows), len(rows[0])
        if any(len(r) != n_cols for r in rows):
            raise ValueError(f"matrix_heatmap({mid!r}) requires rectangular rows")

        flat = [float(v) for r in rows for v in r]
        lo = float(vmin) if vmin is not None else min(flat)
        hi = float(vmax) if vmax is not None else max(flat)
        span = max(1e-9, hi - lo)
        half_abs = max(1e-9, max(abs(lo), abs(hi)))

        def _default_diverging(val: float) -> str:
            t = min(1.0, abs(val) / half_abs)
            s_rgb = (249.0, 248.0, 239.0)
            e_rgb = (22.0, 85.0, 147.0) if val < 0 else (180.0, 68.0, 20.0)
            rgb = [int(round(a + (b - a) * t)) for a, b in zip(s_rgb, e_rgb)]
            return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"

        def _default_sequential(val: float) -> str:
            t = max(0.0, min(1.0, (val - lo) / span))
            s_rgb = (241.0, 248.0, 252.0)
            e_rgb = (21.0, 86.0, 154.0)
            rgb = [int(round(a + (b - a) * t)) for a, b in zip(s_rgb, e_rgb)]
            return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"

        mapper = color_fn or (_default_diverging if lo < 0 < hi else _default_sequential)
        total_w, total_h = n_cols * cell_w, n_rows * cell_h
        sub_element(
            self.layer_bg, "rect",
            x=svg_number(x - 1.0), y=svg_number(y - 1.0),
            width=svg_number(total_w + 2.0), height=svg_number(total_h + 2.0),
            fill=bg, stroke=border_color, stroke_width=svg_number(border_lw),
        )
        half_gap = cell_gap / 2.0
        for r_i, row in enumerate(rows):
            for c_i, val in enumerate(row):
                sub_element(
                    self.layer_bg, "rect",
                    x=svg_number(x + c_i * cell_w + half_gap),
                    y=svg_number(y + r_i * cell_h + half_gap),
                    width=svg_number(max(0.5, cell_w - cell_gap)),
                    height=svg_number(max(0.5, cell_h - cell_gap)),
                    fill=mapper(float(val)), stroke="none",
                )
        if title:
            ty = (y - 18.0) if title_pos == "top" else (y + total_h + 22.0)
            append_rich_text(
                self.layer_text, x + total_w / 2.0, ty, title,
                fs=title_fs, fill=PAL["ink"], family=self.font_body, math_family=self.font_math,
                anchor="middle", owner=owner, elem_id=f"{mid}-title",
            )
        bbox = BBox(float(x), float(y), total_w, total_h)
        self.boxes[mid] = bbox
        return bbox

    def to_svg(self) -> str:
        return serialize(self.root)
