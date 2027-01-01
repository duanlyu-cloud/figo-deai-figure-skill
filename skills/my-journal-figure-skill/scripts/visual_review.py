"""Local reference measurements and editable-text diagnostics for single figures."""
from __future__ import annotations

from collections import Counter
import json
import math
import re
import unicodedata
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pymupdf as fitz
from PIL import Image, ImageOps

from review_figures import (
    KIND_TO_PLAN,
    SKILL_VERSION,
    digest,
    extract_figure_panels,
    resolve_bool,
)

CONFIG = json.loads((Path(__file__).resolve().parents[1] / "references" / "visual_profiles.json").read_text("utf8"))
PROFILES = CONFIG["profiles"]
RETURNS = {"CHECKS_CLEAR": 0, "REVIEW": 2, "BLOCK": 1}
CJK = re.compile(r"[\u3400-\u9fff\u3040-\u30ff\uac00-\ud7af]")
WORD = re.compile(r"[^\W\d_]+(?:[-'][^\W\d_]+)*", re.UNICODE)
_MATH_OPS = frozenset({
    "arg", "min", "max", "det", "tr", "sin", "cos", "tan", "sec", "csc", "cot",
    "sinh", "cosh", "tanh", "arcsin", "arccos", "arctan", "exp", "log", "ln", "lg",
    "lim", "sup", "inf", "sgn", "mod", "diag", "var", "cov", "std", "abs", "dim",
    "ker", "span", "grad", "div", "curl", "vec", "const", "nom", "ref", "est",
    "obs", "des", "cmd", "buf", "veh", "col", "err", "tot", "avg", "rms", "icr",
    "sat", "arc", "hose", "safe",
})
_MATH_ID_RE = re.compile(r"^(?:[A-Z]{2,}[a-z]|[A-Z]{2})$")
_ENGLISH_STOP_2 = frozenset({
    "in", "at", "to", "is", "no", "on", "or", "of", "if", "as", "by",
    "be", "we", "he", "it", "do", "go", "up", "so", "an", "my", "us", "ok",
})


def _is_math_token(word):
    low = word.lower()
    if low in _MATH_OPS:
        return True
    if low in _ENGLISH_STOP_2:
        return False
    return bool(_MATH_ID_RE.match(word))


def report(path, result):
    """Never overwrite input, reference profiles, existing diagnostics or a prior review."""
    out = Path(path)
    if out.suffix.lower() != ".json" or out.exists():
        raise ValueError("Choose a new .json output path")
    out.parent.mkdir(parents=True, exist_ok=True)
    result.update(version=SKILL_VERSION, human_review_required=True)
    with out.open("x", encoding="utf8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
    status = result.get("status", "CHECKS_CLEAR")
    print(f"{status}: {len(result.get('findings', []))} findings -> {out}")
    return RETURNS[status]


def decision(findings):
    if any(f["severity"] == "block" for f in findings):
        return "BLOCK"
    return "REVIEW" if findings else "CHECKS_CLEAR"


def pixels(page):
    zoom = 720 / max(page.rect.width, page.rect.height)
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csRGB, alpha=False, annots=False)
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3)


def signature(rgb):
    """Describe layout and surface colors only. Never retain source pixels or text."""
    h, w = rgb.shape[:2]
    if min(h, w) < 9:
        raise ValueError("Provide the full figure at a readable size")
    # Use continuous darkness so a pale semantic panel does not count like a photograph.
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
    density = np.clip((248 - lum) / 220, 0, 1)
    chroma = rgb.max(2) - rgb.min(2)
    grid = [round(float(cell.mean()), 4) for row in np.array_split(density, 3)
            for cell in np.array_split(row, 3, axis=1)]
    colors = rgb[(chroma > 32) & (lum > 42) & (lum < 242)]
    accents = []
    if len(colors):
        key = (colors.astype(int) // 32) @ np.array([64, 8, 1])
        for ix in np.argsort(-np.bincount(key))[:5]:
            bucket = colors[key == ix]
            if len(bucket):
                accents.append("#%02X%02X%02X" % tuple(np.median(bucket, axis=0).astype(int)))
    return dict(aspect=round(w/h, 3), grid=grid, white_share=round(float((rgb.min(2) > 244).mean()), 4),
                chromatic_share=round(float((chroma > 32).mean()), 4), accents=accents)


def learn(args):
    source = Path(args.input)
    if source.suffix.lower() == ".pdf":
        with fitz.open(source) as doc:
            if len(doc) != 1:
                raise ValueError("Supply one cropped reference figure, not a manuscript")
            style = signature(pixels(doc[0]))
    else:
        with Image.open(source) as image:
            img = ImageOps.exif_transpose(image)
            img.thumbnail((720, 720))
            rgba = img.convert("RGBA")
            view = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba)
            style = signature(np.asarray(view.convert("RGB")))
    return report(args.output, dict(kind="figure-style-v1", profile=args.profile,
                  layout=style, roles=PROFILES[args.profile]["roles"], notes=args.note or [],
                  limits="Coarse descriptors only. Name the focal object, transformation and feedback by inspection."))


