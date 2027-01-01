"""Post-export utilities for draw.io fidelity repair, label visibility checks,
self-contained SVG bundling, PDF version compatibility, and label-hidden proofs.

All functions keep source files intact and work offline. Figo's bundled
diagrams.net renderer is used only when available; pure-Python SVG/PDF/XML
operations require only PyMuPDF, Pillow, and NumPy.
"""
from __future__ import annotations

import base64
import hashlib
import html
import math
import re
import urllib.parse
import zlib
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
from xml.etree import ElementTree as ET

import numpy as np
import pymupdf
from PIL import Image

SVG_NS = "http://www.w3.org/2000/svg"
_CJK_RE = re.compile(r"[\u3400-\u9fff\u3040-\u30ff\uac00-\ud7af]")
_ASSET_MIME: Dict[str, str] = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".svg": "image/svg+xml",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
}


def _fmt_num(val: float) -> str:
    s = f"{float(val):.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def _compact(text: str) -> str:
    return "".join(text.split())


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# 1. PDF Version Compatibility (LaTeX / XeTeX <= 1.5)
# ---------------------------------------------------------------------------
def pdf_version_of(pdf_path: Path) -> str:
    """Read the effective PDF version (max of %PDF-x.y header and catalog /Version)."""
    with Path(pdf_path).open("rb") as fh:
        head = fh.read(32)
    m = re.search(rb"%PDF-(\d+\.\d+)", head)
    header_ver = m.group(1).decode("ascii") if m else "unknown"
    effective = header_ver
    try:
        with pymupdf.open(pdf_path) as doc:
            cat = doc.pdf_catalog()
            if cat > 0:
                kind, val = doc.xref_get_key(cat, "Version")
                if kind == "name" and val.startswith("/"):
                    cand = val[1:].strip()
                    cand_pair = parse_pdf_version(cand)
                    if effective == "unknown" or cand_pair > parse_pdf_version(effective):
                        effective = f"{cand_pair[0]}.{cand_pair[1]}"
    except Exception:
        pass
    return effective


def parse_pdf_version(version: str) -> Tuple[int, int]:
    parts = str(version).strip().split(".")
    if len(parts) != 2 or not all(p.isdigit() for p in parts):
        raise ValueError(f"Invalid PDF version: {version!r}")
    return int(parts[0]), int(parts[1])


def save_pdf_compat(
    doc: pymupdf.Document,
    dst_pdf: Path,
    *,
    pdf_version: str = "1.5",
) -> str:
    """Save a PyMuPDF document with optional LaTeX-friendly PDF <= 1.5 header.

    Uses ``use_objstms=0`` so no PDF 1.5+ object/xref stream extensions violate
    older PDF consumers, clamps any higher catalog ``/Version`` entry, and
    rewrites the fixed-length ``%PDF-x.y`` header in-place (preserving exact
    byte offsets in the xref table).
    """
    dst_pdf = Path(dst_pdf)
    dst_pdf.parent.mkdir(parents=True, exist_ok=True)
    if pdf_version and pdf_version.lower() != "auto":
        major, minor = parse_pdf_version(pdf_version)
        target_str = f"{major}.{minor}"
        try:
            cat = doc.pdf_catalog()
            if cat > 0:
                kind, val = doc.xref_get_key(cat, "Version")
                if kind == "name" and val.startswith("/"):
                    try:
                        if parse_pdf_version(val[1:].strip()) > (major, minor):
                            doc.xref_set_key(cat, "Version", f"/{target_str}")
                    except ValueError:
                        pass
        except Exception:
            pass
        doc.save(dst_pdf, garbage=4, deflate=True, use_objstms=0)
        raw = dst_pdf.read_bytes()
        m = re.match(rb"%PDF-(\d+\.\d+)", raw[:16])
        if m:
            cur = m.group(1).decode("ascii")
            cur_pair = parse_pdf_version(cur)
            if cur_pair > (major, minor) and len(target_str) == len(cur):
                raw = b"%PDF-" + target_str.encode("ascii") + raw[5 + len(cur):]
                dst_pdf.write_bytes(raw)
        return pdf_version_of(dst_pdf)

    doc.save(dst_pdf, garbage=4, deflate=True)
    return pdf_version_of(dst_pdf)


