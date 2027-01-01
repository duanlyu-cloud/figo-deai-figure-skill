"""Offline checks for scientific figure reviews. No input files are modified."""
from __future__ import annotations

import hashlib
import html
import json
import math
from pathlib import Path
import re
import unicodedata
from xml.etree import ElementTree as ET

import pymupdf
from PIL import Image, UnidentifiedImageError

SKILL_VERSION = "1.3"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compact(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text))


# Shared evidence schema vocabulary bridging plan.json (visual_review) and crops.json (review_figures).
MANIFEST_KINDS = frozenset({
    "original", "generated", "measured", "measurement", "simulation", "computed",
    "schematic", "architecture", "geometry", "reused", "paper", "photo", "cad", "logo",
})
KIND_TO_PLAN = {
    "measured": "measurement",
    "reused": "paper",
    "schematic": "architecture",
}


def resolve_bool(item, *keys):
    """Strict JSON boolean lookup across synonymous keys. Explicit False always wins."""
    vals = [item.get(k) for k in keys if k in item]
    if any(v is False for v in vals):
        return False
    if any(v is True for v in vals):
        return True
    return None


EQ_NUMBER = re.compile(r"(?m)^[ \t]*\((\d+[a-z]?)\)[ \t]*$")
_EQ_LINE = re.compile(r"(?m)^(?P<prefix>.*?)\((?P<num>\d+[a-z]?)\)[ \t]*$")
_EQ_REF_PREFIX = re.compile(
    r"(?:式|图|表|第|参见|见|与|和|及|至|到|等|Eq(?:uation)?s?\.?|Fig(?:ure)?\.?|Table|Refs?\.?|"
    r"et\s+al\.?|\b(?:and|or|to|through|see|in|of|by|step|item|case)\b|\)\s*[,;、])$",
    re.I,
)
_INLINE_EQ_CUE = re.compile(r"[=≤≥≈≠∑∫→←↔∧∨±×÷∂∇\^_\}\]]")
EQ_REF = re.compile(
    r"(?:式|Eq(?:uation)?s?\.?)\((\d+[a-z]?)\)(?:(?:[-–—~至到]|to|through)(?:式|Eq(?:uation)?s?\.?)?\((\d+[a-z]?)\))?",
    re.I,
)
PANEL = re.compile(r"(?:^|[;:。.,、，]|(?:图|Fig\.?|Figure)\d+)(?:\(([a-z])\)|\[([a-z])\])")
_NATURE_LINE_PANEL = re.compile(r"^[ \t]*([a-h])(?:[ \t]*$|[ \t]{2,}\S|[ \t]+[A-Z\u3400-\u9fff])")
_NATURE_CAP_PANEL = re.compile(
    r"(?:^|(?:(?<!\b[A-Za-z])[.;]|\|)[ \t]+|[。；][ \t]*)([a-h])[,.：，:](?=[ \t]|[\u3400-\u9fff]|$)"
)


def _panel_letters(text):
    return [m[1] or m[2] for m in PANEL.finditer(text)]


def extract_figure_panels(raw):
    """Extract subpanel letters from single-figure PDF text (supports (a), [a], and Nature-style a)."""
    found = {ch for line in raw.splitlines() for ch in _panel_letters(compact(line))}
    if found:
        return sorted(found)
    # Fallback for Nature-style standalone panel letters (requires sequential a, b...)
    nature = set()
    for line in raw.splitlines():
        norm = unicodedata.normalize("NFKC", line)
        m = _NATURE_LINE_PANEL.match(norm)
        if m:
            nature.add(m.group(1))
    if len(nature) >= 2 and "a" in nature and "b" in nature:
        return sorted(nature)
    return []


def extract_caption_panels(raw_caption, compact_caption):
    """Extract expected subpanel letters from a figure caption."""
    found = set(_panel_letters(compact_caption))
    if found:
        return sorted(found)
    norm = unicodedata.normalize("NFKC", raw_caption)
    nature = {m.group(1) for m in _NATURE_CAP_PANEL.finditer(norm)}
    if len(nature) >= 2 and "a" in nature and "b" in nature:
        return sorted(nature)
    return []