def coverage(rects, canvas):
    # Approximate the union of clipped boxes on a fixed grid. Overlaps count once.
    mask = np.zeros((720, 960), dtype=bool)
    for box in rects:
        x0, y0, x1, y1 = fitz.Rect(box) & canvas
        if x0 < x1 and y0 < y1:
            sx, sy = 960/canvas.width, 720/canvas.height
            mask[int((y0-canvas.y0)*sy):math.ceil((y1-canvas.y0)*sy),
                 int((x0-canvas.x0)*sx):math.ceil((x1-canvas.x0)*sx)] = True
    return round(float(mask.mean()), 4)


def prose_units(text):
    """A CJK character = one unit. A word in a space-delimited script = two.

    Pure equations (math operators + short variable symbols) score 0, while short
    English labels that include ×, =, or → (e.g. '5 × 5 window', 'Step at k = 34')
    still count their non-math prose words.
    """
    chars = len(CJK.findall(text))
    rest = unicodedata.normalize("NFKC", CJK.sub(" ", text))
    words = WORD.findall(rest)
    symbols = re.search(r"[=∑≤≥→∈≈±∫<>∂∇×∪∩]", rest)
    if symbols:
        prose_words = [w for w in words if len(w) > 1 and not _is_math_token(w)]
        if not chars and not prose_words:
            return 0
        return chars + 2 * len(prose_words)
    if not chars and not words:
        return 0
    return chars + 2 * sum(len(w) > 1 for w in words)


def _clip_segment_length(a, b, mid):
    """Return length of segment a->b inside rectangle mid (Liang-Barsky)."""
    if max(a.x, b.x) < mid.x0 or min(a.x, b.x) > mid.x1 or max(a.y, b.y) < mid.y0 or min(a.y, b.y) > mid.y1:
        return 0.0
    t0, t1 = 0.0, 1.0
    for start, delta, lo, hi in ((a.x, b.x - a.x, mid.x0, mid.x1), (a.y, b.y - a.y, mid.y0, mid.y1)):
        if delta:
            u, v = sorted(((lo - start) / delta, (hi - start) / delta))
            t0, t1 = max(t0, u), min(t1, v)
        elif not lo < start < hi:
            return 0.0
    return max(0.0, t1 - t0) * math.dist(a, b)


def _cubic_points(p0, p1, p2, p3, steps=16):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        x = (u ** 3) * p0.x + 3 * (u ** 2) * t * p1.x + 3 * u * (t ** 2) * p2.x + (t ** 3) * p3.x
        y = (u ** 3) * p0.y + 3 * (u ** 2) * t * p1.y + 3 * u * (t ** 2) * p2.y + (t ** 3) * p3.y
        pts.append(fitz.Point(x, y))
    return pts


def _is_opaque_mask(drawing):
    fill = drawing.get("fill")
    if fill is None:
        return False
    opacity = drawing.get("fill_opacity")
    if opacity is not None and opacity < 0.85:
        return False
    items = drawing.get("items") or []
    return any(cmd[0] == "re" for cmd in items) or len(items) >= 4