# ---------------------------------------------------------------------------
# 2. Label-Hidden PDF Rendering (True Text-Only Redaction)
# ---------------------------------------------------------------------------
def render_pdf_without_text(pdf_path: Path, *, dpi: int = 300) -> Image.Image:
    """Render page 1 of a PDF with all text glyphs removed and all graphics/images intact."""
    with pymupdf.open(pdf_path) as doc:
        if len(doc) == 0:
            raise ValueError(f"Empty PDF: {pdf_path}")
        page = doc[0]
        page.add_redact_annot(page.rect, fill=False)
        page.apply_redactions(
            images=pymupdf.PDF_REDACT_IMAGE_NONE,
            graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
        )
        pix = page.get_pixmap(dpi=int(dpi), alpha=False)
        return Image.frombytes("RGB", [pix.width, pix.height], pix.samples)


# ---------------------------------------------------------------------------
# 3. Self-Contained Base64 SVG Bundling
# ---------------------------------------------------------------------------
_TAG_RE = re.compile(r"<([A-Za-z_][\w:.-]*)(\s[^<>]*?)(/?)>", re.S)
_STYLE_BLOCK_RE = re.compile(r"(<style\b[^>]*>)(.*?)(</style>)", re.S | re.I)
_STYLE_ATTR_RE = re.compile(r"""(\bstyle\s*=\s*)(["'])([^"']*)(\2)""")
_HREF_RE = re.compile(r"""((?:xlink:)?href\s*=\s*["'])([^"']+)(["'])""")
_CSS_URL_RE = re.compile(r"""(url\(\s*['"]?)([^'")]+)(['"]?\s*\))""")


def bundle_svg(src_svg: Path, dst_svg: Path) -> Dict[str, Any]:
    """Pack all local relative assets (images & fonts) referenced in an SVG as base64 data URIs.

    Only rewrites XML tag ``href``/``xlink:href`` attributes, ``<style>`` blocks, and
    ``style="..."`` attributes (never literal ``<text>`` content). Preserves
    ``data-bundled-from`` on bundled ``<image>`` tags, guards against path traversal,
    never overwrites ``src_svg``, validates XML well-formedness, and verifies decoded SHA-256.
    """
    src_svg = Path(src_svg).resolve()
    dst_svg = Path(dst_svg).resolve()
    if not src_svg.is_file():
        raise FileNotFoundError(f"Source SVG not found: {src_svg}")
    if src_svg == dst_svg or (dst_svg.exists() and src_svg.samefile(dst_svg)):
        raise ValueError("Destination standalone SVG must differ from source SVG")

    base_dir = src_svg.parent
    contents = src_svg.read_text(encoding="utf-8")
    embedded: List[Dict[str, Any]] = []

    def _encode_ref(prefix: str, ref: str, suffix: str) -> Tuple[str, Optional[str]]:
        clean = ref.strip()
        if not clean or clean.startswith(("#", "data:", "http://", "https://")):
            return prefix + ref + suffix, None
        if ":" in clean or clean.startswith(("/", "\\")):
            raise ValueError(f"Refusing non-local asset reference: {clean!r}")
        asset_path = (base_dir / clean).resolve()
        if not asset_path.is_relative_to(base_dir):
            raise ValueError(f"Refusing asset outside SVG directory: {clean!r}")
        if not asset_path.is_file():
            raise FileNotFoundError(f"Referenced local asset missing: {asset_path}")
        ext = asset_path.suffix.lower()
        mime = _ASSET_MIME.get(ext)
        if not mime:
            raise ValueError(f"Unsupported asset extension for bundling: {ext!r} ({clean})")
        raw = asset_path.read_bytes()
        sha = _sha256_bytes(raw)
        b64 = base64.b64encode(raw).decode("ascii")
        embedded.append(
            {
                "href": clean,
                "mime": mime,
                "bytes": len(raw),
                "sha256": sha,
            }
        )
        return f"{prefix}data:{mime};base64,{b64}{suffix}", clean

    def _rewrite_style_urls(css_text: str) -> str:
        return _CSS_URL_RE.sub(lambda m: _encode_ref(m.group(1), m.group(2), m.group(3))[0], css_text)

    def _rewrite_tag(m: re.Match[str]) -> str:
        tag_name, attrs, self_close = m.group(1), m.group(2), m.group(3)
        orig_refs: List[str] = []

        def _href_sub(hm: re.Match[str]) -> str:
            rep, clean = _encode_ref(hm.group(1), hm.group(2), hm.group(3))
            if clean:
                orig_refs.append(clean)
            return rep

        new_attrs = _HREF_RE.sub(_href_sub, attrs)
        new_attrs = _STYLE_ATTR_RE.sub(
            lambda sm: sm.group(1) + sm.group(2) + _rewrite_style_urls(sm.group(3)) + sm.group(4),
            new_attrs,
        )
        if tag_name.split(":")[-1] == "image" and orig_refs and "data-bundled-from=" not in new_attrs:
            new_attrs += f' data-bundled-from="{html.escape(orig_refs[0], quote=True)}"'
        return f"<{tag_name}{new_attrs}{self_close}>"

    packed = _STYLE_BLOCK_RE.sub(
        lambda m: m.group(1) + _rewrite_style_urls(m.group(2)) + m.group(3),
        contents,
    )
    packed = _TAG_RE.sub(_rewrite_tag, packed)

    # Verify XML well-formedness & zero remaining relative local image/font links
    root = ET.fromstring(packed)
    remaining_local: List[str] = []
    for node in root.iter():
        if node.tag.split("}")[-1] == "image":
            hv = node.get("href") or node.get("{http://www.w3.org/1999/xlink}href", "")
            if hv and not hv.startswith("data:"):
                remaining_local.append(hv)
    if remaining_local:
        raise RuntimeError(f"Unresolved image references after bundling: {remaining_local}")

    # Byte-level integrity verification on all encoded payloads
    found_uris = re.findall(r"data:([a-z0-9.+-]+/[a-z0-9.+-]+);base64,([A-Za-z0-9+/=]+)", packed)
    decoded_pairs = [(mime, _sha256_bytes(base64.b64decode(payload, validate=True))) for mime, payload in found_uris]
    expected_pairs = [(item["mime"], item["sha256"]) for item in embedded]
    # All newly embedded pairs must appear verbatim in the output (pre-existing data URIs are preserved too)
    if len(expected_pairs) > len(decoded_pairs) or any(pair not in decoded_pairs for pair in expected_pairs):
        raise RuntimeError("Base64 verification mismatch after SVG bundling")

    dst_svg.parent.mkdir(parents=True, exist_ok=True)
    dst_bytes = packed.encode("utf-8")
    dst_svg.write_bytes(dst_bytes)

    n_images = sum(1 for item in embedded if item["mime"].startswith("image/"))
    n_fonts = sum(1 for item in embedded if item["mime"].startswith("font/"))
    return {
        "source_svg": str(src_svg),
        "standalone_svg": str(dst_svg),
        "standalone_sha256": _sha256_bytes(dst_bytes),
        "standalone_bytes": len(dst_bytes),
        "embedded_total": len(embedded),
        "embedded_images": n_images,
        "embedded_fonts": n_fonts,
        "assets": embedded,
    }