def _find_eq_numbers(text):
    """Match standalone equation numbers and right-aligned inline equation numbers."""
    hits = []
    for m in _EQ_LINE.finditer(text):
        num = m.group("num")
        prefix = m.group("prefix")
        if not prefix.strip():
            hits.append((num, m.start(), m.end()))
            continue
        # Reject 4-digit publication years (e.g. "Smith et al. (2024)")
        if num.isdigit() and 1900 <= int(num) <= 2099:
            continue
        # Inline equation number must be preceded by whitespace, not a citation/ref prefix,
        # and have either wide spacing (>=2 spaces / tab) or mathematical notation on the line.
        if prefix[-1] not in " \t":
            continue
        stripped = prefix.rstrip()
        if _EQ_REF_PREFIX.search(stripped):
            continue
        has_wide_gap = bool(re.search(r"(?:[ \t]{2,}|\t)$", prefix))
        if has_wide_gap or _INLINE_EQ_CUE.search(stripped):
            hits.append((num, m.start(), m.end()))
    return hits


def resolve_equations(pages, anchors):
    """Look for a unique equation number followed by distinctive manuscript text."""
    candidates = []
    for page, raw in enumerate(pages, 1):
        text = unicodedata.normalize("NFKC", raw)
        matches = _find_eq_numbers(text)
        for i, (num, _start, end_pos) in enumerate(matches):
            next_start = matches[i + 1][1] if i + 1 < len(matches) else len(text)
            candidates.append((num, page, compact(text[end_pos:next_start])[:160]))
    result = {}
    for key, phrase in anchors.items():
        if len(compact(phrase)) < 4:
            raise ValueError(f"Use a distinctive text anchor for {key}")
        hits = [{"number": number, "page": page} for number, page, tail in candidates
                if compact(phrase) in tail]
        result[key] = hits
    return result


def image_stats(page, width_mm=None):
    """Use the printed lengths of both image axes, including rotations."""
    scale = width_mm * 72 / (25.4 * page.rect.width) if width_mm else 1
    rows = []
    for index, info in enumerate(page.get_image_info(), 1):
        a, b, c, d, _, _ = info["transform"]
        w, h = math.hypot(a, b) * scale, math.hypot(c, d) * scale
        if min(w, h) <= 0:
            continue
        ppi = min(info["width"] * 72 / w, info["height"] * 72 / h)
        rows.append(dict(index=index, min_ppi=round(ppi, 1), width_mm=round(w*25.4/72, 2),
                         height_mm=round(h*25.4/72, 2), bbox_pt=[round(v, 2) for v in info["bbox"]]))
    return rows


def targets(item):
    values = item.get("target_figures")
    if isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values):
        return values
    return []


def for_figure(item, fig):
    """Keep source identity shared, but never infer support from a different placement."""
    if "claims_by_figure" not in item:
        return item
    claims = item["claims_by_figure"]
    use = claims.get(fig) if isinstance(claims, dict) else None
    if not isinstance(use, dict):
        use = {}
    supported = False if item.get("claim_supported") is False else use.get("claim_supported")
    return dict(item, claim=use.get("claim"), claim_supported=supported,
                review_note=use.get("review_note"))


def title_conflict(item):
    titles = [item.get(key) for key in ("source_title", "resolved_title")]
    return (all(isinstance(s, str) and s.strip() for s in titles)
            and compact(titles[0]).casefold() != compact(titles[1]).casefold())