def crossings(drawings, lines):
    """Screen central label bands against line and Bezier strokes, respecting later pill masks."""
    # Pre-index opaque filled mask shapes in paint order so white/colored label pills
    # drawn after a stroke (before text) do not trigger false positives.
    masks = [(idx, fitz.Rect(d["rect"])) for idx, d in enumerate(drawings) if _is_opaque_mask(d)]
    hits = []
    for box, _, text in lines:
        if len(text.strip()) < 2 or box.width < 1.3 * box.height:
            continue
        x0, y0, x1, y1 = box
        mid = fitz.Rect(x0 + .09 * box.width, y0 + .34 * box.height, x1 - .09 * box.width, y1 - .29 * box.height)
        mid_area = max(1e-9, mid.get_area())
        for idx, item in enumerate(drawings):
            if item.get("type") != "s" or item.get("closePath"):
                continue
            if item.get("stroke_opacity") == 0:
                continue
            r = fitz.Rect(item["rect"])
            if r.x0 >= mid.x1 or r.x1 <= mid.x0 or r.y0 >= mid.y1 or r.y1 <= mid.y0:
                continue
            length = 0.0
            for cmd in item["items"]:
                if cmd[0] == "l" and len(cmd) >= 3:
                    length += _clip_segment_length(cmd[1], cmd[2], mid)
                elif cmd[0] == "c" and len(cmd) >= 5:
                    pts = _cubic_points(cmd[1], cmd[2], cmd[3], cmd[4])
                    for a, b in zip(pts, pts[1:]):
                        length += _clip_segment_length(a, b, mid)
            if length <= .40 * mid.width:
                continue
            # Check whether an opaque pill/mask painted AFTER this stroke covers the central band
            masked = any(
                m_idx > idx and (m_rect & mid).get_area() >= 0.85 * mid_area
                for m_idx, m_rect in masks
            )
            if not masked:
                hits.append(dict(bbox=list(box), sample=text[:60]))
                break
    return hits


def _is_single_box_chrome(drawing):
    """True if a PyMuPDF drawing is a single sharp or rounded rectangle (not a curve/plot)."""
    items = drawing.get("items") or []
    if len(items) == 1 and items[0][0] == "re":
        return True
    if not (drawing.get("closePath") or drawing.get("fill") is not None):
        return False
    if 4 <= len(items) <= 8:
        # Chromium exports <rect rx="..."> as 4 axis-aligned lines + 4 corner cubic curves (or 4 lines)
        n_l = sum(1 for cmd in items if cmd[0] == "l")
        n_c = sum(1 for cmd in items if cmd[0] == "c")
        if n_l + n_c == len(items) and n_l <= 4 and n_c <= 4:
            axis_aligned = all(
                abs(cmd[1].x - cmd[2].x) <= 1.0 or abs(cmd[1].y - cmd[2].y) <= 1.0
                for cmd in items if cmd[0] == "l"
            )
            if axis_aligned:
                return True
    return False


def text_only_boxes(drawings, lines, images, canvas):
    """Detect framed module boxes containing multi-line prose with no embedded plot or imagery."""
    canvas_area = max(1e-9, canvas.get_area())
    candidates = []
    for d in drawings:
        r = fitz.Rect(d["rect"]) & canvas
        if r.is_empty:
            continue
        area_frac = r.get_area() / canvas_area
        if not (0.014 < area_frac < 0.35) or r.width < 0.11 * canvas.width or r.height < 0.06 * canvas.height:
            continue
        items = d.get("items") or []
        is_box_shape = any(cmd[0] == "re" for cmd in items) or (
            len(items) >= 4 and (d.get("fill") is not None or d.get("color") is not None)
        )
        if not is_box_shape:
            continue
        # Ignore full-canvas or pure white unstroked backdrop fills
        if d.get("color") is None and d.get("fill") == (1.0, 1.0, 1.0):
            continue
        if not any((r & prev).get_area() > 0.85 * min(r.get_area(), prev.get_area()) for prev in candidates):
            candidates.append(r)

    img_rects = [fitz.Rect(info["bbox"]) & canvas for info in images if info.get("bbox")]
    flagged = []
    for r in candidates:
        # Skip outer grouping zones that enclose two or more smaller candidate boxes
        enclosed_children = sum(
            1 for other in candidates
            if other != r and other.get_area() < 0.8 * r.get_area()
            and (r & other).get_area() >= 0.85 * other.get_area()
        )
        if enclosed_children >= 2:
            continue

        box_lines = [(lb, n, txt) for lb, n, txt in lines if (lb.tl + lb.br) * 0.5 in r and n > 0]
        if len(box_lines) < 2 or sum(n for _, n, _ in box_lines) < 8:
            continue

        # Any meaningful raster image inside this box disqualifies it as text-only
        if any((r & ir).get_area() >= 0.08 * r.get_area() for ir in img_rects):
            continue

        # Check for meaningful internal vector graphics (axes, curves, icons, plots)
        inner = fitz.Rect(r.x0 + 2.0, r.y0 + 2.0, r.x1 - 2.0, r.y1 - 2.0)
        internal_prims = 0
        internal_segs = 0
        if not inner.is_empty:
            for d in drawings:
                dr = fitz.Rect(d["rect"]) & canvas
                if dr.is_empty or dr.get_area() >= 0.85 * r.get_area():
                    continue
                if (inner & dr).get_area() < 0.70 * max(1e-9, dr.get_area()):
                    continue
                items = d.get("items") or []
                is_box = _is_single_box_chrome(d)
                # Ignore text-background pills & card header banners wrapping a single text line
                if is_box and _is_opaque_mask(d) and any(
                    (lb.tl + lb.br) * 0.5 in dr
                    and (dr & lb).get_area() >= 0.80 * max(1e-9, lb.get_area())
                    and dr.height <= max(2.6 * lb.height, lb.height + 16.0)
                    for lb, _, _ in lines
                ):
                    continue
                # Ignore thin decorative top/left accent bars inside an AI-style card
                if is_box and d.get("fill") is not None and min(dr.width, dr.height) <= 8.0:
                    continue
                # Ignore a single thin horizontal rule/divider inside a text box
                if len(items) == 1 and items[0][0] == "l" and abs(items[0][1].y - items[0][2].y) <= 1.5:
                    continue
                internal_prims += 1
                internal_segs += 1 if is_box else len(items)

        if internal_prims >= 2 or internal_segs >= 4:
            continue
        flagged.append(dict(
            bbox=list(r),
            lines=len(box_lines),
            units=sum(n for _, n, _ in box_lines),
            sample=" / ".join(t[:32] for _, _, t in box_lines[:2]),
        ))
    return flagged