# ---------------------------------------------------------------------------
# 4. draw.io Post-Processing & Fidelity Repair
# ---------------------------------------------------------------------------
def _parse_svg_len(raw: str, base_fs: float) -> float:
    s = raw.strip().lower()
    if not s:
        return 0.0
    try:
        if s.endswith("em"):
            return float(s[:-2]) * base_fs
        if s.endswith("%"):
            return float(s[:-1]) * 0.01 * base_fs
        if s.endswith("px"):
            return float(s[:-2])
        return float(s)
    except ValueError:
        return 0.0


def _svg_text_to_html(label: ET.Element) -> str:
    """Convert an SVG <text> element with <tspan> math sub/sup/italic/bold/lines to diagrams.net HTML."""
    def _part(txt: Optional[str]) -> str:
        return html.escape(txt or "").replace("  ", " ")

    base_fs = _parse_svg_len(label.get("font-size", "20"), 20.0) or 20.0
    prev_dy = 0.0
    out = _part(label.text)
    seen_span = bool((label.text or "").strip())
    for child in label:
        if child.tag.split("}")[-1] != "tspan":
            continue
        delta_dy = _parse_svg_len(child.get("dy", "0"), base_fs)
        is_newline = (
            seen_span
            and child.get("x") is not None
            and delta_dy >= 0.65 * base_fs
        )
        if is_newline:
            out += "<br/>"
            prev_dy = 0.0
        else:
            prev_dy += delta_dy
        bshift = (child.get("baseline-shift") or "").strip().lower()
        seg = _part(child.text)
        if seg:
            if child.get("font-style") == "italic":
                seg = f"<i>{seg}</i>"
            if child.get("font-weight") == "bold":
                seg = f"<b>{seg}</b>"
            if bshift == "sub" or (not bshift and prev_dy > 1.0):
                seg = f"<sub>{seg}</sub>"
            elif bshift == "super" or (not bshift and prev_dy < -1.0):
                seg = f"<sup>{seg}</sup>"
            seen_span = True
        out += seg + _part(child.tail)
    return out