def evidence_gaps(item):
    """Use positive confirmations only. Missing or mistyped checks remain open."""
    required = ["claim", "sha256"]
    kind = item.get("kind")
    needs_source = kind not in ("original", "generated")
    if needs_source:
        required += ["attribution", "source_url", "source_panel", "source_title",
                     "resolved_title", "license", "credit", "changes"]
    if kind in ("generated", "schematic", "architecture", "simulation", "computed"):
        required.append("disclosure")
    field_aliases = {
        "source_url": ("source_url", "source"),
        "source_panel": ("source_panel", "panel"),
        "license": ("license", "terms"),
    }
    missing = []
    for k in required:
        keys = field_aliases.get(k, (k,))
        if not any(isinstance(item.get(ak), str) and item[ak].strip() for ak in keys):
            missing.append(k)
    if item.get("claim_supported") is not True:
        missing.append("claim_supported")
    if needs_source:
        if resolve_bool(item, "source_checked", "verified") is not True:
            missing.append("source_checked")
        if resolve_bool(item, "reuse_checked", "rights_checked") is not True:
            missing.append("reuse_checked")
    if not targets(item):
        missing.append("target_figures")
    if kind not in MANIFEST_KINDS:
        missing.append("kind")
    lic_val = item.get("license") or item.get("terms")
    if "license" in required and str(lic_val).lower().strip() in {
        "open access", "arxiv", "unknown", "pending", "tbd", "none"
    }:
        missing.append("license")
    return sorted(set(missing))


def slice_loss(node, path):
    """Fraction cropped by SVG viewport fitting; exclude masks and earlier source crops."""
    if "slice" not in node.get("preserveAspectRatio", "").split():
        return None
    try:
        w, h = (float(node.get(k, "").removesuffix("px")) for k in ("width", "height"))
        with Image.open(path) as im:
            aspect = im.width / im.height
        if not (0 < w < math.inf and 0 < h < math.inf):
            return None
    except (OSError, ValueError, UnidentifiedImageError):
        return None
    ratio = (w/h) / aspect
    return 1 - min(ratio, 1 / ratio)


def check_assets(svg, items, fig, issue, max_loss):
    names = []
    for node in ET.parse(svg).iter():
        if node.tag.split("}")[-1] != "image":
            continue
        href = node.get("href") or node.get("{http://www.w3.org/1999/xlink}href", "")
        if not href or ":" in href or href.startswith(("/", "#", "\\")):
            issue("review", "nonlocal_image", href[:48])
            continue
        path = (svg.parent / href).resolve()
        name = path.name
        names.append(name)
        if not path.is_relative_to(svg.parent.resolve()) or not path.is_file():
            issue("review", "asset_path_unverified", name)
            continue
        loss = slice_loss(node, path)
        if loss is None and "slice" in node.get("preserveAspectRatio", "").split():
            issue("review", "slice_unverified", name)
        elif loss is not None and loss > max_loss:
            issue("review", "slice_crop", {"name": name, "estimated_loss_percent": round(loss*100, 1)})
        if name not in items:
            issue("review", "asset_unlisted", name)
            continue
        item = for_figure(items[name], fig)
        if item.get("sha256") and digest(path) != item["sha256"]:
            issue("block", "asset_changed", name)
        if title_conflict(item):
            issue("block", "source_title_conflict", name)
        if (resolve_bool(item, "source_checked", "verified") is False
                or resolve_bool(item, "reuse_checked", "rights_checked") is False
                or item.get("claim_supported") is False):
            issue("block", "evidence_conflict", dict(name=name, claim=item.get("claim"),
                                                    review_note=item.get("review_note")))
        if targets(item) and fig not in targets(item):
            issue("review", "use_not_declared", name)
        gaps = evidence_gaps(item)
        if gaps:
            issue("review", "asset_evidence_missing", {"name": name, "fields": gaps})
    for name, item in items.items():
        if fig in targets(item) and name not in names:
            issue("review", "declared_but_absent", name)
    return names