def repeated_boxes(drawings, lines, canvas):
    """Screen for repeated prose cards. Ignore small cells, charts and empty backgrounds."""
    groups = []
    for path in drawings:
        r = fitz.Rect(path["rect"]) & canvas
        if r.is_empty or not .012 < r.get_area()/canvas.get_area() < .28 or r.width < .125*canvas.width:
            continue
        if not (any(item[0] == "re" for item in path["items"]) or
                (path.get("fill") and len(path["items"]) >= 4)):
            continue
        centers = [n for box, n, _ in lines if (box.tl + box.br)*.5 in r and n]
        if len(centers) < 2 or sum(centers) < 10:
            continue
        for group in groups:
            rep = group[0]
            if abs(r.width/rep.width-1) <= .15 and abs(r.height/rep.height-1) <= .20:
                if not any((r & prev).get_area() > .8*r.get_area() for prev in group):
                    group.append(r)
                break
        else:
            groups.append([r])
    return [list(r) for r in max(groups, key=len, default=[])]


def measures(path, width_mm, budget):
    with fitz.open(path) as doc:
        if len(doc) != 1 or not doc.is_pdf:
            raise ValueError("Expected a single-figure PDF")
        page = doc[0]
        canvas = page.rect * page.derotation_matrix
        width = width_mm if width_mm is not None else page.rect.width*25.4/72
        if not math.isfinite(width) or width <= 0:
            raise ValueError("Invalid print width")
        area = (width/10)**2 * page.rect.height/page.rect.width
        lines, sizes = [], []
        for block in page.get_text("dict", flags=fitz.TEXTFLAGS_TEXT)["blocks"]:
            for line in block.get("lines", []):
                txt = "".join(s["text"] for s in line["spans"]).strip()
                if not txt:
                    continue
                units = prose_units(txt)
                lines.append((fitz.Rect(line["bbox"]), units, txt))
                sizes.extend(s["size"]*width*72/(page.rect.width*25.4) for s in line["spans"]
                             if prose_units(s["text"]) > 0)
        images = page.get_image_info()
        drawings = page.get_drawings()
        text_share = coverage([r for r, _, _ in lines], canvas)
        prose = sum(n for _, n, _ in lines)
        long_lines = [dict(bbox=list(r), units=n, sample=t[:68]) for r, n, t in lines if n > budget["line_units"]]
        pdf_panels = extract_figure_panels(page.get_text())
        return dict(pdf_sha256=digest(path), width_mm=round(width, 2), area_cm2=round(area, 2),
                    text_lines=len(lines), units=prose, units_per_100cm2=round(prose*100/area, 2),
                    text_share=text_share, prose_share=coverage([r for r, n, _ in lines if n], canvas),
                    long_lines=long_lines, repeated_cards=repeated_boxes(drawings, lines, canvas),
                    text_only_boxes=text_only_boxes(drawings, lines, images, canvas),
                    possible_crossings=crossings(drawings, lines),
                    panels=pdf_panels,
                    body_pt_median=round(float(np.median(sizes)), 2) if sizes else None,
                    rasters=len(images), raster_share=coverage([i["bbox"] for i in images], canvas),
                    layout=signature(pixels(page)))


