"""Offline checks for scientific figure reviews. No input files are modified."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import unicodedata
from xml.etree import ElementTree as ET

import pymupdf
from PIL import Image, UnidentifiedImageError

SKILL_VERSION = "1.2"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compact(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text))


EQ_NUMBER = re.compile(r"(?m)^[ \t]*\((\d+[a-z]?)\)[ \t]*$")
EQ_REF = re.compile(r"(?:式|Eq(?:uation)?s?\.?)\((\d+[a-z]?)\)(?:[-–—~至]\((\d+[a-z]?)\))?", re.I)
PANEL = re.compile(r"(?:^|[;:。.,、，])\(([a-z])\)")


def resolve_equations(pages, anchors):
    """Look for a unique equation number followed by distinctive manuscript text."""
    candidates = []
    for page, raw in enumerate(pages, 1):
        text = unicodedata.normalize("NFKC", raw)
        matches = list(EQ_NUMBER.finditer(text))
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            candidates.append((m[1], page, compact(text[m.end():end])[:160]))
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
    checks = ["claim_supported"]
    kind = item.get("kind")
    if kind not in ("original", "generated"):
        required += ["attribution", "source_url", "source_panel", "source_title",
                     "resolved_title", "license", "credit", "changes"]
        checks += ["source_checked", "reuse_checked"]
    if kind in ("generated", "schematic", "simulation"):
        required.append("disclosure")
    missing = [k for k in required if not isinstance(item.get(k), str) or not item[k].strip()]
    missing.extend(k for k in checks if item.get(k) is not True)
    if not targets(item):
        missing.append("target_figures")
    if kind not in ("original", "generated", "measured", "simulation", "schematic", "reused", "photo", "cad"):
        missing.append("kind")
    if "license" in required and str(item.get("license")).lower().strip() in {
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
        if item.get("source_checked") is False or item.get("claim_supported") is False:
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
    """Flag visible rotation loss and suspicious math in plain, uncompressed mxGraph cells."""
    cells = list(ET.parse(drawio).iter("mxCell"))
    if not cells:
        issue("review", "drawio_unverified", "No uncompressed mxCell elements")
        return
    values = {}
    for cell in cells:
        value = cell.get("value", "")
        if any(ch in value for ch in ("⁼", "₌")):
            issue("review", "drawio_math_baseline", {"cell": cell.get("id"), "text": value[:160]})
        if value:
            values.setdefault(compact(value), []).append(cell)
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
        panels = sorted({m[1] for line in raw.splitlines() if (m := PANEL.match(compact(line)))})
        caption = ""
        if entry.get("caption_start") and entry.get("caption_end"):
            start, end = compact(entry["caption_start"]), compact(entry["caption_end"])
            if start and end and page.count(start) == 1:
                tail = page.split(start, 1)[1]
                if tail.count(end) == 1:
                    caption = start + tail.split(end, 1)[0] + end
        if not caption:
            issue("review", "caption_unverified", fig)
        else:
            expected = sorted(set(PANEL.findall(caption)))
            if panels != expected:
                issue("review", "panel_mismatch", {"printed": panels, "caption": expected})
        refs = [[v for v in m.groups() if v] for m in EQ_REF.finditer(actual)]
        bindings = entry.get("equation_refs", [])
        if len(refs) != len(bindings):
            issue("review", "unmapped_equations", {"printed": refs, "bindings": bindings})
        else:
            for position, (seen, keys) in enumerate(zip(refs, bindings), 1):
                if not isinstance(keys, list) or len(keys) not in (1, 2):
                    raise ValueError(f"Expected one or two anchor keys for {fig}")
                if any(len(eqs.get(k, [])) != 1 for k in keys):
                    issue("review", "ambiguous_equation", keys)
                    continue
                wanted = [eqs[k][0]["number"] for k in keys]
                if seen != wanted:
                    issue("block" if embedded else "review", "equation_mismatch",
                          {"occurrence": position, "printed": seen, "expected": wanted, "anchors": keys})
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
                         panels=panels, equation_refs=refs, rasters=images, assets=names))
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