def check_drawio(svg, drawio, issue):
    """Flag visible rotation loss and suspicious math in mxGraph cells (supports html=1 values)."""
    root = ET.parse(drawio).getroot()
    cells = list(root.iter("mxCell"))
    if not cells:
        try:
            import export_utils
            if export_utils._inflate_drawio_root(root) is not None:
                cells = list(root.iter("mxCell"))
        except Exception:
            pass
    if not cells:
        issue("review", "drawio_unverified", "No readable mxCell elements")
        return
    values = {}
    for cell in cells:
        value = cell.get("value", "")
        if any(ch in value for ch in ("⁼", "₌")):
            issue("review", "drawio_math_baseline", {"cell": cell.get("id"), "text": value[:160]})
        if value:
            plain = html.unescape(re.sub(r"<[^>]+>", "", value))
            values.setdefault(compact(plain), []).append(cell)
    for el in ET.parse(svg).iter():
        if el.tag.split("}")[-1] != "text":
            continue
        rotation = re.search(r"rotate\(\s*([-+0-9.]+)", el.get("transform", ""))
        if not rotation or not float(rotation[1]) % 360:
            continue
        label = "".join(el.itertext())
        found = values.get(compact(label), [])
        if len(found) != 1:
            issue("review", "drawio_rotation_unverified", label)
            continue
        style = found[0].get("style", "")
        exported = re.search(r"(?:^|;)rotation=([-+0-9.]+)", style)
        angle = float(exported[1]) if exported else 0.0
        if not math.isclose(math.remainder(angle - float(rotation[1]), 360), 0, abs_tol=0.05):
            issue("review", "drawio_rotation", {"label": label, "svg": float(rotation[1]), "drawio": angle})