def compare_reference(layout, path, profile, flag):
    ref = json.loads(Path(path).read_text("utf8"))
    if ref.get("kind") != "figure-style-v1" or ref.get("profile") not in PROFILES:
        raise ValueError("Supply a learn-style JSON profile")
    src = ref["layout"]
    if (not isinstance(src["grid"], list) or len(src["grid"]) != 9
            or not all(0 <= v <= 1 for v in src["grid"]+[src["white_share"], src["chromatic_share"]])
            or not 0 < src["aspect"] < 100):
        raise ValueError("Invalid reference geometry")
    gap = round(sum(abs(l-r) for l, r in zip(layout["grid"], src["grid"]))/9, 4)
    delta = dict(grid_mean_difference=gap, aspect_ratio=round(layout["aspect"]/src["aspect"], 3),
                 white_share_delta=round(layout["white_share"]-src["white_share"], 4),
                 chromatic_share_delta=round(layout["chromatic_share"]-src["chromatic_share"], 4))
    if profile != ref["profile"]:
        flag("profile_mismatch", "Check which reference governs this panel.")
    if gap > .16 or abs(delta["white_share_delta"]) > .28:
        flag("composition_shift", "Compare visual emphasis and reading order. Different subject matter may justify this.")
    if delta["aspect_ratio"] < 0.65 or delta["aspect_ratio"] > 1.55:
        flag("aspect_shift", "Compare aspect ratio and printed proportions against the reference.")
    return dict(reference_sha256=digest(Path(path)), deltas=delta, roles=ref.get("roles", []),
                notes=ref.get("notes", []))


def analyze(pdf, profile, width_mm=None, baseline=None, reference=None):
    budget = PROFILES[profile]
    curr = measures(Path(pdf), width_mm, budget)
    findings = []

    def flag(code, action, severity="review"):
        findings.append(dict(code=code, severity=severity, action=action))

    result = dict(profile=profile, limits=budget, metrics=curr, findings=findings, human_review_required=True,
                  scope="Single-figure PDF. Text boxes are estimates. No OCR, AI-origin detection or evidence certification.")
    if curr["raster_share"] > .9 or not curr["text_lines"]:
        flag("text_unverified", "Inspect outlined or rasterized labels, symbols and scales manually.")
    for key in ["text_share", "units_per_100cm2"]:
        if curr[key] > budget[key]:
            flag("dense_"+key, "Move explanations into the caption. Preserve units, conditions and equations.",
                 "block" if curr[key] > 1.45*budget[key] and curr["prose_share"] > .08 else "review")
    if curr["possible_crossings"]:
        flag("line_through_label", "Inspect line segments in central text bands and check occlusion or masks.")
    if curr["long_lines"]:
        flag("long_labels", "Inspect the flagged lines. Keep essential qualifiers. Move procedural prose out.",
             "block" if len(curr["long_lines"]) >= 4 else "review")
    if len(curr["repeated_cards"]) >= budget["cards"]:
        flag("repeated_cards", "Replace repeated explanatory boxes with matched inputs and outputs.")
    if len(curr["text_only_boxes"]) >= budget.get("text_only_boxes", 3):
        flag("text_only_boxes", "Replace pure-text module boxes with real inputs, plots, equations or physical views.")
    if baseline:
        old = measures(Path(baseline), curr["width_mm"], budget)
        result["baseline"] = old
        if not old["text_lines"] or old["raster_share"] > .9:
            flag("baseline_unverified", "The previous PDF may contain text in pixels or outlines. Verify by sight.")
        elif curr["units"] > max(old["units"]+12, old["units"]*1.2):
            flag("prose_growth", "Recover the earlier visual or justify the extra terms.", "block")
        if old["body_pt_median"] and curr["body_pt_median"] and curr["body_pt_median"] < .90*old["body_pt_median"]:
            flag("shrunk_type", "Compare printed text size. Avoid shrinking labels to improve occupancy.")
        if curr["raster_share"] + .08 < old["raster_share"]*.75:
            flag("lost_imagery", "Verify that the lost imagery was redundant or replaced by a genuine vector result.")
        if curr["text_share"] > old["text_share"]+.035:
            flag("text_growth", "Inspect new text areas and recover lost plot space.")
    if reference:
        result["comparison"] = compare_reference(curr["layout"], reference, profile, flag)
    result["status"] = decision(findings)
    return result


