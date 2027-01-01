#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "pymupdf>=1.24",
#   "pillow>=10.0",
#   "numpy>=1.26",
# ]
# ///
"""Multi-command CLI for ``my-journal-figure-skill`` (top-journal scientific figure workflow).

Subcommands (all write structured outputs to ``--output`` and keep stdout concise):
  - detect-env    : Probe local Figo environment, Chromium, PyMuPDF, Pillow, fonts.
  - grid-sheet    : Overlay 10% normalized coordinate grids on raw screenshots for exact cropping.
  - crop-assets   : Batch crop open-access paper sub-panels and emit provenance manifest JSON.
  - matte-3d      : Strip pure-white backgrounds from studio 3D renders to feathered RGBA PNG.
  - gate-export   : Run builder script through Figo 22-check Hard Gate (or standalone fallback),
                    export SVG + draw.io + exact-width lossless PDF + 300 DPI PNG + QA JSON.
  - preflight-pdf : Audit a figure PDF or compiled manuscript PDF via PyMuPDF.
  - contact-sheet : Render PDFs/PNGs into a high-resolution multi-column visual review sheet
                    (with optional --grayscale, --hide-text, --annotate, --side-by-side proofs).
  - bundle-svg    : Pack local assets & fonts in an SVG into a self-contained base64 SVG.
  - repair-drawio : Repair Figo draw.io exports (paper-extent, HTML math, CJK fonts, SVG padding)
                    and optionally run rendered label visibility verification.
  - review-figures: Compare figure PDFs, manuscript, SVG placements and evidence records.
  - learn-style   : Extract compact reference composition measurements.
  - check-plan    : Inspect panel choices, evidence records and declared visual roles.
  - visual-review : Review the final figure at print width against an earlier draft and reference.
  - report        : Generate Markdown QA + OA copyright attribution report from QA & manifest JSON.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont, ImageOps

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
REFERENCES_DIR = SKILL_ROOT / "references"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import export_utils
import visual_review
from review_figures import (
    SKILL_VERSION, digest, evidence_gaps, for_figure, targets, title_conflict, run as review_figures,
)

DEFAULT_FIGO_CANDIDATES = [
    Path.cwd() / "Figo",
    Path.cwd().parent / "Figo",
    Path.home() / "Figo",
]


# ---------------------------------------------------------------------------
# Cross-process File-Lock Rate Limiter (for any direct OA HTTP fetch)
# ---------------------------------------------------------------------------
class RateLimitError(RuntimeError):
    """Raised when a remote endpoint responds with HTTP 429 Too Many Requests."""


class PoliteHttpClient:
    """Rate-limited HTTP client (<= 1 req/s default) using ``time.monotonic()``."""

    def __init__(self, min_interval_s: float = 1.0, lock_file: Optional[Path] = None) -> None:
        self.min_interval_s = max(0.1, float(min_interval_s))
        self.lock_file = lock_file or (Path(tempfile.gettempdir()) / "my_journal_figure_skill_http.lock")
        self._last_mono = 0.0

    def _wait_slot(self) -> None:
        now_m = time.monotonic()
        delta = self.min_interval_s - (now_m - self._last_mono)
        if delta > 0:
            time.sleep(delta)
        self._last_mono = time.monotonic()
        try:
            self.lock_file.write_text(f"{time.time():.3f}", encoding="utf-8")
        except OSError:
            pass

    def get_bytes(self, url: str, *, retries: int = 3, timeout_s: float = 20.0) -> bytes:
        for attempt in range(retries):
            self._wait_slot()
            req = urllib.request.Request(url, headers={"User-Agent": f"my-journal-figure-skill/{SKILL_VERSION}"})
            try:
                with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                    return resp.read()
            except urllib.error.HTTPError as exc:
                body = ""
                try:
                    body = exc.read(400).decode("utf-8", errors="replace")
                except Exception:
                    pass
                if exc.code == 429:
                    raise RateLimitError(
                        f"HTTP 429 rate-limited on {url} (configured interval={self.min_interval_s}s): {body}"
                    ) from exc
                if 500 <= exc.code < 600 and attempt + 1 < retries:
                    wait = (2**attempt) * self.min_interval_s
                    print(f"[retry {attempt + 1}/{retries}] HTTP {exc.code} on {url}, waiting {wait:.1f}s", file=sys.stderr)
                    time.sleep(wait)
                    continue
                raise RuntimeError(f"HTTP {exc.code} on {url}: {body}") from exc
        raise RuntimeError(f"Failed to fetch {url} after {retries} retries")


# ---------------------------------------------------------------------------
# Figo Environment Detection Helpers
# ---------------------------------------------------------------------------
def discover_figo_root(explicit: Optional[str] = None) -> Optional[Path]:
    candidates: List[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    env_home = os.environ.get("FIGO_HOME")
    if env_home:
        candidates.append(Path(env_home))
    candidates.extend(DEFAULT_FIGO_CANDIDATES)
    local = Path.home() / ".config" / "my-journal-figure-skill" / "figo-root.txt"
    if local.is_file():
        candidates.append(Path(local.read_text(encoding="utf-8-sig").strip()).expanduser())
    for cand in candidates:
        try:
            p = cand.resolve()
        except OSError:
            continue
        if (p / ".venv" / "Scripts" / "python.exe").is_file() or (p / ".venv" / "bin" / "python").is_file():
            return p
    return None


def figo_python_exe(figo_root: Path) -> Optional[Path]:
    for rel in (Path(".venv/Scripts/python.exe"), Path(".venv/bin/python")):
        cand = figo_root / rel
        if cand.is_file():
            return cand
    return None


def figo_env_vars(figo_root: Path) -> Dict[str, str]:
    env = os.environ.copy()
    env["FIGO_HOME"] = str(figo_root)
    env["FIGO_CHECKOUT"] = str(figo_root if (figo_root / "figo").is_dir() else figo_root / "PaperHarness")
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(figo_root / ".cache" / "ms-playwright")
    env["UV_CACHE_DIR"] = str(figo_root / ".cache" / "uv")
    env["PYTHONUTF8"] = "1"
    return env


def load_venue_preset(venue: str) -> Dict[str, Any]:
    p = REFERENCES_DIR / "venue_presets.json"
    presets = json.loads(p.read_text(encoding="utf-8")).get("presets", {}) if p.is_file() else {}
    if venue not in presets:
        raise KeyError(f"Unknown venue preset {venue!r}. Available: {sorted(presets)}")
    return presets[venue]


# ---------------------------------------------------------------------------
# PDF Scaling & PyMuPDF Publication Preflight
# ---------------------------------------------------------------------------
def scale_pdf_to_width_mm(
    src_pdf: Path,
    dst_pdf: Path,
    target_width_mm: float,
    *,
    pdf_version: str = "1.5",
) -> str:
    target_w_pt = float(target_width_mm) / 25.4 * 72.0
    dst_pdf.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(src_pdf) as src:
        sp = src[0]
        scale = target_w_pt / float(sp.rect.width)
        dst = pymupdf.open()
        dp = dst.new_page(width=target_w_pt, height=float(sp.rect.height) * scale)
        dp.show_pdf_page(dp.rect, src, 0)
        written_ver = export_utils.save_pdf_compat(dst, dst_pdf, pdf_version=pdf_version)
        dst.close()
    return written_ver


def audit_pdf(
    pdf_path: Path,
    *,
    target_width_mm: Optional[float] = None,
    min_cjk_pt: float = 7.0,
    max_image_share: float = 0.35,
    min_latin_pt: float = 0.0,
    min_script_pt: Optional[float] = None,
    max_pdf_version: Optional[str] = None,
) -> Dict[str, Any]:
    if not 0 < max_image_share <= 1 or any(not math.isfinite(v) or v < 0 for v in (min_cjk_pt, min_latin_pt)):
        raise ValueError("Invalid image share or font threshold")
    if min_script_pt is not None and (not math.isfinite(min_script_pt) or min_script_pt < 0):
        raise ValueError("Invalid script font threshold")
    if target_width_mm is not None and (not math.isfinite(target_width_mm) or target_width_mm <= 0):
        raise ValueError("Invalid target width")
    if max_pdf_version is not None:
        export_utils.parse_pdf_version(max_pdf_version)

    pdf_ver = export_utils.pdf_version_of(pdf_path)
    with pymupdf.open(pdf_path) as doc:
        n_pages = len(doc)
        first = doc[0]
        w_mm = round(float(first.rect.width) * 25.4 / 72.0, 2)
        h_mm = round(float(first.rect.height) * 25.4 / 72.0, 2)

        all_fonts: set[str] = set()
        unembedded: set[str] = set()
        tofu_pages: List[int] = []
        tofu_total = 0
        min_cjk = 999.0
        min_latin = 999.0
        latin_letters = 999.0
        latin_body = 999.0
        latin_script = 999.0
        max_img_share = 0.0
        total_rasters = 0

        for idx, page in enumerate(doc):
            pno = idx + 1
            page_area = float(page.rect.width * page.rect.height)
            for f in page.get_fonts(full=True):
                all_fonts.add(str(f[3]))
                if f[1] == "n/a" or f[2] == "Type3":
                    unembedded.add(str(f[3]))
            for info in page.get_image_info():
                total_rasters += 1
                bb = info.get("bbox")
                if bb and page_area > 0:
                    share = max(0.0, float(bb[2]) - float(bb[0])) * max(0.0, float(bb[3]) - float(bb[1])) / page_area
                    max_img_share = max(max_img_share, share)

            page_tofu = 0
            page_spans: List[Dict[str, Any]] = []
            for blk in page.get_text("dict").get("blocks", []):
                for ln in blk.get("lines", []):
                    non_empty = [sp for sp in ln.get("spans", []) if sp.get("text", "").strip()]
                    if not non_empty:
                        continue
                    line_max_sz = max(float(sp.get("size", 0.0)) for sp in non_empty)
                    main_ys = [
                        float(sp["origin"][1])
                        for sp in non_empty
                        if float(sp.get("size", 0.0)) >= 0.92 * line_max_sz and "origin" in sp
                    ]
                    base_y = float(np.median(main_ys)) if main_ys else None
                    for sp in non_empty:
                        txt = sp.get("text", "").strip()
                        font = str(sp.get("font", ""))
                        sz = float(sp.get("size", 999.0))
                        origin_y = float(sp["origin"][1]) if "origin" in sp else None
                        bbox = tuple(float(v) for v in sp["bbox"]) if "bbox" in sp else None
                        same_line_script = (
                            len(non_empty) > 1
                            and sz <= 0.82 * line_max_sz
                            and len(txt) <= 8
                            and (
                                base_y is None
                                or origin_y is None
                                or abs(origin_y - base_y) >= 0.06 * line_max_sz
                            )
                        )
                        page_spans.append(
                            {
                                "txt": txt,
                                "font": font,
                                "sz": sz,
                                "origin_y": origin_y,
                                "bbox": bbox,
                                "is_script": same_line_script,
                            }
                        )

            # Detect scripts that PDF renderers (e.g. Chromium/LaTeX) split onto their own line
            for i_sp, sp_rec in enumerate(page_spans):
                if sp_rec["is_script"] or len(sp_rec["txt"]) > 8 or sp_rec["bbox"] is None or sp_rec["origin_y"] is None:
                    continue
                sx0, sy0, sx1, sy1 = sp_rec["bbox"]
                sz = sp_rec["sz"]
                oy = sp_rec["origin_y"]
                for j_sp, other in enumerate(page_spans):
                    if i_sp == j_sp or other["bbox"] is None or other["origin_y"] is None:
                        continue
                    osz = other["sz"]
                    if sz > 0.82 * osz:
                        continue
                    ox0, oy0, ox1, oy1 = other["bbox"]
                    dy = abs(oy - other["origin_y"])
                    if not (0.06 * osz <= dy <= 0.85 * osz):
                        continue
                    if min(sy1, oy1) < max(sy0, oy0) - 0.35 * osz:
                        continue
                    near_right = (ox1 - 0.35 * osz) <= sx0 <= (ox1 + 0.85 * osz)
                    near_left = (ox0 - 0.85 * osz) <= sx1 <= (ox0 + 0.35 * osz)
                    if near_right or near_left:
                        sp_rec["is_script"] = True
                        break

            for sp_rec in page_spans:
                txt = sp_rec["txt"]
                font = sp_rec["font"]
                sz = sp_rec["sz"]
                is_script = sp_rec["is_script"]
                if any("\u4e00" <= ch <= "\u9fff" for ch in txt):
                    min_cjk = min(min_cjk, sz)
                else:
                    min_latin = min(min_latin, sz)
                if any(ch.isascii() and ch.isalpha() for ch in txt):
                    latin_letters = min(latin_letters, sz)
                    if is_script:
                        latin_script = min(latin_script, sz)
                    else:
                        latin_body = min(latin_body, sz)
                for ch in txt:
                    if ch in ("\ufffd", "\u25a1", "\u25a0"):
                        page_tofu += 1
                    elif ch == "\u00a4" and "txsys" not in font.lower():
                        page_tofu += 1
            if page_tofu > 0:
                tofu_pages.append(pno)
                tofu_total += page_tofu

    if min_cjk == 999.0:
        min_cjk = 0.0
    if min_latin == 999.0:
        min_latin = 0.0

    eff_script_pt = (
        float(min_script_pt)
        if min_script_pt is not None
        else (round(0.65 * float(min_latin_pt), 2) if min_latin_pt > 0 else 0.0)
    )

    issues: List[str] = []
    if target_width_mm is not None and abs(w_mm - float(target_width_mm)) > 0.1:
        issues.append(f"width={w_mm:.2f}mm != target {float(target_width_mm):.2f}mm")
    if unembedded:
        issues.append(f"unembedded/type3 fonts: {sorted(unembedded)}")
    if tofu_total > 0:
        issues.append(f"tofu_chars={tofu_total} on pages {tofu_pages}")
    if min_cjk > 0.0 and min_cjk < float(min_cjk_pt):
        issues.append(f"min_cjk_pt={min_cjk:.2f} < {float(min_cjk_pt):.2f}")
    if latin_body != 999.0 and latin_body < float(min_latin_pt):
        issues.append(f"min_latin_body_pt={latin_body:.2f} < {float(min_latin_pt):.2f}")
    if latin_script != 999.0 and eff_script_pt > 0 and latin_script < eff_script_pt:
        issues.append(f"min_latin_script_pt={latin_script:.2f} < {eff_script_pt:.2f}")
    if n_pages == 1 and max_img_share > float(max_image_share):
        issues.append(f"max_image_area_share={max_img_share:.4f} > {float(max_image_share):.2f}")
    if max_pdf_version is not None and pdf_ver != "unknown":
        if export_utils.parse_pdf_version(pdf_ver) > export_utils.parse_pdf_version(max_pdf_version):
            issues.append(f"pdf_version={pdf_ver} > max_pdf_version={max_pdf_version}")

    latex_compat = (
        pdf_ver != "unknown" and export_utils.parse_pdf_version(pdf_ver) <= (1, 5)
    )
    return {
        "pdf_path": str(pdf_path.resolve()),
        "pdf_version": pdf_ver,
        "latex_pdf_compat": latex_compat,
        "pages": n_pages,
        "w_mm": w_mm,
        "h_mm": h_mm,
        "fonts": sorted(all_fonts),
        "unembedded_fonts": sorted(unembedded),
        "tofu_chars": tofu_total,
        "tofu_pages": tofu_pages,
        "min_pt_cjk": round(min_cjk, 2),
        "min_pt_latin": round(min_latin, 2),
        "min_latin_letters_pt": round(latin_letters, 2) if latin_letters != 999.0 else None,
        "min_latin_body_pt": round(latin_body, 2) if latin_body != 999.0 else None,
        "min_latin_script_pt": round(latin_script, 2) if latin_script != 999.0 else None,
        "min_latin_required_pt": float(min_latin_pt),
        "min_script_required_pt": eff_script_pt,
        "max_single_image_limit": max_image_share,
        "raster_images": total_rasters,
        "max_image_area_share": round(max_img_share, 4),
        "pub_qa_pass": len(issues) == 0,
        "pub_qa_issues": issues,
    }


def render_pdf_to_png(pdf_path: Path, png_path: Path, dpi: int = 300) -> None:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(pdf_path) as doc:
        pix = doc[0].get_pixmap(dpi=dpi, alpha=False)
        pix.save(str(png_path))


# ---------------------------------------------------------------------------
# Subcommand Implementations
# ---------------------------------------------------------------------------
def cmd_detect_env(args: argparse.Namespace) -> int:
    figo_root = discover_figo_root(args.figo_root)
    figo_py = figo_python_exe(figo_root) if figo_root else None
    figo_importable = False
    try:
        import figo  # noqa: F401
        figo_importable = True
    except ImportError:
        pass

    chromium_present = False
    if figo_root:
        pw_cache = figo_root / ".cache" / "ms-playwright"
        chromium_present = pw_cache.is_dir() and any(pw_cache.glob("chromium-*"))

    info = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "python_executable": sys.executable,
        "python_version": sys.version.split()[0],
        "skill_version": SKILL_VERSION,
        "skill_root": str(SKILL_ROOT),
        "figo_root": str(figo_root) if figo_root else None,
        "figo_python": str(figo_py) if figo_py else None,
        "figo_importable_in_current_python": figo_importable,
        "figo_chromium_cached": chromium_present,
        "recommended_mode": "figo_hard_gate" if (figo_root or figo_importable) else "standalone_fallback",
        "available_venues": sorted(
            json.loads((REFERENCES_DIR / "venue_presets.json").read_text(encoding="utf-8")).get("presets", {}).keys()
        ),
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Environment report written to: {out.resolve()} (mode={info['recommended_mode']})")
    return 0


def cmd_grid_sheet(args: argparse.Namespace) -> int:
    in_dir = Path(args.input_dir)
    files = sorted(
        p for p in in_dir.iterdir()
        if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
    )
    if not files:
        print(f"Error: no images found in {in_dir}", file=sys.stderr)
        return 1

    cols = max(1, int(args.cols))
    cell_w, cell_h = 680, 520
    rows = (len(files) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (245, 246, 248))
    draw = ImageDraw.Draw(canvas)
    for i, fp in enumerate(files):
        im = Image.open(fp).convert("RGB")
        w, h = im.size
        g = im.copy()
        gd = ImageDraw.Draw(g)
        for k in range(1, 10):
            gx, gy = int(w * k / 10), int(h * k / 10)
            gd.line([(gx, 0), (gx, h)], fill=(255, 0, 128), width=1)
            gd.line([(0, gy), (w, gy)], fill=(255, 0, 128), width=1)
            gd.text((gx + 2, 2), f".{k}", fill=(220, 0, 0))
            gd.text((2, gy + 2), f".{k}", fill=(220, 0, 0))
        scale = min((cell_w - 20) / w, (cell_h - 40) / h)
        g = g.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS)
        r, c = divmod(i, cols)
        ox, oy = c * cell_w + 10, r * cell_h + 28
        canvas.paste(g, (ox, oy))
        draw.text((ox, r * cell_h + 6), f"{i + 1}. {fp.name[:44]} ({w}x{h})", fill=(17, 24, 39))

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out))
    print(f"Grid inspection sheet ({len(files)} images) written to: {out.resolve()}")
    return 0


def cmd_crop_assets(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    source_dir = Path(spec.get("source_dir", spec_path.parent))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest: Dict[str, Any] = {"crops_dir": str(out_dir.resolve()), "items": {}}
    thumbs: List[Tuple[str, Image.Image]] = []

    for item in spec.get("crops", []):
        dst_name = item["filename"]
        if Path(dst_name).name != dst_name or dst_name in manifest["items"]:
            raise ValueError(f"Duplicate or invalid crop filename: {dst_name}")
        src_path = Path(item["source"])
        if not src_path.is_file():
            src_path = source_dir / item["source"]
        if not src_path.is_file():
            print(f"Error: source screenshot missing: {src_path}", file=sys.stderr)
            return 1
        im = Image.open(src_path).convert("RGB")
        w, h = im.size
        fx0, fy0, fx1, fy1 = item["box"]
        if not (0 <= fx0 < fx1 <= 1 and 0 <= fy0 < fy1 <= 1):
            raise ValueError(f"Invalid normalized crop box for {dst_name}")
        cropped = im.crop((int(round(w * fx0)), int(round(h * fy0)), int(round(w * fx1)), int(round(h * fy1))))
        dst_path = out_dir / dst_name
        if dst_path.resolve() == src_path.resolve():
            raise ValueError("Crop must not replace its source")
        cropped.save(dst_path, optimize=True)
        cw, ch = cropped.size
        manifest["items"][dst_name] = {
            "filename": dst_name,
            "path": str(dst_path.resolve()),
            "source_screenshot": src_path.name,
            "box": item["box"],
            "sha256": digest(dst_path),
            **{k: item[k] for k in ("kind", "claim", "source_url", "source_panel", "source_title",
                                    "resolved_title", "source_checked", "reuse_checked", "credit",
                                    "changes", "disclosure", "claim_supported", "claims_by_figure") if k in item},
            "width": cw,
            "height": ch,
            "aspect_ratio": round(cw / max(1, ch), 4),
            "attribution": item.get("attribution", ""),
            "license": item.get("license", "unknown"),
            "target_figures": item.get("target_figures", []),
        }
        thumbs.append((f"{dst_name} ({cw}x{ch})", cropped))

    out_manifest = Path(args.output)
    out_manifest.parent.mkdir(parents=True, exist_ok=True)
    out_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.contact_sheet and thumbs:
        cols = 4
        cw_cell, ch_cell = 440, 310
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cw_cell, rows * ch_cell), (246, 247, 250))
        draw = ImageDraw.Draw(sheet)
        for i, (lbl, im) in enumerate(thumbs):
            r, c = divmod(i, cols)
            scale = min((cw_cell - 20) / im.width, (ch_cell - 42) / im.height)
            nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
            res = im.resize((nw, nh), Image.Resampling.LANCZOS)
            ox = c * cw_cell + (cw_cell - nw) // 2
            oy = r * ch_cell + 28 + (ch_cell - 40 - nh) // 2
            sheet.paste(res, (ox, oy))
            draw.rectangle([ox - 1, oy - 1, ox + nw, oy + nh], outline=(30, 41, 59), width=1)
            draw.text((c * cw_cell + 10, r * ch_cell + 8), lbl, fill=(17, 24, 39))
        cs_out = Path(args.contact_sheet)
        cs_out.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(str(cs_out))

    print(f"Cropped {len(thumbs)} assets -> {out_dir.resolve()} | Manifest: {out_manifest.resolve()}")
    return 0


def cmd_matte_3d(args: argparse.Namespace) -> int:
    src = Path(args.input)
    im = Image.open(src).convert("RGBA")
    arr = np.array(im, dtype=np.int16)
    h, w, _ = arr.shape
    tol = int(args.tolerance)
    feather = max(1, int(args.feather))

    # Estimate solid backdrop RGB from image corners
    corners = np.vstack([arr[0, 0, :3], arr[0, w - 1, :3], arr[h - 1, 0, :3], arr[h - 1, w - 1, :3]])
    bg_rgb = np.median(corners, axis=0)
    dist = np.max(np.abs(arr[:, :, :3] - bg_rgb), axis=2)

    # Border-connected flood fill so white interior object highlights stay opaque
    is_bg = np.zeros((h, w), dtype=bool)
    q: deque[Tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if dist[y, x] <= tol and not is_bg[y, x]:
                is_bg[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if dist[y, x] <= tol and not is_bg[y, x]:
                is_bg[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not is_bg[ny, nx] and dist[ny, nx] <= tol:
                is_bg[ny, nx] = True
                q.append((ny, nx))

    out_arr = arr.astype(np.uint8)
    out_arr[is_bg, 3] = 0
    # Soft feather fringe on pixels adjacent to cleared background
    soft_band = (~is_bg) & (dist <= tol + feather * 8)
    if np.any(soft_band):
        alpha_scale = np.clip((dist[soft_band] - tol) / float(feather * 8), 0.15, 1.0)
        out_arr[soft_band, 3] = (out_arr[soft_band, 3].astype(np.float32) * alpha_scale).astype(np.uint8)

    # Tight auto-trim transparent margin with 4 px padding
    ys, xs = np.where(out_arr[:, :, 3] > 8)
    if len(xs) > 0:
        x0, x1 = max(0, int(xs.min()) - 4), min(w, int(xs.max()) + 5)
        y0, y1 = max(0, int(ys.min()) - 4), min(h, int(ys.max()) + 5)
        out_arr = out_arr[y0:y1, x0:x1]

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out_arr, mode="RGBA").save(str(out), optimize=True)
    print(f"Alpha-matted 3D render ({out_arr.shape[1]}x{out_arr.shape[0]}) written to: {out.resolve()}")
    return 0


def _load_builder_func(script_path: Path, func_name: str):
    spec = importlib.util.spec_from_file_location("_user_fig_builder", script_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load builder script: {script_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(script_path.parent.resolve()))
    spec.loader.exec_module(mod)
    fn = getattr(mod, func_name, None)
    if fn is None or not callable(fn):
        raise AttributeError(f"Function {func_name!r} not found in {script_path}")
    return fn


def asset_target(folder, spec):
    origin = getattr(spec, "origin", "generated")
    name = spec.dest_filename
    allowed_origins = {
        "original", "measured", "generated", "simulation", "reused", "schematic", "photo", "cad",
    }
    if origin not in allowed_origins or Path(name).name != name or name in {"", ".", ".."}:
        raise ValueError("Invalid visual asset destination")
    target = folder / "assets" / origin / name
    if not target.resolve().is_relative_to(folder.resolve()):
        raise ValueError("Asset outside output folder")
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def copy_visual(source, destination):
    if Path(source).resolve() != destination.resolve():
        shutil.copyfile(source, destination)


def cmd_gate_export(args: argparse.Namespace) -> int:
    if not args.profile and (args.reference or args.baseline or args.plan):
        raise ValueError("Supply --profile to enable visual review")
    if args.fig_id in ("", ".", "..") or any(c in args.fig_id for c in ("/", "\\", ":")):
        raise ValueError("Use a single file stem for --fig-id")
    if Path(args.output).resolve() == (Path(args.out_dir) / (args.fig_id+".png")).resolve():
        raise ValueError("Keep the QA file separate from the preview")
    for previous in (args.baseline, args.reference, args.plan):
        if previous:
            src = Path(previous).resolve(strict=True)
            for ext in (".pdf", ".svg", ".standalone.svg", ".png", ".drawio"):
                dest = Path(args.out_dir) / (args.fig_id + ext)
                if dest.resolve() == src or (dest.exists() and src.samefile(dest)):
                    raise ValueError("Export to a new location. Keep the baseline and reference intact.")
    # Auto-delegate to detected Figo .venv Python when current interpreter lacks `figo`
    if not args.in_figo_subprocess:
        try:
            import figo  # noqa: F401
            has_figo_here = True
        except ImportError:
            has_figo_here = False
        if not has_figo_here:
            froot = discover_figo_root(args.figo_root)
            fpy = figo_python_exe(froot) if froot else None
            if froot and fpy:
                re_cmd = [
                    str(fpy), str(Path(__file__).resolve()), "gate-export",
                    "--script", str(Path(args.script).resolve()),
                    "--func", args.func,
                    "--fig-id", args.fig_id,
                    "--title", args.title,
                    "--out-dir", str(Path(args.out_dir).resolve()),
                    "--output", str(Path(args.output).resolve()),
                    "--figo-root", str(froot),
                    "--in-figo-subprocess",
                ]
                if args.venue:
                    re_cmd.extend(["--venue", args.venue])
                if args.width_mm is not None:
                    re_cmd.extend(["--width-mm", str(args.width_mm)])
                if args.profile:
                    re_cmd.extend(["--profile", args.profile])
                if getattr(args, "min_latin_pt", None) is not None:
                    re_cmd.extend(["--min-latin-pt", str(args.min_latin_pt)])
                if getattr(args, "min_script_pt", None) is not None:
                    re_cmd.extend(["--min-script-pt", str(args.min_script_pt)])
                if getattr(args, "max_image_share", None) is not None:
                    re_cmd.extend(["--max-image-share", str(args.max_image_share)])
                if getattr(args, "pdf_version", None):
                    re_cmd.extend(["--pdf-version", str(args.pdf_version)])
                if getattr(args, "embed_svg", False):
                    re_cmd.append("--embed-svg")
                if getattr(args, "no_repair_drawio", False):
                    re_cmd.append("--no-repair-drawio")
                if getattr(args, "check_drawio", False):
                    re_cmd.append("--check-drawio")
                for field in ("baseline", "reference", "plan"):
                    if getattr(args, field):
                        re_cmd.extend(["--"+field, str(Path(getattr(args, field)).resolve())])
                proc = subprocess.run(re_cmd, env=figo_env_vars(froot))
                return proc.returncode

    preset = load_venue_preset(args.venue) if args.venue else {}
    width_mm = float(args.width_mm if args.width_mm is not None else preset.get("width_mm", 174.0))
    min_cjk_pt = float(preset.get("min_cjk_pt", 7.0))
    pdf_version = str(getattr(args, "pdf_version", "1.5") or "1.5")
    if not math.isfinite(width_mm) or width_mm <= 0:
        raise ValueError("Invalid target width")

    # Explicit CLI overrides take precedence; avoid silent surprise coupling by logging sources.
    explicit_img = getattr(args, "max_image_share", None)
    explicit_latin = getattr(args, "min_latin_pt", None)
    explicit_script = getattr(args, "min_script_pt", None)
    if explicit_img is not None:
        max_img_share = float(explicit_img)
        img_src = "cli"
    elif args.profile:
        max_img_share = float(visual_review.PROFILES[args.profile]["image_share"])
        img_src = f"profile:{args.profile}"
    else:
        max_img_share = float(preset.get("max_single_image_share", 0.35))
        img_src = f"venue:{args.venue or 'default'}"

    if explicit_latin is not None:
        min_latin_pt = float(explicit_latin)
        latin_src = "cli"
    elif args.profile:
        min_latin_pt = float(preset.get("min_latin_pt", 0.0))
        latin_src = f"venue_via_profile:{args.venue or 'default'}"
    else:
        min_latin_pt = 0.0
        latin_src = "legacy_off"

    min_script_pt = float(explicit_script) if explicit_script is not None else None
    thresholds_source = {
        "max_image_share": img_src,
        "min_latin_pt": latin_src,
        "min_script_pt": "cli" if explicit_script is not None else ("0.65x_latin" if min_latin_pt > 0 else "off"),
        "pdf_version": pdf_version,
    }

    script_path = Path(args.script).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    builder = _load_builder_func(script_path, args.func)
    built = builder()

    if hasattr(built, "to_svg"):
        svg_src = built.to_svg()
        placed_assets = list(getattr(built, "placed_assets", []))
        placed_icons = list(getattr(built, "placed_icons", []))
    elif isinstance(built, str):
        svg_src = built
        placed_assets, placed_icons = [], []
    else:
        raise TypeError("Builder function must return a JournalCanvas/FigoCanvas or SVG string")

    delivery_svg = out_dir / f"{args.fig_id}.svg"
    delivery_pdf = out_dir / f"{args.fig_id}.pdf"
    delivery_png = out_dir / f"{args.fig_id}.png"
    delivery_drawio = out_dir / f"{args.fig_id}.drawio"

    # Try full Figo 22-check Hard Gate
    try:
        from figo.assets.provenance import Provenance
        from figo.canvas.checks import SCENE_CHECKS
        from figo.canvas.render import open_renderer
        from figo.figure.pack import FigureOptions, Pack
        from figo.fonts.faces import install_fonts
        from figo.session.run_record import RunRecord, write_run_record
        from figo.utils.io import write_json_atomic
        from figo.vector.gate import FigureContext, provenance_findings
        from figo.vector.pipeline import deliver
        from figo.vector.toolkit import FigureToolkit

        pack_root = out_dir / ".figo_packs" / args.fig_id
        if Pack.is_pack(pack_root):
            pack = Pack.open(pack_root)
        else:
            pack = Pack.create(
                pack_root,
                inputs={"kind": "paper_figure", "figure_id": args.fig_id, "title": args.title},
                options=FigureOptions(width_cm=round(width_mm / 10.0, 2), font="tex-gyre-termes"),
                project_root=None,
            )
            pack.save()
        install_fonts(pack.root, "serif")
        if not pack.sections_path.is_file():
            write_json_atomic(pack.sections_path, {"title": args.title, "source_type": "latex", "sections": [], "figures": []})

        if pack.provenance_path.is_file():
            pack.provenance_path.unlink()
        prov = Provenance(pack.provenance_path)
        if placed_assets:
            pack.generated_dir.mkdir(parents=True, exist_ok=True)
            for spec in placed_assets:
                dst = asset_target(pack.root, spec)
                copy_visual(spec.source_path, dst)
                prov.add(
                    spec.asset_id, kind=getattr(spec, "origin", "generated"), file=pack.relative(dst),
                    source_ref=getattr(spec, "source_ref", ""), sha256=digest(dst),
                    source=str(spec.source_path), prompt=spec.prompt or spec.dest_filename,
                    box=[round(spec.x, 1), round(spec.y, 1), round(spec.width, 1), round(spec.height, 1)],
                    framed=spec.framed,
                )
        for ic in placed_icons:
            prov.add(ic.icon_id, kind="icon", icon=ic.ref, source=ic.url, license=ic.license, author=ic.author)

        pack.write_source(svg_src)
        prov_issues = provenance_findings(pack, svg_src)

        with open_renderer() as renderer:
            toolkit = FigureToolkit(
                pack=pack, renderer=renderer, paper=None, checks=SCENE_CHECKS,
                check_context=FigureContext(base_dir=pack.root), render_scale=2.0,
            )
            t0 = time.perf_counter()
            verdict_obj = toolkit.final_verdict()
            elapsed = round(time.perf_counter() - t0, 2)
            run_dir = pack.new_run_dir("skill-gate-export")
            rec = RunRecord(
                phase="draw", run_id=run_dir.name, planner="my-journal-figure-skill",
                model="journal-svg-kit", pack=str(pack.root), elapsed_s=elapsed,
                agent_finish={"status": "completed", "summary": args.title},
                agent_error=None, verdict=verdict_obj.to_dict(),
                revisions={"baseline": toolkit.baseline, "final": verdict_obj.revision},
            )
            write_run_record(run_dir / "result.json", rec)
            pack.record_session(rec)
            deliver(pack, renderer, rec)

        scale_pdf_to_width_mm(pack.figure_pdf_path, delivery_pdf, width_mm, pdf_version=pdf_version)
        shutil.copyfile(pack.source_path, delivery_svg)
        # Ship the two Figo serif faces referenced by the editable SVG together with their notice.
        from figo.fonts import faces
        notice = Path(faces.__file__).resolve().parent / "data" / "GUST-FONT-LICENSE.txt"
        if notice.is_file():
            for name in ("texgyretermes-regular.ttf", "texgyretermes-bold.ttf"):
                face = pack.root / "assets" / "fonts" / name
                if face.is_file() and "assets/fonts/"+name in svg_src:
                    fonts = out_dir / "assets" / "fonts"
                    fonts.mkdir(parents=True, exist_ok=True)
                    copy_visual(face, fonts / name)
                    copy_visual(notice, fonts / notice.name)
        if placed_assets:
            for spec in placed_assets:
                copy_visual(asset_target(pack.root, spec), asset_target(out_dir, spec))
        drawio_repair_info: Optional[Dict[str, Any]] = None
        drawio_vis_info: Optional[Dict[str, Any]] = None
        if pack.figure_drawio_path.is_file():
            shutil.copyfile(pack.figure_drawio_path, delivery_drawio)
            if not getattr(args, "no_repair_drawio", False):
                drawio_repair_info = export_utils.repair_drawio(delivery_svg, delivery_drawio)
            if getattr(args, "check_drawio", False):
                ref_png = pack.root / "exports" / "figure.png"
                drawio_vis_info = export_utils.check_drawio_visibility(
                    delivery_drawio,
                    svg_path=delivery_svg,
                    reference_png=ref_png if ref_png.is_file() else None,
                )
        render_pdf_to_png(delivery_pdf, delivery_png, dpi=300)
        max_pdf_ver = pdf_version if pdf_version.lower() != "auto" else None
        pub_qa = audit_pdf(
            delivery_pdf,
            target_width_mm=width_mm,
            min_cjk_pt=min_cjk_pt,
            max_image_share=max_img_share,
            min_latin_pt=min_latin_pt,
            min_script_pt=min_script_pt,
            max_pdf_version=max_pdf_ver,
        )

        drawio_vis_ok = not (
            drawio_vis_info
            and (
                drawio_vis_info.get("empty_labels")
                or drawio_vis_info.get("structural_issues")
            )
        )
        raw_drawio_warnings = list(pack.result.get("drawio_warnings", []))
        repaired_vis_clear = bool(
            drawio_vis_info and drawio_vis_info.get("status") == "CHECKS_CLEAR"
        )
        effective_drawio_warnings = [] if repaired_vis_clear else raw_drawio_warnings
        result = {
            "mode": "figo_hard_gate",
            "fig_id": args.fig_id,
            "title": args.title,
            "venue": args.venue or "custom",
            "target_width_mm": width_mm,
            "thresholds_source": thresholds_source,
            "figo_gate_passed": verdict_obj.passed,
            "figo_counts": verdict_obj.counts,
            "figo_findings": verdict_obj.findings,
            "provenance_findings": len(prov_issues),
            "placed_assets": len(placed_assets),
            "placed_icons": len(placed_icons),
            "drawio_exported": delivery_drawio.is_file(),
            "drawio_warnings": effective_drawio_warnings,
            "drawio_warnings_pre_repair": raw_drawio_warnings if repaired_vis_clear and raw_drawio_warnings else [],
            "drawio_repair": drawio_repair_info,
            "drawio_visibility": drawio_vis_info,
            "outputs": {
                "svg": str(delivery_svg),
                "pdf": str(delivery_pdf),
                "png": str(delivery_png),
                "drawio": str(delivery_drawio) if delivery_drawio.is_file() else None,
            },
            "pub_qa": pub_qa,
        }
        passed = bool(verdict_obj.passed and len(prov_issues) == 0 and pub_qa["pub_qa_pass"] and drawio_vis_ok)
    except ImportError:
        # Graceful standalone fallback when Figo is not installed
        delivery_svg.write_text(svg_src, encoding="utf-8")
        if placed_assets:
            for spec in placed_assets:
                copy_visual(spec.source_path, asset_target(out_dir, spec))
        result = {
            "mode": "standalone_fallback",
            "fig_id": args.fig_id,
            "title": args.title,
            "venue": args.venue or "custom",
            "target_width_mm": width_mm,
            "thresholds_source": thresholds_source,
            "warning": (
                "Figo (PaperHarness) not detected; exported standalone SVG only. "
                "Install Figo or pass --figo-root for 22-check Hard Gate, PDF, and draw.io export."
            ),
            "figo_gate_passed": None,
            "outputs": {"svg": str(delivery_svg), "pdf": None, "png": None, "drawio": None},
        }
        passed = True

    if getattr(args, "embed_svg", False) and delivery_svg.is_file():
        standalone_svg = out_dir / f"{args.fig_id}.standalone.svg"
        bundle_info = export_utils.bundle_svg(delivery_svg, standalone_svg)
        result["outputs"]["standalone_svg"] = str(standalone_svg)
        result["standalone_bundle"] = bundle_info

    visual_rc = 0
    if args.profile:
        if result["mode"] == "standalone_fallback":
            result["visual_review"] = {"status": "NOT_RUN", "reason": "PDF unavailable"}
            visual_rc = 2
        else:
            check = visual_review.audit(
                delivery_pdf, args.profile, width_mm, args.baseline,
                args.reference, args.plan, svg=delivery_svg,
            )
            result["visual_review"] = check
            visual_rc = visual_review.RETURNS[check["status"]]
    result["asset_records"] = [
        {"id": spec.asset_id, "file": asset_target(out_dir, spec).relative_to(out_dir).as_posix(),
         "origin": getattr(spec, "origin", "generated"), "source_ref": getattr(spec, "source_ref", ""),
         "sha256": digest(asset_target(out_dir, spec))} for spec in placed_assets]
    result["skill_version"] = SKILL_VERSION
    result["review_required"] = True
    has_drawio_vis_issue = bool(
        result.get("drawio_visibility")
        and result["drawio_visibility"].get("status") not in ("CHECKS_CLEAR", None)
    )
    result["technical_status"] = ("NOT_RUN" if result["figo_gate_passed"] is None else
                                  "REVIEW" if not passed or result.get("drawio_warnings")
                                  or has_drawio_vis_issue
                                  or result.get("figo_counts", {}).get("warning") else "CHECKS_CLEAR")
    out_json = Path(args.output)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    visual_status = result.get("visual_review", {}).get("status", "OFF")
    print(f"Export ({result['mode']}) finished -> {out_json.resolve()} | technical={result['technical_status']} "
          f"| visual={visual_status} | export_ok={passed and visual_rc == 0}")
    return visual_rc if passed else 1


def cmd_preflight_pdf(args: argparse.Namespace) -> int:
    pdf_path = Path(args.pdf)
    if not pdf_path.is_file():
        print(f"Error: PDF not found: {pdf_path}", file=sys.stderr)
        return 1
    report = audit_pdf(
        pdf_path,
        target_width_mm=args.target_width_mm,
        min_cjk_pt=args.min_cjk_pt,
        max_image_share=args.max_image_share,
        min_latin_pt=args.min_latin_pt,
        min_script_pt=getattr(args, "min_script_pt", None),
        max_pdf_version=getattr(args, "max_pdf_version", None),
    )
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Preflight written to: {out.resolve()} | pass={report['pub_qa_pass']} "
        f"{report['w_mm']}x{report['h_mm']}mm PDF-{report['pdf_version']} minCJK={report['min_pt_cjk']}pt tofu={report['tofu_chars']}"
    )
    return 0 if report["pub_qa_pass"] else 1


def _render_input_image(p: Path, dpi: int, *, hide_text: bool = False, grayscale: bool = False) -> Image.Image:
    if p.suffix.lower() == ".pdf":
        if hide_text:
            im = export_utils.render_pdf_without_text(p, dpi=dpi)
        else:
            with pymupdf.open(p) as doc:
                pix = doc[0].get_pixmap(dpi=int(dpi), alpha=False)
                im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    else:
        if hide_text:
            print(f"Warning: --hide-text cannot strip baked pixels from raster image {p.name}", file=sys.stderr)
        im = Image.open(p).convert("RGB")
    if grayscale:
        im = ImageOps.grayscale(im).convert("RGB")
    return im


def _load_label_font(size: int = 24, *, needs_cjk: bool = False) -> ImageFont.ImageFont:
    if needs_cjk:
        candidates = [
            Path("C:/Windows/Fonts/msyh.ttc"),
            Path("C:/Windows/Fonts/simhei.ttf"),
            Path("C:/Windows/Fonts/simsun.ttc"),
            Path("/System/Library/Fonts/PingFang.ttc"),
            Path("/System/Library/Fonts/STHeiti Medium.ttc"),
            Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
            Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
        ]
        for fp in candidates:
            if fp.is_file():
                try:
                    return ImageFont.truetype(str(fp), size=size)
                except OSError:
                    continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def cmd_contact_sheet(args: argparse.Namespace) -> int:
    grayscale = bool(getattr(args, "grayscale", False))
    hide_text = bool(getattr(args, "hide_text", False))
    side_by_side = bool(getattr(args, "side_by_side", False))
    annotate = bool(getattr(args, "annotate", False)) or side_by_side or bool(getattr(args, "labels", None))
    custom_labels = list(getattr(args, "labels", None) or [])

    tiles: List[Tuple[str, Image.Image]] = []
    for idx, raw in enumerate(args.inputs):
        p = Path(raw)
        if not p.is_file():
            print(f"Error: input not found: {p}", file=sys.stderr)
            return 1
        base_lbl = custom_labels[idx] if idx < len(custom_labels) else p.name
        if side_by_side and (grayscale or hide_text):
            tiles.append((f"{base_lbl} [Original]", _render_input_image(p, int(args.dpi))))
            if grayscale:
                tiles.append((f"{base_lbl} [Grayscale]", _render_input_image(p, int(args.dpi), grayscale=True)))
            if hide_text:
                tiles.append((f"{base_lbl} [Labels Hidden]", _render_input_image(p, int(args.dpi), hide_text=True)))
        else:
            mode_tags = [t for cond, t in ((grayscale, "Grayscale"), (hide_text, "Labels Hidden")) if cond]
            suffix = f" [{' + '.join(mode_tags)}]" if mode_tags else ""
            tiles.append((base_lbl + suffix, _render_input_image(p, int(args.dpi), hide_text=hide_text, grayscale=grayscale)))

    if side_by_side and (grayscale or hide_text) and args.cols is None:
        cols = 1 + int(grayscale) + int(hide_text)
    else:
        cols = max(1, int(args.cols if args.cols is not None else len(tiles)))

    target_w = 1500
    header_h = 44 if annotate else 0
    font = None
    if annotate:
        needs_cjk = any(any(ord(ch) > 127 for ch in lbl) for lbl, _ in tiles)
        font = _load_label_font(24, needs_cjk=needs_cjk)
    resized = [
        (lbl, im.resize((target_w, max(1, int(im.height * target_w / im.width))), Image.Resampling.LANCZOS))
        for lbl, im in tiles
    ]
    rows = -(-len(resized) // cols)
    pad = 28
    row_hs = [max(im.height for _, im in resized[r * cols : (r + 1) * cols]) + header_h for r in range(rows)]
    sheet = Image.new("RGB", (cols * target_w + (cols + 1) * pad, sum(row_hs) + (rows + 1) * pad), (244, 246, 249))
    draw = ImageDraw.Draw(sheet) if annotate else None
    y = pad
    for r in range(rows):
        x = pad
        for lbl, im in resized[r * cols : (r + 1) * cols]:
            if annotate and draw is not None:
                draw.text((x + 4, y + 8), lbl[:90], fill=(17, 24, 39), font=font)
            sheet.paste(im, (x, y + header_h))
            x += target_w + pad
        y += row_hs[r] + pad

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(out))
    print(f"Contact sheet ({len(tiles)} panels @ {args.dpi} DPI) written to: {out.resolve()}")
    return 0


def cmd_bundle_svg(args: argparse.Namespace) -> int:
    info = export_utils.bundle_svg(Path(args.svg), Path(args.dest))
    info["skill_version"] = SKILL_VERSION
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Standalone SVG written to: {Path(args.dest).resolve()} "
        f"(images={info['embedded_images']}, fonts={info['embedded_fonts']}) | Report: {out.resolve()}"
    )
    return 0


def cmd_repair_drawio(args: argparse.Namespace) -> int:
    src_svg = Path(args.svg).resolve()
    src_drawio = Path(args.drawio).resolve()
    dest = Path(args.dest).resolve()
    if dest == src_drawio or (dest.exists() and dest.samefile(src_drawio)):
        raise ValueError("Keep the input .drawio intact; choose a new --dest path")
    repair_info = export_utils.repair_drawio(src_svg, src_drawio, dest)
    result: Dict[str, Any] = {
        "skill_version": SKILL_VERSION,
        "repair": repair_info,
    }
    rc = 0
    if args.check_visibility:
        vis = export_utils.check_drawio_visibility(
            dest,
            svg_path=src_svg,
            reference_png=Path(args.reference_png) if args.reference_png else None,
            out_png=Path(args.out_png) if args.out_png else None,
        )
        result["visibility"] = vis
        if vis.get("status") == "REVIEW":
            rc = 2
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Repaired draw.io -> {dest} (math={repair_info.get('rich_math_fixed', 0)}, "
        f"padded={repair_info.get('padded_svg_elements', 0)}) | Report: {out.resolve()}"
    )
    return rc


def cmd_report(args: argparse.Namespace) -> int:
    qa_data = json.loads(Path(args.qa_json).read_text(encoding="utf-8"))
    records = qa_data if isinstance(qa_data, list) else [qa_data]

    qa_rows: List[str] = []
    venue = records[0].get("venue", "custom") if records else "custom"
    widths = {r.get("target_width_mm") or r.get("pub_qa", {}).get("w_mm") for r in records}
    width_mm = next(iter(widths)) if len(widths) == 1 and None not in widths else "see table"
    mode = records[0].get("mode", "figo_hard_gate") if records else "unknown"

    for r in records:
        pq = r.get("pub_qa", {})
        cnt = r.get("figo_counts", {})
        gate_str = f"{cnt.get('error', '-')}/{cnt.get('warning', '-')}/{cnt.get('info', '-')}"
        clean = (r.get("figo_gate_passed") is True and pq.get("pub_qa_pass") is True
                 and r.get("provenance_findings") == 0 and not r.get("drawio_warnings")
                 and cnt.get("warning") == 0 and cnt.get("error") == 0)
        status = "TECHNICAL ONLY" if clean else "REVIEW"
        qa_rows.append(
            f"| `{r.get('fig_id', '')}` | `{Path(r.get('outputs', {}).get('pdf') or r.get('target_pdf') or '').name}` | "
            f"{gate_str} | {r.get('provenance_findings', '-')} | {pq.get('w_mm', '-')} × {pq.get('h_mm', '-')} | "
            f"{pq.get('min_pt_cjk', '-')} | {pq.get('tofu_chars', '-')} | "
            f"{round(float(pq.get('max_image_area_share', 0.0)) * 100, 2)}% | "
            f"{r.get('drawio_exported', False)} ({len(r.get('drawio_warnings') or [])} warnings) | **{status}** |"
        )

    visual_rows = []
    for record in records:
        visual = record.get("visual_review") or {}
        stats = visual.get("metrics", {})
        codes = sorted({f["code"] for f in visual.get("findings", [])})
        visual_rows.append(f"| {record.get('fig_id', '-')} | {visual.get('profile', '-')} | "
                           f"{stats.get('text_share', '-')} | {stats.get('units_per_100cm2', '-')} | "
                           f"{visual.get('status', 'NOT_RUN')} | {', '.join(codes) or '-'} |")
    prov_rows: List[str] = []
    if args.manifest:
        mdata = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        for fname, record in (mdata.get("items") or {}).items():
            groups = targets(record) if "claims_by_figure" in record else [", ".join(targets(record))]
            for fig in groups or [""]:
                item = for_figure(record, fig)
                lic = str(item.get("license", "unknown"))
                gaps = evidence_gaps(item)
                action = "Review: " + ", ".join(gaps) if gaps else "Check final panel credit and claim"
                if item.get("claim_supported") is False or item.get("source_checked") is False or title_conflict(item):
                    action = "BLOCK: conflicting source or claim"
                if item.get("review_note"):
                    action += " — " + str(item["review_note"]).replace("|", " / ").replace("\n", " ")
                prov_rows.append(f"| `{fname}` | {fig or 'unverified'} | {item.get('attribution', '')} | {lic} | {action} |")
    if not prov_rows:
        prov_rows.append("| *(none)* | - | No evidence entries supplied | unknown | Reconcile actual placements |")

    tmpl_path = REFERENCES_DIR / "provenance_template.md"
    tmpl = tmpl_path.read_text(encoding="utf-8") if tmpl_path.is_file() else "{{qa_rows}}\n\n{{provenance_rows}}"
    rendered = (
        tmpl.replace("{{timestamp}}", datetime.now().strftime("%Y-%m-%d %H:%M"))
        .replace("{{venue}}", str(venue))
        .replace("{{width_mm}}", str(width_mm))
        .replace("{{engine_mode}}", str(mode))
        .replace("{{qa_rows}}", "\n".join(qa_rows))
        .replace("{{visual_rows}}", "\n".join(visual_rows))
        .replace("{{provenance_rows}}", "\n".join(prov_rows))
    )
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(rendered, encoding="utf-8")
    print(f"QA & provenance report written to: {out.resolve()}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="figure_cli", description="Top-journal De-AI scientific figure CLI toolkit")
    p.add_argument("--version", action="version", version=f"my-journal-figure-skill v{SKILL_VERSION}")
    sub = p.add_subparsers(dest="command", required=True)

    p_env = sub.add_parser("detect-env", help="Detect local Figo engine, Chromium, PyMuPDF, and venue presets")
    p_env.add_argument("--figo-root", default=None, help="Explicit path to local Figo workspace root")
    p_env.add_argument("--output", required=True, help="Output JSON report path")
    p_env.set_defaults(func_cb=cmd_detect_env)

    p_grid = sub.add_parser("grid-sheet", help="Overlay 10%% normalized grids on raw screenshots")
    p_grid.add_argument("--input-dir", required=True, help="Directory of raw PNG/JPG paper screenshots")
    p_grid.add_argument("--cols", type=int, required=True, help="Number of columns in grid sheet")
    p_grid.add_argument("--output", required=True, help="Output inspection PNG path")
    p_grid.set_defaults(func_cb=cmd_grid_sheet)

    p_crop = sub.add_parser("crop-assets", help="Batch crop OA paper sub-panels from JSON spec")
    p_crop.add_argument("--spec", required=True, help="Crop specification JSON path")
    p_crop.add_argument("--out-dir", required=True, help="Output directory for cropped PNGs")
    p_crop.add_argument("--contact-sheet", default=None, help="Optional contact sheet PNG path")
    p_crop.add_argument("--output", required=True, help="Output provenance manifest JSON path")
    p_crop.set_defaults(func_cb=cmd_crop_assets)

    p_mat = sub.add_parser("matte-3d", help="Remove white background from 3D render to RGBA PNG")
    p_mat.add_argument("--input", required=True, help="Input studio render PNG/JPG path")
    p_mat.add_argument("--tolerance", type=int, default=24, help="RGB distance tolerance (default 24)")
    p_mat.add_argument("--feather", type=int, default=2, help="Edge feather factor (default 2)")
    p_mat.add_argument("--output", required=True, help="Output transparent RGBA PNG path")
    p_mat.set_defaults(func_cb=cmd_matte_3d)

    p_exp = sub.add_parser("gate-export", help="Build SVG, run Figo hard gate (or fallback), scale PDF")
    p_exp.add_argument("--script", required=True, help="Python file defining the figure builder")
    p_exp.add_argument("--func", required=True, help="Builder function name returning JournalCanvas")
    p_exp.add_argument("--fig-id", required=True, help="Unique figure slug ID")
    p_exp.add_argument("--title", required=True, help="Human-readable figure title")
    p_exp.add_argument("--venue", default="cvpr_double", help="Preset from references/venue_presets.json")
    p_exp.add_argument("--width-mm", type=float, default=None, help="Override target PDF width in mm")
    p_exp.add_argument("--min-latin-pt", type=float, default=None, help="Explicit body Latin font threshold (pt)")
    p_exp.add_argument("--min-script-pt", type=float, default=None, help="Explicit sub/superscript Latin threshold (pt)")
    p_exp.add_argument("--max-image-share", type=float, default=None, help="Explicit max single raster area share")
    p_exp.add_argument("--pdf-version", default="1.5", help="Target PDF version for LaTeX compatibility (default 1.5, or auto)")
    p_exp.add_argument("--embed-svg", action="store_true", help="Also write a self-contained base64-embedded .standalone.svg")
    p_exp.add_argument("--no-repair-drawio", action="store_true", help="Skip draw.io math/font/padding post-processing")
    p_exp.add_argument("--check-drawio", action="store_true", help="Run rendered draw.io label visibility check")
    p_exp.add_argument("--figo-root", default=None, help="Explicit Figo workspace root")
    p_exp.add_argument("--out-dir", required=True, help="Output directory for SVG/PDF/PNG/drawio")
    p_exp.add_argument("--output", required=True, help="Output QA JSON path")
    p_exp.add_argument("--in-figo-subprocess", action="store_true", help=argparse.SUPPRESS)
    visual_review.visual_args(p_exp)
    p_exp.set_defaults(func_cb=cmd_gate_export)
    visual_review.register(sub)

    p_pre = sub.add_parser("preflight-pdf", help="Run PyMuPDF publication preflight audit on PDF")
    p_pre.add_argument("--pdf", required=True, help="Target PDF file path")
    p_pre.add_argument("--target-width-mm", type=float, default=None, help="Expected width in mm")
    p_pre.add_argument("--min-cjk-pt", type=float, default=7.0, help="Minimum allowed CJK font size (pt)")
    p_pre.add_argument("--min-latin-pt", type=float, default=0., help="Minimum body size of spans with Latin letters (pt)")
    p_pre.add_argument("--min-script-pt", type=float, default=None, help="Minimum sub/superscript Latin size (pt)")
    p_pre.add_argument("--max-image-share", type=float, default=0.35, help="Max single raster image area share")
    p_pre.add_argument("--max-pdf-version", default=None, help="Maximum PDF version allowed (e.g. 1.5 for XeTeX/pdfLaTeX)")
    p_pre.add_argument("--output", required=True, help="Output audit JSON path")
    p_pre.set_defaults(func_cb=cmd_preflight_pdf)

    p_cs = sub.add_parser("contact-sheet", help="Render PDFs/PNGs into a multi-column review sheet")
    p_cs.add_argument("--inputs", nargs="+", required=True, help="Input PDF or PNG paths")
    p_cs.add_argument("--dpi", type=int, default=300, help="Render DPI for PDF inputs (default 300)")
    p_cs.add_argument("--cols", type=int, default=None, help="Columns in contact sheet")
    p_cs.add_argument("--grayscale", action="store_true", help="Render panels in grayscale for print/colorblind review")
    p_cs.add_argument("--hide-text", action="store_true", help="Strip PDF text glyphs to verify label-hidden readability")
    p_cs.add_argument("--side-by-side", action="store_true", help="Place original, grayscale and/or label-hidden views side-by-side")
    p_cs.add_argument("--annotate", action="store_true", help="Add panel filename/mode headers above each tile")
    p_cs.add_argument("--labels", action="append", help="Custom tile label (repeat per input)")
    p_cs.add_argument("--output", required=True, help="Output contact sheet PNG path")
    p_cs.set_defaults(func_cb=cmd_contact_sheet)

    p_bun = sub.add_parser("bundle-svg", help="Embed local SVG assets and fonts as base64 into a standalone SVG")
    p_bun.add_argument("--svg", required=True, help="Source linked SVG file")
    p_bun.add_argument("--dest", required=True, help="New destination path for self-contained SVG")
    p_bun.add_argument("--output", required=True, help="Output JSON verification report path")
    p_bun.set_defaults(func_cb=cmd_bundle_svg)

    p_dio = sub.add_parser("repair-drawio", help="Repair Figo draw.io export and optionally check rendered label visibility")
    p_dio.add_argument("--svg", required=True, help="Source SVG corresponding to the draw.io file")
    p_dio.add_argument("--drawio", required=True, help="Input uncompressed .drawio file")
    p_dio.add_argument("--dest", required=True, help="New destination path for repaired .drawio")
    p_dio.add_argument("--check-visibility", action="store_true", help="Render via Figo diagrams.net engine and audit visible label pixels")
    p_dio.add_argument("--reference-png", default=None, help="Optional Figo PNG to compare residual visual differences")
    p_dio.add_argument("--out-png", default=None, help="Optional PNG path to save the rendered repaired draw.io")
    p_dio.add_argument("--output", required=True, help="Output JSON report path")
    p_dio.set_defaults(func_cb=cmd_repair_drawio)

    p_review = sub.add_parser("review-figures", help="Check manuscript references, panels, resolution and asset evidence")
    p_review.add_argument("--spec", required=True, help="JSON review specification, paths relative to this file")
    p_review.add_argument("--output", required=True, help="New JSON file for findings")
    p_review.set_defaults(func_cb=review_figures)

    p_rep = sub.add_parser("report", help="Generate Markdown QA & OA copyright attribution report")
    p_rep.add_argument("--qa-json", required=True, help="Path to gate-export QA JSON")
    p_rep.add_argument("--manifest", default=None, help="Optional paper_crops_manifest.json path")
    p_rep.add_argument("--output", required=True, help="Output Markdown report path")
    p_rep.set_defaults(func_cb=cmd_report)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        # A report or preview must never replace one of its source documents.
        out = Path(args.output).resolve()
        input_keys = (
            "input", "pdf", "script", "spec", "qa_json", "manifest",
            "baseline", "reference", "plan", "svg", "drawio", "reference_png",
        )
        inputs = [getattr(args, key, None) for key in input_keys]
        inputs.extend(getattr(args, "inputs", []))
        if any(p and (Path(p).resolve() == out or (out.exists() and Path(p).exists() and out.samefile(p))) for p in inputs):
            raise ValueError("Output must differ from all inputs")
        for extra_out_key in ("dest", "out_png"):
            raw_extra = getattr(args, extra_out_key, None)
            if raw_extra:
                extra_out = Path(raw_extra).resolve()
                if any(
                    p and (Path(p).resolve() == extra_out or (extra_out.exists() and Path(p).exists() and extra_out.samefile(p)))
                    for p in inputs
                ):
                    raise ValueError("Destination must differ from all inputs")
        if out.suffix.lower() in {".pdf", ".tex", ".py", ".svg", ".drawio"}:
            raise ValueError("Use a separate report or image path for --output")
        return int(args.func_cb(args))
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