def review(spec_path):
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    root = spec_path.parent
    paper = root / spec["manuscript"]
    sha = digest(paper)
    if spec.get("manuscript_sha256") and spec["manuscript_sha256"] != sha:
        raise ValueError("Manuscript changed. Reconfirm page mapping and anchors before rerunning.")
    with pymupdf.open(paper) as doc:
        pages = [p.get_text() for p in doc]
    eqs = resolve_equations(pages, spec.get("equations", {}))
    items = {}
    if spec.get("manifest"):
        items = json.loads((root / spec["manifest"]).read_text(encoding="utf-8-sig"))["items"]
    rows, issues = [], []

    def issue(severity, code, detail):
        issues.append(dict(figure=fig, page=number, severity=severity, code=code, detail=detail))

    threshold = spec.get("review_below_ppi", 300)
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("Invalid PPI threshold")
    max_loss = spec.get("review_slice_loss", 0.15)
    if not 0 <= max_loss <= 1:
        raise ValueError("review_slice_loss must be a fraction between 0 and 1")
    for entry in spec["figures"]:
        fig, number = entry["id"], entry["page"]
        if (not isinstance(fig, str) or not fig.strip() or any(row["id"] == fig for row in rows)
                or type(number) is not int or not 1 <= number <= len(pages)):
            raise ValueError(f"Duplicate/empty figure ID or invalid page for {fig}")
        pdf = root / entry["pdf"]
        with pymupdf.open(pdf) as doc:
            if len(doc) != 1:
                raise ValueError(f"Expected a single-page figure: {pdf.name}")
            raw = doc[0].get_text()
            width = entry.get("print_width_mm")
            if width is not None and (not math.isfinite(width) or width <= 0):
                raise ValueError("Invalid print_width_mm")
            images = image_stats(doc[0], width)
        actual = compact(raw)
        page = compact(pages[number-1])
        embedded = bool(actual) and actual in page
        if not embedded:
            issue("review", "page_text_unverified", pdf.name)
        panels = extract_figure_panels(raw)
        caption = ""
        raw_caption = ""
        if entry.get("caption_start") and entry.get("caption_end"):
            start, end = compact(entry["caption_start"]), compact(entry["caption_end"])
            if start and end and page.count(start) == 1:
                tail = page.split(start, 1)[1]
                if tail.count(end) == 1:
                    caption = start + tail.split(end, 1)[0] + end
            raw_page_nfkc = unicodedata.normalize("NFKC", pages[number - 1])
            rs_toks = unicodedata.normalize("NFKC", entry["caption_start"]).split()
            re_toks = unicodedata.normalize("NFKC", entry["caption_end"]).split()
            if rs_toks and re_toks:
                rs_pat = r"\s+".join(re.escape(t) for t in rs_toks)
                re_pat = r"\s+".join(re.escape(t) for t in re_toks)
                s_hits = list(re.finditer(rs_pat, raw_page_nfkc))
                if len(s_hits) == 1:
                    rtail = raw_page_nfkc[s_hits[0].start():]
                    e_hits = list(re.finditer(re_pat, rtail[s_hits[0].end() - s_hits[0].start():]))
                    if len(e_hits) == 1:
                        end_off = (s_hits[0].end() - s_hits[0].start()) + e_hits[0].end()
                        raw_caption = rtail[:end_off]
        if not caption:
            issue("review", "caption_unverified", fig)
        else:
            expected = extract_caption_panels(raw_caption or caption, caption)
            if panels != expected:
                issue("review", "panel_mismatch", {"printed": panels, "caption": expected})

        def _check_eq_refs(found_refs, bindings, unmapped_code, mismatch_code, block_on_mismatch):
            if len(found_refs) != len(bindings):
                issue("review", unmapped_code, {"printed": found_refs, "bindings": bindings})
                return
            for position, (seen, keys) in enumerate(zip(found_refs, bindings), 1):
                if not isinstance(keys, list) or len(keys) not in (1, 2):
                    raise ValueError(f"Expected one or two anchor keys for {fig}")
                if any(len(eqs.get(k, [])) != 1 for k in keys):
                    issue("review", "ambiguous_equation", keys)
                    continue
                wanted = [eqs[k][0]["number"] for k in keys]
                if seen != wanted:
                    issue("block" if block_on_mismatch else "review", mismatch_code,
                          {"occurrence": position, "printed": seen, "expected": wanted, "anchors": keys})

        refs = [[v for v in m.groups() if v] for m in EQ_REF.finditer(actual)]
        _check_eq_refs(refs, entry.get("equation_refs", []), "unmapped_equations", "equation_mismatch", embedded)
        cap_refs = [[v for v in m.groups() if v] for m in EQ_REF.finditer(caption)] if caption else []
        if "caption_equation_refs" in entry:
            if not caption:
                issue("review", "unmapped_caption_equations", {"printed": [], "bindings": entry["caption_equation_refs"]})
            else:
                _check_eq_refs(cap_refs, entry["caption_equation_refs"], "unmapped_caption_equations", "caption_equation_mismatch", True)
        for im in images:
            if im["min_ppi"] < threshold:
                issue("review", "low_effective_ppi", im)
        names = []
        if entry.get("svg"):
            names = check_assets(root / entry["svg"], items, fig, issue, max_loss)
        elif images:
            issue("review", "raster_sources_unchecked", len(images))
        if entry.get("drawio"):
            if not entry.get("svg"):
                issue("review", "drawio_unverified", "Supply SVG for comparison")
            else:
                check_drawio(root / entry["svg"], root / entry["drawio"], issue)
        for warning in entry.get("export_warnings", []):
            issue("review", "export_warning", warning)
        rows.append(dict(id=fig, page=number, pdf_sha256=digest(pdf), figure_text_found=embedded,
                         panels=panels, equation_refs=refs, caption_equation_refs=cap_refs,
                         rasters=images, assets=names))
    if not rows:
        raise ValueError("Provide at least one figure")
    status = "BLOCK" if any(i["severity"] == "block" for i in issues) else "REVIEW" if issues else "CHECKS_CLEAR"
    return dict(version=SKILL_VERSION, manuscript_sha256=sha, pages=len(pages), status=status,
                human_review_required=True, equations=eqs, figures=rows, findings=issues)


def run(args):
    output = Path(args.output)
    if output.suffix.lower() != ".json" or output.exists():
        raise ValueError("Use a new .json output path. Existing files are protected.")
    result = review(Path(args.spec))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    print(f"{result['status']}: {len(result['figures'])} figures, {len(result['findings'])} findings -> {output}")
    return {"BLOCK": 1, "REVIEW": 2, "CHECKS_CLEAR": 0}[result["status"]]