KINDS = {
    "measurement": ("source", "conditions"),
    "computed": ("method", "code", "inputs", "parameters", "seed"),
    "simulation": ("method", "code", "inputs", "parameters", "seed"),
    "paper": ("source", "panel", "credit", "terms", "changes"),
    "architecture": ("method", "source", "structure"),
    "formula": ("equation", "symbols", "source"),
    "photo": ("source", "terms"),
    "cad": ("source", "view"),
    "original": ("source",),
    "generated": ("model", "prompt", "reference", "disclosure", "structure_check"),
    "logo": ("identity", "source", "terms"),
    "geometry": ("basis",),
}
_FIELD_ALIASES = {
    "source": ("source", "source_url", "attribution"),
    "panel": ("panel", "source_panel"),
    "terms": ("terms", "license"),
}
_IMAGE_CAPABLE_KINDS = frozenset({"measurement", "simulation", "computed", "paper", "photo", "cad", "original", "generated"})
CHECKS = ("science", "sources", "label_hidden", "grayscale", "print", "caption", "editable")


def _cross_check_svg_and_panels(rows, svg_path, pdf_panels, flag):
    """Cross-check SVG placed images and PDF panel letters against plan.json declarations."""
    all_plan_kinds = set()
    declared_files = []
    for row in rows:
        pid = row.get("id", "figure")
        for item in row.get("assets") or []:
            raw_kind = item.get("kind")
            canon = KIND_TO_PLAN.get(raw_kind, raw_kind)
            all_plan_kinds.add(canon)
            if isinstance(item.get("file"), str) and item["file"].strip():
                declared_files.append((pid, Path(item["file"].strip()).name))

    if svg_path is not None:
        svg_root = ET.parse(Path(svg_path)).getroot()
        svg_images = []
        for node in svg_root.iter():
            if node.tag.split("}")[-1] != "image":
                continue
            href = node.get("href") or node.get("{http://www.w3.org/1999/xlink}href", "")
            bundled_from = (node.get("data-bundled-from") or "").strip()
            eff_href = bundled_from or href
            origin = (node.get("data-origin") or "").strip().lower()
            if not origin:
                ph_src = (node.get("ph-source") or "").strip().lower()
                if ":" in ph_src and not ph_src.startswith(("http:", "https:")):
                    origin = ph_src.split(":", 1)[0]
            if not origin and eff_href and not eff_href.startswith("data:"):
                parts = [p.lower() for p in Path(eff_href).parts]
                for known in ("generated", "reused", "measured", "simulation", "photo", "cad", "original", "schematic"):
                    if known in parts:
                        origin = known
                        break
            basename = Path(eff_href).name if eff_href and not eff_href.startswith("data:") else (node.get("id") or "embedded")
            svg_images.append((basename, origin, eff_href))

        svg_counts = Counter(b for b, _, _ in svg_images)
        svg_names = set(svg_counts)
        if svg_images and not (all_plan_kinds & _IMAGE_CAPABLE_KINDS):
            flag("svg_image_undeclared", "figure", sorted(svg_names), "review")
        if any(origin == "generated" for _, origin, _ in svg_images) and "generated" not in all_plan_kinds:
            gen_names = sorted({b for b, o, _ in svg_images if o == "generated"})
            flag("undeclared_generated_image", "figure", gen_names, "block")
        seen_count: Counter[str] = Counter()
        for pid, fname in declared_files:
            seen_count[fname] += 1
            if fname not in svg_names:
                flag("plan_svg_asset_mismatch", pid, fname, "review")
            elif seen_count[fname] > svg_counts[fname]:
                flag(
                    "plan_svg_asset_mismatch",
                    pid,
                    f"{fname} (declared {seen_count[fname]}x, placed {svg_counts[fname]}x in SVG)",
                    "review",
                )

    if pdf_panels is not None:
        panel_ids = [row.get("id", "").strip() for row in rows]
        if panel_ids and all(re.fullmatch(r"[a-h]{1,4}", pid) for pid in panel_ids):
            plan_letters = sorted({ch for pid in panel_ids for ch in pid})
            if plan_letters != sorted(pdf_panels):
                flag("plan_panel_mismatch", "figure", {"plan": plan_letters, "pdf": sorted(pdf_panels)}, "review")
        elif pdf_panels:
            flag("plan_panel_mismatch", "figure", {"plan": panel_ids, "pdf": sorted(pdf_panels)}, "review")