def _inflate_drawio_root(root_el: ET.Element) -> Optional[ET.Element]:
    """Return mxGraph <root>, transparently inflating a compressed diagrams.net <diagram> if present."""
    graph_root = root_el.find(".//root")
    if graph_root is not None:
        return graph_root
    diag = root_el.find(".//diagram")
    if diag is None or not (diag.text or "").strip():
        return None
    payload = "".join(diag.text.split())
    try:
        raw = base64.b64decode(payload)
        try:
            inflated = zlib.decompress(raw, -15)
        except zlib.error:
            inflated = zlib.decompress(raw)
        xml_str = urllib.parse.unquote(inflated.decode("utf-8"))
        model = ET.fromstring(xml_str)
    except Exception:
        return None
    diag.text = None
    diag.append(model)
    return model.find(".//root")


def _style_dict(style: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for part in style.split(";"):
        part = part.strip()
        if not part:
            continue
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
        else:
            out[part] = ""
    return out


def _is_occluding_shape(cell: ET.Element) -> bool:
    """True when a draw.io cell paints an opaque shape or image that can cover earlier text."""
    cid = cell.get("id", "")
    if cid in ("0", "1", "paper-extent") or cell.get("edge") == "1":
        return False
    st = cell.get("style", "")
    if st.startswith("text;"):
        return False
    kv = _style_dict(st)
    # Invisible group / wrapper containers do not paint pixels
    if "group" in kv and "fillColor" not in kv and "image" not in kv:
        return False
    if kv.get("opacity") in ("0", "0.0") or kv.get("fillOpacity") in ("0", "0.0"):
        return False
    if "image" in kv:
        return True
    fill_col = kv.get("fillColor", "")
    if fill_col.lower() == "none":
        return False
    if kv.get("container") == "1" and not fill_col:
        return False
    return bool(fill_col) or ("ellipse" in kv) or ("rounded" in kv) or ("rhombus" in kv)


def _pick_drawio_font(svg_font_family: str, plain_text: str) -> str:
    """Map SVG font stacks (including PH Termes) to crisp native draw.io system fonts."""
    if _CJK_RE.search(plain_text):
        if "SimHei" in svg_font_family:
            return "SimHei"
        if "Microsoft YaHei" in svg_font_family:
            return "Microsoft YaHei"
        if "SimSun" in svg_font_family:
            return "SimSun"
        return "SimSun"
    if "Arial" in svg_font_family:
        return "Arial"
    if "Helvetica" in svg_font_family:
        return "Helvetica"
    return "Times New Roman"


def _set_style_kv(style: str, key: str, value: str) -> str:
    pattern = re.compile(rf"(^|;){re.escape(key)}=[^;]*")
    if pattern.search(style):
        return pattern.sub(rf"\g<1>{key}={value}", style)
    if style and not style.endswith(";"):
        style += ";"
    return f"{style}{key}={value};"


def _svg_canvas_dims(svg_root: ET.Element) -> Tuple[float, float]:
    vb = svg_root.get("viewBox")
    if vb:
        parts = [float(x) for x in re.split(r"[\s,]+", vb.strip()) if x]
        if len(parts) == 4 and parts[2] > 0 and parts[3] > 0:
            return parts[2], parts[3]
    w = float(svg_root.get("width", "1300").removesuffix("px"))
    h = float(svg_root.get("height", "800").removesuffix("px"))
    return w, h


def repair_drawio(
    svg_path: Path,
    drawio_path: Path,
    dst_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Repair Figo-exported diagrams.net (.drawio) files for editing and visual fidelity.

    Repairs applied:
      1. Insert locked white ``paper-extent`` backdrop matching the SVG canvas bounds.
      2. Convert SVG ``<tspan>`` math subscripts/superscripts/italic/bold to draw.io HTML
         (``html=1``) and map ``PH Termes`` / CJK stacks to clean native fonts.
      3. Expand base64 inline SVG viewBox/geometry padding to prevent clipped strokes
         and arrowheads.
    """
    svg_path = Path(svg_path).resolve()
    drawio_path = Path(drawio_path).resolve()
    target = Path(dst_path).resolve() if dst_path is not None else drawio_path
    if not svg_path.is_file():
        raise FileNotFoundError(f"SVG not found: {svg_path}")
    if not drawio_path.is_file():
        raise FileNotFoundError(f"draw.io file not found: {drawio_path}")

    svg_root = ET.parse(svg_path).getroot()
    svg_w, svg_h = _svg_canvas_dims(svg_root)
    tree = ET.parse(drawio_path)
    root_el = tree.getroot()
    graph_root = _inflate_drawio_root(root_el)
    if graph_root is None:
        return {
            "repaired": False,
            "reason": "No <root> element found in draw.io file",
            "drawio_path": str(target),
        }

    # 1. White printable paper-extent backdrop
    backdrop_added = False
    if graph_root.find("mxCell[@id='paper-extent']") is None:
        sheet = ET.Element(
            "mxCell",
            id="paper-extent",
            style="rounded=0;fillColor=#ffffff;strokeColor=none;locked=1;connectable=0;movable=0;resizable=0;pointerEvents=0;",
            vertex="1",
            parent="1",
        )
        ET.SubElement(
            sheet,
            "mxGeometry",
            {"width": _fmt_num(svg_w), "height": _fmt_num(svg_h), "as": "geometry"},
        )
        insert_idx = min(2, len(graph_root))
        graph_root.insert(insert_idx, sheet)
        backdrop_added = True

    # 2. Pair SVG <text> with draw.io text mxCells for rich HTML & native font mapping
    svg_texts = [el for el in svg_root.iter() if el.tag.split("}")[-1] == "text" and "".join(el.itertext()).strip()]
    draw_texts = [
        cell
        for cell in root_el.iter("mxCell")
        if cell.get("style", "").startswith("text;")
    ]

    pairs: List[Tuple[ET.Element, ET.Element]] = []
    match_mode = "positional"
    if len(svg_texts) == len(draw_texts) and all(
        len(v) > 0 or _compact("".join(v.itertext())) == _compact(t.get("value", ""))
        for v, t in zip(svg_texts, draw_texts)
    ):
        pairs = list(zip(svg_texts, draw_texts))
    else:
        match_mode = "by_text"
        by_key: Dict[str, List[ET.Element]] = {}
        for t in draw_texts:
            plain = html.unescape(re.sub(r"<[^>]+>", "", t.get("value", "")))
            by_key.setdefault(_compact(plain), []).append(t)
        used_ids: set[int] = set()
        for v in svg_texts:
            key = _compact("".join(v.itertext()))
            cands = [c for c in by_key.get(key, []) if id(c) not in used_ids]
            if cands:
                pairs.append((v, cands[0]))
                used_ids.add(id(cands[0]))

    rich_math_fixed = 0
    fonts_mapped = 0
    rotations_restored = 0
    for v, t in pairs:
        plain = "".join(v.itertext())
        ft = v.get("font-family", "")
        font = _pick_drawio_font(ft, plain)
        st = _set_style_kv(t.get("style", ""), "fontFamily", font)
        fonts_mapped += 1
        has_tspans = any(child.tag.split("}")[-1] == "tspan" for child in v)
        if has_tspans:
            rendered_html = _svg_text_to_html(v)
            t.set("value", rendered_html)
            st = _set_style_kv(st, "html", "1")
            if any(tag in rendered_html for tag in ("<sub>", "<sup>", "<i>", "<b>", "<br/>")):
                rich_math_fixed += 1
        else:
            t.set("value", plain)
            st = _set_style_kv(st, "html", "0")
        rot_m = re.search(r"rotate\(\s*([-+0-9.]+)", v.get("transform", ""))
        if rot_m:
            svg_ang = float(rot_m.group(1))
            if abs(math.remainder(svg_ang, 360.0)) > 0.05:
                cur_m = re.search(r"(?:^|;)rotation=([-+0-9.]+)", st)
                cur_ang = float(cur_m.group(1)) if cur_m else 0.0
                if not math.isclose(math.remainder(cur_ang - svg_ang, 360.0), 0.0, abs_tol=0.05):
                    st = _set_style_kv(st, "rotation", _fmt_num(svg_ang))
                    geo = t.find("mxGeometry")
                    if (
                        geo is not None
                        and abs(math.remainder(cur_ang, 360.0)) < 0.05
                        and abs(abs(svg_ang) % 180.0 - 90.0) <= 5.0
                    ):
                        gx = float(geo.get("x", "0"))
                        gy = float(geo.get("y", "0"))
                        gw = float(geo.get("width", "0"))
                        gh = float(geo.get("height", "0"))
                        if gw > 0 and gh > 0:
                            cx, cy = gx + gw / 2.0, gy + gh / 2.0
                            geo.set("x", _fmt_num(cx - gh / 2.0))
                            geo.set("y", _fmt_num(cy - gw / 2.0))
                            geo.set("width", _fmt_num(gh))
                            geo.set("height", _fmt_num(gw))
                    rotations_restored += 1
        t.set("style", st)

    # 3. Promote text cells that would be occluded by later opaque filled/image shapes.
    # In SVG, layer-text is always painted last; in draw.io, earlier text cells (whether nested
    # inside a background group or top-level) paint underneath later shapes unless moved to end.
    all_cells = list(graph_root.findall("mxCell"))
    by_id = {c.get("id"): c for c in all_cells if c.get("id")}
    order_idx = {id(c): idx for idx, c in enumerate(all_cells)}

    def _paint_key(cell: ET.Element) -> Tuple[int, int]:
        cid = cell.get("id")
        anc_id = cid
        seen_anc: set[str] = set()
        while anc_id in by_id and by_id[anc_id].get("parent") not in ("0", "1", None) and anc_id not in seen_anc:
            seen_anc.add(anc_id)
            anc_id = by_id[anc_id].get("parent")
        anc_cell = by_id.get(anc_id, cell)
        return (order_idx.get(id(anc_cell), -1), order_idx.get(id(cell), -1))

    occluders: List[Tuple[Tuple[int, int], float, float, float, float]] = []
    for cell in all_cells:
        if not _is_occluding_shape(cell):
            continue
        sx, sy, sw, sh = _cell_abs_bounds(cell, by_id)
        if sw > 0 and sh > 0:
            occluders.append((_paint_key(cell), sx, sy, sx + sw, sy + sh))

    promoted_texts = 0
    for cell in list(draw_texts):
        t_key = _paint_key(cell)
        ax, ay, aw, ah = _cell_abs_bounds(cell, by_id)
        if aw <= 0 or ah <= 0:
            continue
        ax1, ay1 = ax + aw, ay + ah
        occluded = any(
            s_key > t_key and min(ax1, sx1) > max(ax, sx0) and min(ay1, sy1) > max(ay, sy0)
            for s_key, sx0, sy0, sx1, sy1 in occluders
        )
        if occluded:
            geo = cell.find("mxGeometry")
            if geo is not None:
                if cell.get("parent") not in ("0", "1"):
                    gw = float(geo.get("width", "0"))
                    gh = float(geo.get("height", "0"))
                    geo.set("x", _fmt_num(ax + (aw - gw) / 2.0))
                    geo.set("y", _fmt_num(ay + (ah - gh) / 2.0))
                    cell.set("parent", "1")
                # Move cell to the end of <root> so it paints above all shapes
                graph_root.remove(cell)
                graph_root.append(cell)
                promoted_texts += 1

    # 4. Pad embedded base64 SVG stroke/marker viewBoxes so arrowheads & caps aren't clipped
    padded_svgs = 0
    marker_tag = "image/svg+xml,"
    for cell in root_el.iter("mxCell"):
        st = cell.get("style", "")
        if marker_tag not in st or len(st) > 500_000:
            continue
        pre, raw = st.split(marker_tag, 1)
        enc, sep, tail = raw.partition(";")
        try:
            code = base64.b64decode(enc).decode("utf-8")
        except Exception:
            continue
        if "<image " in code or 'data-padded="1"' in code:
            continue
        m = re.search(r'viewBox="([^"]+)"\s+width="([^"]+)"\s+height="([^"]+)"', code)
        if not m:
            continue
        vb_nums = m.group(1).split()
        if len(vb_nums) != 4:
            continue
        x, y, w, h = map(float, vb_nums)
        geo = cell.find("mxGeometry")
        if geo is None:
            continue
        gw = float(geo.get("width", "0"))
        gh = float(geo.get("height", "0"))
        if abs(w - gw) > 1.0 or abs(h - gh) > 1.0:
            continue
        widths = [float(num) for num in re.findall(r'stroke-width="([.0-9]+)"', code)] + [1.0]
        has_marker = ("marker-end" in code) or ("marker-start" in code)
        pad = math.ceil(max(max(widths) * 0.5 + 1.0, 17.0 if has_marker else 0.0))
        a = min(max(0.0, x), pad)
        b = min(max(0.0, y), pad)
        c = min(max(0.0, svg_w - x - w), pad)
        d = min(max(0.0, svg_h - y - h), pad)
        if max(a, b, c, d) <= 0.0:
            continue
        new_hdr = (
            f'data-padded="1" viewBox="{_fmt_num(x - a)} {_fmt_num(y - b)} {_fmt_num(w + a + c)} {_fmt_num(h + b + d)}" '
            f'width="{_fmt_num(w + a + c)}" height="{_fmt_num(h + b + d)}"'
        )
        code = code[: m.start()] + new_hdr + code[m.end() :]
        for k, delta in (("x", -a), ("y", -b), ("width", a + c), ("height", b + d)):
            geo.set(k, _fmt_num(float(geo.get(k, "0")) + delta))
        new_enc = base64.b64encode(code.encode("utf-8")).decode("ascii")
        cell.set("style", pre + marker_tag + new_enc + sep + tail)
        padded_svgs += 1

    target.parent.mkdir(parents=True, exist_ok=True)
    tree.write(target, encoding="utf-8", xml_declaration=False)
    return {
        "repaired": True,
        "drawio_path": str(target),
        "canvas_size": [svg_w, svg_h],
        "backdrop_added": backdrop_added,
        "text_match_mode": match_mode,
        "svg_texts": len(svg_texts),
        "drawio_texts": len(draw_texts),
        "matched_texts": len(pairs),
        "fonts_mapped": fonts_mapped,
        "rich_math_fixed": rich_math_fixed,
        "rotations_restored": rotations_restored,
        "promoted_occluded_texts": promoted_texts,
        "padded_svg_elements": padded_svgs,
    }


# ---------------------------------------------------------------------------
# 5. Rendered draw.io Label Visibility Audit
# ---------------------------------------------------------------------------
def _cell_abs_bounds(cell: ET.Element, by_id: Dict[str, ET.Element]) -> Tuple[float, float, float, float]:
    """Compute absolute canvas (x, y, w, h) for a draw.io mxCell, expanding for rotation."""
    geo = cell.find("mxGeometry")
    if geo is None:
        return 0.0, 0.0, 0.0, 0.0
    x = float(geo.get("x", "0"))
    y = float(geo.get("y", "0"))
    w = float(geo.get("width", "0"))
    h = float(geo.get("height", "0"))
    parent_id = cell.get("parent")
    seen: set[str] = set()
    while parent_id and parent_id in by_id and parent_id not in ("0", "1") and parent_id not in seen:
        seen.add(parent_id)
        pg = by_id[parent_id].find("mxGeometry")
        if pg is not None:
            x += float(pg.get("x", "0"))
            y += float(pg.get("y", "0"))
        parent_id = by_id[parent_id].get("parent")

    style = cell.get("style", "")
    rot_m = re.search(r"(?:^|;)rotation=([-+0-9.]+)", style)
    if rot_m and w > 0 and h > 0:
        ang = math.radians(float(rot_m.group(1)))
        ca, sa = abs(math.cos(ang)), abs(math.sin(ang))
        cx, cy = x + w / 2.0, y + h / 2.0
        rw = w * ca + h * sa
        rh = w * sa + h * ca
        x, y, w, h = cx - rw / 2.0, cy - rh / 2.0, rw, rh
    return x, y, w, h


def _png_bytes_to_rgb(buf: bytes) -> np.ndarray:
    pix = pymupdf.Pixmap(buf)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    return arr[:, :, :3].astype(np.int16)


def check_drawio_visibility(
    drawio_path: Path,
    canvas_size: Optional[Tuple[float, float]] = None,
    *,
    svg_path: Optional[Path] = None,
    reference_png: Optional[Path] = None,
    out_png: Optional[Path] = None,
    render_fn: Optional[Callable[[str, Tuple[float, float]], bytes]] = None,
    min_visible_pixels: int = 8,
    pixel_diff_threshold: int = 26,
) -> Dict[str, Any]:
    """Verify every text label in a .drawio visibly renders ink at its own position.

    Renders the draw.io twice (full vs label-cleared) via Figo's bundled diagrams.net
    renderer (or ``render_fn`` in tests) and measures changed pixels inside each text
    cell's absolute bounding box. Returns ``status='NOT_RUN'`` cleanly when no renderer
    is available.
    """
    drawio_path = Path(drawio_path).resolve()
    if not drawio_path.is_file():
        raise FileNotFoundError(f"draw.io file not found: {drawio_path}")

    xml_text = drawio_path.read_text(encoding="utf-8")
    graph = ET.fromstring(xml_text)
    inflated = graph.find(".//root") is None
    graph_root = _inflate_drawio_root(graph)
    if graph_root is None:
        return {
            "status": "REVIEW",
            "reason": "No readable mxGraph <root> element in draw.io file",
            "drawio_path": str(drawio_path),
            "cells": 0,
            "labels_checked": 0,
            "empty_labels": [],
            "residual_regions": [],
            "labels": [],
        }
    if inflated:
        xml_text = ET.tostring(graph, encoding="unicode")
    total_cells = len(graph.findall(".//mxCell"))

    if canvas_size is None:
        if svg_path and Path(svg_path).is_file():
            canvas_size = _svg_canvas_dims(ET.parse(svg_path).getroot())
        else:
            paper = graph.find(".//mxCell[@id='paper-extent']/mxGeometry")
            if paper is not None:
                canvas_size = (float(paper.get("width", "1300")), float(paper.get("height", "800")))
            else:
                model = graph.find(".//mxGraphModel")
                w = float(model.get("pageWidth", "1300")) if model is not None else 1300.0
                h = float(model.get("pageHeight", "800")) if model is not None else 800.0
                canvas_size = (w, h)

    by_id = {el.get("id"): el for el in graph.findall(".//mxCell") if el.get("id")}
    boxes: List[Tuple[str, str, float, float, float, float]] = []
    for el in graph.findall(".//mxCell"):
        if not el.get("style", "").startswith("text;"):
            continue
        plain = html.unescape(re.sub(r"<[^>]+>", "", el.get("value", "")))
        if not plain.strip():
            continue
        x, y, w, h = _cell_abs_bounds(el, by_id)
        boxes.append((el.get("id", ""), plain.strip(), x, y, w, h))
        el.set("value", "")
    bare_xml = ET.tostring(graph, encoding="unicode")

    residual_regions: List[Any] = []
    if render_fn is not None:
        full_png = render_fn(xml_text, canvas_size)
        bare_png = render_fn(bare_xml, canvas_size)
    else:
        try:
            from figo.canvas.regions import differences
            from figo.canvas.render import open_renderer
            from figo.vector.drawio.engine import render as figo_drawio_render
        except ImportError:
            return {
                "status": "NOT_RUN",
                "reason": "Figo diagrams.net renderer unavailable",
                "drawio_path": str(drawio_path),
                "labels_found": len(boxes),
                "cells": len(graph.findall(".//mxCell")),
            }

        with open_renderer() as renderer:
            full_png, _ = figo_drawio_render(renderer, xml_text, canvas_size)
            bare_png, _ = figo_drawio_render(renderer, bare_xml, canvas_size)
        if reference_png and Path(reference_png).is_file():
            orig_bytes = Path(reference_png).read_bytes()
            residual_regions = [
                {"bbox": d.canvas.to_list(), "kind": d.kind}
                for d in differences(orig_bytes, full_png, canvas_size)
            ]

    if out_png is not None:
        out_p = Path(out_png)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_bytes(full_png)

    full_rgb = _png_bytes_to_rgb(full_png)
    bare_rgb = _png_bytes_to_rgb(bare_png)
    if full_rgb.shape != bare_rgb.shape:
        raise RuntimeError(f"Rendered shape mismatch: {full_rgb.shape} vs {bare_rgb.shape}")

    delta = np.max(np.abs(full_rgb - bare_rgb), axis=2)
    rx = delta.shape[1] / max(1e-6, canvas_size[0])
    ry = delta.shape[0] / max(1e-6, canvas_size[1])

    labels: List[Dict[str, Any]] = []
    empty_labels: List[str] = []
    for cid, text, x, y, w, h in boxes:
        y0 = max(0, round(ry * y) - 2)
        y1 = min(delta.shape[0], round(ry * (y + h)) + 2)
        x0 = max(0, round(rx * x) - 2)
        x1 = min(delta.shape[1], round(rx * (x + w)) + 2)
        patch = delta[y0:y1, x0:x1]
        ink = int((patch > pixel_diff_threshold).sum()) if patch.size else 0
        labels.append(
            {
                "id": cid,
                "label": text,
                "visible_pixels": ink,
                "bounds": [round(x, 2), round(y, 2), round(w, 2), round(h, 2)],
            }
        )
        if ink < min_visible_pixels:
            empty_labels.append(text)

    structural_issues: List[Dict[str, Any]] = []
    if svg_path and Path(svg_path).is_file():
        try:
            import review_figures as _rf

            _rf.check_drawio(
                Path(svg_path),
                drawio_path,
                lambda sev, code, det: structural_issues.append(
                    {"severity": sev, "code": code, "detail": det}
                ),
            )
        except Exception as exc:
            structural_issues.append(
                {"severity": "review", "code": "drawio_check_error", "detail": str(exc)}
            )

    status = (
        "CHECKS_CLEAR"
        if (not empty_labels and not residual_regions and not structural_issues)
        else "REVIEW"
    )
    return {
        "status": status,
        "drawio_path": str(drawio_path),
        "bounds": [round(canvas_size[0], 2), round(canvas_size[1], 2)],
        "cells": total_cells,
        "labels_checked": len(labels),
        "empty_labels": empty_labels,
        "residual_regions": residual_regions,
        "structural_issues": structural_issues,
        "labels": labels,
    }