def check_plan(path, final_pdf=None, profile=None, svg_path=None, pdf_panels=None):
    """Review declarations. Human verification remains independent of the file checks."""
    plan = json.loads(Path(path).read_text("utf-8-sig"))
    if plan.get("profile") not in PROFILES:
        raise ValueError("Set profile to one of "+", ".join(PROFILES))
    findings = []
    rows = plan.get("panels")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Provide at least one panel")
    seen = set()
    identities = {}

    def flag(code, panel, detail, severity="review"):
        findings.append(dict(code=code, panel=panel, detail=detail, severity=severity))

    def _valid_str(val):
        return isinstance(val, str) and val.strip().lower() not in {"", "todo", "?", "tbd", "unknown", "待核", "待补"}

    def missing(obj, fields, panel):
        absent = []
        for key in fields:
            keys = _FIELD_ALIASES.get(key, (key,))
            if not any(_valid_str(obj.get(ak)) for ak in keys):
                absent.append(key)
        if absent:
            flag("incomplete_record", panel, absent)

    missing(plan, ["claim", "reading_order", "focus"], "figure")
    if "revision" in plan and type(plan["revision"]) is not bool:
        raise ValueError("revision must be boolean")
    if plan.get("revision") is True:
        missing(plan, ["retained", "changed", "reason"], "figure")
    if profile and plan["profile"] != profile:
        flag("plan_profile_mismatch", "figure", plan["profile"], "block")
    for row in rows:
        panel = row.get("id")
        if not isinstance(panel, str) or not panel.strip() or panel in seen:
            raise ValueError("Supply unique, nonempty panel IDs")
        seen.add(panel)
        purpose = row.get("role")
        if purpose not in ("method", "object", "result", "concept"):
            raise ValueError("Invalid panel role")
        missing(row, ["claim", "visible"], panel)
        items = row.get("assets")
        if not isinstance(items, list) or not items:
            flag("no_visual", panel, "Choose an output, mechanism, physical view or formula.", "block")
            continue
        kinds = set()
        for item in items:
            raw_kind = item.get("kind")
            kind = KIND_TO_PLAN.get(raw_kind, raw_kind)
            if kind not in KINDS:
                raise ValueError(f"Unsupported kind in {panel}: {raw_kind}")
            missing(item, KINDS[kind], panel)
            kinds.add(kind)
            if item.get("object_id"):
                missing(item, ["object_id", "variant", "view", "anchor"], panel)
                identity = item["object_id"]
                sig = (item.get("variant"), item.get("anchor"))
                if identities.setdefault(identity, sig) != sig:
                    flag("identity_drift", panel, "Check model and invariant features across views.")
            verified = resolve_bool(item, "verified", "source_checked")
            rights = resolve_bool(item, "rights_checked", "reuse_checked")
            if kind in {"measurement", "photo", "cad", "architecture", "paper", "logo", "original"}:
                if verified is False:
                    flag("contradicted_source", panel, kind, "block")
                elif verified is not True and kind not in {"paper", "original"}:
                    flag("source_unverified", panel, kind)
            if kind in {"logo", "paper", "photo"} and rights is not True:
                flag("rights_unverified", panel, kind, "block" if rights is False else "review")
            if kind == "generated":
                if item.get("as_data") is not False or purpose == "result":
                    flag("generated_result", panel, "Use a real output. Place conceptual art separately.", "block")
                missing(item, ["search"], panel)
            if kind == "paper" and verified is not True:
                flag("paper_unverified", panel, "Match the primary panel, evidence class and caption.")
            if kind in ("simulation", "computed") and item.get("executed") is not True:
                flag("calculation_not_run", panel, "Recompute and preserve actual output.",
                     "block" if item.get("executed") is False else "review")
        if kinds == {"logo"}:
            flag("logo_only", panel, "Pair a verified mark with a method or object.", "block")
        if purpose == "object":
            missing(row, ["features", "view", "interfaces"], panel)
            if not kinds & {"photo", "cad", "paper", "generated", "measurement", "original"}:
                flag("physical_subject_missing", panel, "Source an identifiable view.", "block")
        if purpose == "method":
            missing(row, ["input", "output", "method"], panel)
            if not kinds & {"measurement", "computed", "simulation", "paper", "architecture", "formula", "original"}:
                flag("method_missing", panel, "Show the transformation, internal structure or equation.", "block")
            if "formula" in kinds and not kinds & {"measurement", "computed", "simulation", "paper", "architecture", "original"}:
                missing(row, ["fallback_reason"], panel)
        if purpose == "result" and not kinds & {"measurement", "computed", "simulation", "paper", "original"}:
            flag("result_unsupported", panel, "Supply measured, computed or published evidence.", "block")
        if "sota" in row and not isinstance(row["sota"], bool):
            raise ValueError("sota must be boolean")
        if row.get("sota"):
            missing(row, ["benchmark", "split", "metric", "direction", "comparator", "date", "benchmark_source"], panel)
            if not kinds & {"measurement", "paper", "computed", "simulation"}:
                flag("sota_unsupported", panel, "A schematic cannot establish a ranking.", "block")
    _cross_check_svg_and_panels(rows, svg_path, pdf_panels, flag)
    review = plan.get("inspection", {})
    for name in CHECKS:
        if review.get(name) is False:
            flag("manual_failure", "figure", name, "block")
        elif final_pdf and review.get(name) is not True:
            flag("inspection_open", "figure", name)
    if final_pdf:
        if plan.get("pdf_sha256") != digest(Path(final_pdf)):
            flag("inspection_stale", "figure", "Inspect and sign the exact PDF hash.", "block")
        missing(review, ["observation"], "figure")
    result = dict(profile=plan["profile"], plan_sha256=digest(Path(path)), panels=len(rows),
                  findings=findings, mode="final" if final_pdf else "planning",
                  scope="Declared evidence and human checks. No source retrieval or identity inference.")
    if "scores" in plan:
        weights, scores = CONFIG["weights"], plan["scores"]
        if set(scores) != set(weights) or any(type(x) not in (int, float) or not 0 <= x <= 5 for x in scores.values()):
            raise ValueError("Supply all rubric scores from 0 to 5")
        result["human_score_100"] = round(sum(w*scores[k]/5 for k, w in weights.items()), 1)
        if scores["scientific_accuracy"] < 3 or scores["manuscript_consistency"] < 3:
            flag("rubric_critical", "figure", "Resolve scientific or manuscript conflicts.", "block")
    result["status"] = decision(findings)
    return result


def audit(pdf, profile, width_mm=None, baseline=None, reference=None, plan=None, final=False, svg=None):
    if final and not plan:
        raise ValueError("--final requires --plan with inspection records")
    result = analyze(pdf, profile, width_mm, baseline, reference)
    if plan:
        checked = check_plan(plan, pdf if final else None, profile, svg_path=svg,
                             pdf_panels=result["metrics"].get("panels"))
        if final and json.loads(Path(plan).read_text("utf-8-sig")).get("revision") and not baseline:
            checked["findings"].append(dict(code="baseline_missing", panel="figure", severity="review",
                                             detail="Compare the earlier standalone figure or document its absence."))
            checked["status"] = decision(checked["findings"])
        result["plan"] = checked
        result["findings"].extend(checked["findings"])
        result["status"] = decision(result["findings"])
    result["final_inspection"] = final
    return result


def visual_args(parser, required=False):
    parser.add_argument("--profile", choices=sorted(PROFILES), default=None, required=required)
    parser.add_argument("--baseline", help="Earlier standalone figure PDF, normalized to the new print width")
    parser.add_argument("--reference", help="Local JSON from learn-style")
    parser.add_argument("--plan", help="Panel/asset declarations")
    if required:
        parser.add_argument("--svg", help="Optional editable SVG for asset/origin cross-checks against --plan")
        parser.add_argument("--final", action="store_true", help="Require completed human checks bound to this PDF")


def register(sub):
    learn_p = sub.add_parser("learn-style", help="Measure one local reference without copying the artwork")
    learn_p.add_argument("--input", required=True)
    learn_p.add_argument("--profile", choices=sorted(PROFILES), required=True)
    learn_p.add_argument("--note", action="append", help="Store a reading-order or visual-role observation")
    learn_p.add_argument("--output", required=True)
    learn_p.set_defaults(func_cb=learn)
    plan_p = sub.add_parser("check-plan", help="Check the declared panel strategy and sources before layout")
    plan_p.add_argument("--plan", required=True)
    plan_p.add_argument("--svg", help="Optional SVG to cross-check placed images against declarations")
    plan_p.add_argument("--output", required=True)
    plan_p.set_defaults(func_cb=lambda a: report(a.output, check_plan(a.plan, svg_path=a.svg)))
    review = sub.add_parser("visual-review", help="Audit prose, repeated cards, references and revision drift")
    review.add_argument("--pdf", required=True)
    review.add_argument("--width-mm", type=float)
    review.add_argument("--output", required=True)
    visual_args(review, required=True)
    review.set_defaults(func_cb=lambda a: report(a.output, audit(
        a.pdf, a.profile, a.width_mm, a.baseline, a.reference, a.plan, a.final, svg=a.svg)))
