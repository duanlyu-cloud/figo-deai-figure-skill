"""Comprehensive v1.3 regression tests: export utils, plotting primitives, visual & manuscript review."""
from __future__ import annotations

import base64
import io
import json
import subprocess
import sys
import unittest
import urllib.parse
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import numpy as np
import pymupdf as fitz
from PIL import Image, ImageDraw

SKILL = Path(__file__).resolve().parents[1] / "skills" / "my-journal-figure-skill"
sys.path[:0] = [str(SKILL / "scripts"), str(SKILL / "examples")]

import export_utils as eu
import figure_cli as cli
import journal_svg_kit as kit
import method_plates as plates
import review_figures as rf
import visual_review as vr


def _codes(result):
    return {item["code"] for item in result["findings"]}


class ExportUtilsTests(unittest.TestCase):
    def setUp(self):
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)

    def test_repair_drawio_backdrop_math_fonts_and_svg_padding(self):
        svg_path = self.root / "fig.svg"
        svg_path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 400" width="800" height="400">'
            '<text font-family="\'PH Termes\', \'SimHei\', sans-serif">感知闭环</text>'
            '<text font-family="\'PH Termes\', \'Times New Roman\', serif">'
            '<tspan font-style="italic">q</tspan><tspan dy="5">min</tspan>'
            '<tspan dy="-5"> + </tspan><tspan font-style="italic">x</tspan>'
            '<tspan dy="-6">2</tspan></text>'
            '</svg>',
            encoding="utf-8",
        )
        inner_svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="50 60 100 40" width="100" height="40">'
            '<path d="M 50 80 L 150 80" stroke="#111827" stroke-width="4" marker-end="url(#m)"/>'
            '</svg>'
        )
        b64_inner = base64.b64encode(inner_svg.encode("utf-8")).decode("ascii")
        drawio_path = self.root / "raw.drawio"
        drawio_path.write_text(
            '<mxfile><diagram><mxGraphModel><root>'
            '<mxCell id="0"/><mxCell id="1" parent="0"/>'
            '<mxCell id="t1" value="感知闭环" style="text;html=0;fontFamily=PH Termes;" vertex="1" parent="1">'
            '<mxGeometry x="10" y="10" width="100" height="24" as="geometry"/></mxCell>'
            '<mxCell id="t2" value="qmin + x2" style="text;html=0;fontFamily=PH Termes;" vertex="1" parent="1">'
            '<mxGeometry x="10" y="50" width="120" height="24" as="geometry"/></mxCell>'
            f'<mxCell id="s1" value="" style="shape=image;image=data:image/svg+xml,{b64_inner};" vertex="1" parent="1">'
            '<mxGeometry x="50" y="60" width="100" height="40" as="geometry"/></mxCell>'
            '</root></mxGraphModel></diagram></mxfile>',
            encoding="utf-8",
        )
        out_drawio = self.root / "fixed.drawio"
        info = eu.repair_drawio(svg_path, drawio_path, out_drawio)
        self.assertTrue(info["repaired"])
        self.assertTrue(info["backdrop_added"])
        self.assertEqual(info["rich_math_fixed"], 1)
        self.assertEqual(info["padded_svg_elements"], 1)

        repaired = ET.parse(out_drawio).getroot()
        paper = repaired.find(".//mxCell[@id='paper-extent']")
        self.assertIsNotNone(paper)
        self.assertEqual(paper.find("mxGeometry").get("width"), "800")

        t1 = repaired.find(".//mxCell[@id='t1']")
        self.assertIn("fontFamily=SimHei;", t1.get("style"))
        t2 = repaired.find(".//mxCell[@id='t2']")
        self.assertIn("fontFamily=Times New Roman;", t2.get("style"))
        self.assertIn("html=1", t2.get("style"))
        self.assertIn("<sub>min</sub>", t2.get("value"))
        self.assertIn("<sup>2</sup>", t2.get("value"))

        s1_geo = repaired.find(".//mxCell[@id='s1']/mxGeometry")
        self.assertEqual(float(s1_geo.get("x")), 33.0)
        self.assertEqual(float(s1_geo.get("width")), 134.0)

        # Running repair a second time must be strictly idempotent (backdrop & SVG padding)
        info2 = eu.repair_drawio(svg_path, out_drawio, out_drawio)
        self.assertFalse(info2["backdrop_added"])
        self.assertEqual(info2["padded_svg_elements"], 0)
        s1_geo2 = ET.parse(out_drawio).getroot().find(".//mxCell[@id='s1']/mxGeometry")
        self.assertEqual(float(s1_geo2.get("x")), 33.0)
        self.assertEqual(float(s1_geo2.get("width")), 134.0)

    def test_repair_drawio_multiline_plain_lt_and_group_container_non_occlusion(self):
        svg_path = self.root / "ml.svg"
        svg_path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 200" width="400" height="200">'
            '<text x="10" y="30" font-size="20">A &lt; B</text>'
            '<text x="10" y="80" font-size="20"><tspan x="10" dy="0">Line 1</tspan><tspan x="10" dy="24">Line 2</tspan></text>'
            '</svg>',
            encoding="utf-8",
        )
        drawio_path = self.root / "ml.drawio"
        drawio_path.write_text(
            '<mxfile><diagram><mxGraphModel><root>'
            '<mxCell id="0"/><mxCell id="1" parent="0"/>'
            '<mxCell id="g1" value="" style="group" vertex="1" parent="1">'
            '<mxGeometry x="0" y="0" width="200" height="150" as="geometry"/></mxCell>'
            '<mxCell id="t1" value="A &amp;lt; B" style="text;html=1;" vertex="1" parent="g1">'
            '<mxGeometry x="10" y="10" width="80" height="20" as="geometry"/></mxCell>'
            '<mxCell id="t2" value="Line 1Line 2" style="text;html=0;" vertex="1" parent="g1">'
            '<mxGeometry x="10" y="60" width="80" height="40" as="geometry"/></mxCell>'
            '<mxCell id="g2" value="" style="group" vertex="1" parent="1">'
            '<mxGeometry x="5" y="5" width="200" height="150" as="geometry"/></mxCell>'
            '</root></mxGraphModel></diagram></mxfile>',
            encoding="utf-8",
        )
        out_drawio = self.root / "ml_out.drawio"
        info = eu.repair_drawio(svg_path, drawio_path, out_drawio)
        # Invisible group container g2 must NOT rip g1's texts out of their group
        self.assertEqual(info["promoted_occluded_texts"], 0)
        root = ET.parse(out_drawio).getroot()
        t1 = root.find(".//mxCell[@id='t1']")
        self.assertEqual(t1.get("parent"), "g1")
        self.assertEqual(t1.get("value"), "A < B")
        self.assertIn("html=0;", t1.get("style"))
        t2 = root.find(".//mxCell[@id='t2']")
        self.assertEqual(t2.get("value"), "Line 1<br/>Line 2")

    def test_check_drawio_visibility_inflates_compressed_and_flags_malformed(self):
        raw_model = (
            '<mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
            '<mxCell id="t1" value="Hidden" style="text;html=0;" vertex="1" parent="1">'
            '<mxGeometry x="10" y="10" width="50" height="20" as="geometry"/></mxCell>'
            '</root></mxGraphModel>'
        )
        comp = base64.b64encode(zlib.compress(urllib.parse.quote(raw_model).encode())[2:-4]).decode()
        comp_path = self.root / "comp.drawio"
        comp_path.write_text(f'<mxfile><diagram id="d1" name="Page-1">{comp}</diagram></mxfile>', encoding="utf-8")

        def blank_render(_xml, size):
            im = Image.new("RGB", (int(size[0]), int(size[1])), (255, 255, 255))
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            return buf.getvalue()

        res = eu.check_drawio_visibility(comp_path, (100.0, 100.0), render_fn=blank_render)
        self.assertEqual(res["status"], "REVIEW")
        self.assertEqual(res["labels_checked"], 1)
        self.assertEqual(res["empty_labels"], ["Hidden"])

        bad_path = self.root / "bad.drawio"
        bad_path.write_text('<mxfile><diagram id="d1">NOT_VALID_PAYLOAD</diagram></mxfile>', encoding="utf-8")
        res_bad = eu.check_drawio_visibility(bad_path, (100.0, 100.0), render_fn=blank_render)
        self.assertEqual(res_bad["status"], "REVIEW")
        self.assertEqual(res_bad["labels_checked"], 0)

    def test_repair_drawio_promotes_group_text_occluded_by_later_top_shape(self):
        svg_path = self.root / "z.svg"
        svg_path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" width="400" height="300">'
            '<text font-family="SimHei">Obstacle</text></svg>',
            encoding="utf-8",
        )
        drawio_path = self.root / "z.drawio"
        drawio_path.write_text(
            '<mxfile><diagram><mxGraphModel><root>'
            '<mxCell id="0"/><mxCell id="1" parent="0"/>'
            '<mxCell id="bg-grp" value="" style="group" vertex="1" parent="1">'
            '<mxGeometry x="20" y="30" width="200" height="200" as="geometry"/></mxCell>'
            '<mxCell id="lbl" value="Obstacle" style="text;html=0;" vertex="1" parent="bg-grp">'
            '<mxGeometry x="50" y="60" width="80" height="24" as="geometry"/></mxCell>'
            '<mxCell id="disk" value="" style="ellipse;fillColor=#F7F2E9;strokeColor=#111827;" vertex="1" parent="1">'
            '<mxGeometry x="40" y="50" width="140" height="140" as="geometry"/></mxCell>'
            '</root></mxGraphModel></diagram></mxfile>',
            encoding="utf-8",
        )
        out_drawio = self.root / "z_fixed.drawio"
        info = eu.repair_drawio(svg_path, drawio_path, out_drawio)
        self.assertEqual(info["promoted_occluded_texts"], 1)
        root = ET.parse(out_drawio).getroot()
        lbl = root.find(".//mxCell[@id='lbl']")
        self.assertEqual(lbl.get("parent"), "1")
        self.assertEqual(float(lbl.find("mxGeometry").get("x")), 70.0)
        self.assertEqual(float(lbl.find("mxGeometry").get("y")), 90.0)

    def test_repair_drawio_restores_dropped_rotation_idempotently_and_grouped_promotion(self):
        svg_path = self.root / "rot_drop.svg"
        svg_path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 700" width="400" height="700">'
            '<text x="22" y="571" font-size="20" transform="rotate(-90 22 571)">'
            '∑ <tspan font-style="italic">c</tspan> Δ<tspan font-style="italic">s</tspan></text>'
            '<text x="60" y="82" font-size="18" transform="rotate(-90 60 82)">Axis</text>'
            '</svg>',
            encoding="utf-8",
        )
        raw_drawio = self.root / "rot_drop.drawio"
        raw_drawio.write_text(
            '<mxfile><diagram><mxGraphModel><root>'
            '<mxCell id="0"/><mxCell id="1" parent="0"/>'
            '<mxCell id="t1" value="∑ c Δs" style="text;html=0;align=center;" vertex="1" parent="1">'
            '<mxGeometry x="8.5" y="543.73" width="27" height="54.34" as="geometry"/></mxCell>'
            '<mxCell id="bg-grp" value="" style="group" vertex="1" parent="1">'
            '<mxGeometry x="20" y="30" width="120" height="120" as="geometry"/></mxCell>'
            '<mxCell id="t2" value="Axis" style="text;html=0;rotation=-90;" vertex="1" parent="bg-grp">'
            '<mxGeometry x="10" y="40" width="60" height="24" as="geometry"/></mxCell>'
            '<mxCell id="cover" value="" style="ellipse;fillColor=#F7F2E9;" vertex="1" parent="1">'
            '<mxGeometry x="30" y="40" width="80" height="90" as="geometry"/></mxCell>'
            '</root></mxGraphModel></diagram></mxfile>',
            encoding="utf-8",
        )

        def paint_all(xml_str, size):
            im = Image.new("RGB", (int(size[0]), int(size[1])), (255, 255, 255))
            dr = ImageDraw.Draw(im)
            root = ET.fromstring(xml_str)
            if (root.find(".//mxCell[@id='t1']").get("value") or "").strip():
                dr.rectangle([12, 550, 30, 592], fill=(20, 30, 40))
            if (root.find(".//mxCell[@id='t2']").get("value") or "").strip():
                dr.rectangle([50, 55, 70, 105], fill=(20, 30, 40))
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            return buf.getvalue()

        # Before repair: check_drawio_visibility must still catch dropped rotation via structural_issues
        pre_vis = eu.check_drawio_visibility(
            raw_drawio, (400.0, 700.0), svg_path=svg_path, render_fn=paint_all
        )
        self.assertEqual(pre_vis["status"], "REVIEW")
        self.assertTrue(any(i["code"] == "drawio_rotation" for i in pre_vis["structural_issues"]))

        # Repair restores rotation=-90, swaps width/height around center, and preserves grouped rotated origin
        fixed = self.root / "rot_drop_fixed.drawio"
        info = eu.repair_drawio(svg_path, raw_drawio, fixed)
        self.assertEqual(info["rotations_restored"], 1)
        self.assertEqual(info["promoted_occluded_texts"], 1)
        fixed_root = ET.parse(fixed).getroot()
        t1 = fixed_root.find(".//mxCell[@id='t1']")
        self.assertIn("rotation=-90;", t1.get("style"))
        g1 = t1.find("mxGeometry")
        self.assertAlmostEqual(float(g1.get("x")), -5.17, places=2)
        self.assertAlmostEqual(float(g1.get("y")), 557.4, places=2)
        self.assertAlmostEqual(float(g1.get("width")), 54.34, places=2)
        self.assertAlmostEqual(float(g1.get("height")), 27.0, places=2)
        t2 = fixed_root.find(".//mxCell[@id='t2']")
        self.assertEqual(t2.get("parent"), "1")
        g2 = t2.find("mxGeometry")
        self.assertAlmostEqual(float(g2.get("x")), 30.0, places=2)
        self.assertAlmostEqual(float(g2.get("y")), 70.0, places=2)

        post_vis = eu.check_drawio_visibility(
            fixed, (400.0, 700.0), svg_path=svg_path, render_fn=paint_all
        )
        self.assertEqual(post_vis["status"], "CHECKS_CLEAR", post_vis)
        self.assertEqual(post_vis["structural_issues"], [])

        # Strictly idempotent on re-run
        info2 = eu.repair_drawio(svg_path, fixed, fixed)
        self.assertEqual(info2["rotations_restored"], 0)
        g1_again = ET.parse(fixed).getroot().find(".//mxCell[@id='t1']/mxGeometry")
        self.assertAlmostEqual(float(g1_again.get("width")), 54.34, places=2)
        self.assertAlmostEqual(float(g1_again.get("height")), 27.0, places=2)

    def test_check_drawio_visibility_visible_vs_occluded_and_groups(self):
        drawio_path = self.root / "vis.drawio"
        drawio_path.write_text(
            '<mxfile><diagram><mxGraphModel><root>'
            '<mxCell id="0"/><mxCell id="1" parent="0"/>'
            '<mxCell id="grp" value="" style="group" vertex="1" parent="1">'
            '<mxGeometry x="100" y="50" width="200" height="100" as="geometry"/></mxCell>'
            '<mxCell id="ok" value="Visible" style="text;html=0;" vertex="1" parent="grp">'
            '<mxGeometry x="10" y="10" width="80" height="24" as="geometry"/></mxCell>'
            '<mxCell id="hid" value="Hidden" style="text;html=0;" vertex="1" parent="1">'
            '<mxGeometry x="10" y="160" width="80" height="24" as="geometry"/></mxCell>'
            '</root></mxGraphModel></diagram></mxfile>',
            encoding="utf-8",
        )

        def mock_render(xml_str, size):
            w, h = int(size[0]), int(size[1])
            im = Image.new("RGB", (w, h), (255, 255, 255))
            dr = ImageDraw.Draw(im)
            root = ET.fromstring(xml_str)
            # Only paint ink for 'Visible' at its grouped absolute coords (110, 60)
            ok_el = root.find(".//mxCell[@id='ok']")
            if ok_el is not None and ok_el.get("value"):
                dr.rectangle([115, 65, 165, 78], fill=(10, 20, 30))
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            return buf.getvalue()

        res = eu.check_drawio_visibility(drawio_path, (360.0, 220.0), render_fn=mock_render)
        self.assertEqual(res["status"], "REVIEW")
        self.assertEqual(res["labels_checked"], 2)
        self.assertEqual(res["empty_labels"], ["Hidden"])
        ok_rec = next(r for r in res["labels"] if r["id"] == "ok")
        self.assertGreater(ok_rec["visible_pixels"], 50)
        self.assertEqual(ok_rec["bounds"][:2], [110.0, 60.0])

    def test_bundle_svg_images_fonts_and_traversal_guard(self):
        assets = self.root / "assets"
        (assets / "photo").mkdir(parents=True)
        (assets / "fonts").mkdir(parents=True)
        img_path = assets / "photo" / "sample.png"
        Image.new("RGB", (24, 16), (30, 120, 180)).save(img_path)
        font_path = assets / "fonts" / "dummy.ttf"
        font_path.write_bytes(b"\x00\x01\x00\x00FAKEFONTBYTES123456")

        svg_path = self.root / "linked.svg"
        svg_path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="80">'
            '<defs><style>@font-face{font-family:F;src:url(\'assets/fonts/dummy.ttf\');}</style></defs>'
            '<image id="im1" href="assets/photo/sample.png" width="24" height="16"/>'
            '<text x="10" y="60">See url(foo) literal text</text>'
            '</svg>',
            encoding="utf-8",
        )
        dst = self.root / "standalone.svg"
        info = eu.bundle_svg(svg_path, dst)
        self.assertEqual(info["embedded_images"], 1)
        self.assertEqual(info["embedded_fonts"], 1)
        packed = dst.read_text(encoding="utf-8")
        self.assertIn("data:image/png;base64,", packed)
        self.assertIn("data:font/ttf;base64,", packed)
        self.assertIn('data-bundled-from="assets/photo/sample.png"', packed)
        self.assertIn("See url(foo) literal text", packed)
        self.assertNotIn('href="assets/photo/sample.png"', packed)

        # Overwrite protection
        with self.assertRaises(ValueError):
            eu.bundle_svg(svg_path, svg_path)

        # Traversal protection
        bad_svg = self.root / "sub" / "bad.svg"
        bad_svg.parent.mkdir()
        bad_svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><image href="../assets/photo/sample.png"/></svg>', encoding="utf-8")
        with self.assertRaises(ValueError):
            eu.bundle_svg(bad_svg, self.root / "sub" / "out.svg")

    def test_pdf_version_compat_and_audit_pdf_script_split(self):
        src_pdf = self.root / "src.pdf"
        with fitz.open() as doc:
            page = doc.new_page(width=400, height=200)
            page.insert_font(fontname="BodyFont", fontbuffer=fitz.Font("helv").buffer)
            # Body 10 pt + subscript 5.4 pt on same line
            page.insert_text((30, 60), "Velocity q", fontsize=10.0, fontname="BodyFont")
            page.insert_text((76, 62.5), "min", fontsize=5.4, fontname="BodyFont")
            doc.save(src_pdf)

        scaled = self.root / "scaled.pdf"
        ver = cli.scale_pdf_to_width_mm(src_pdf, scaled, 141.11, pdf_version="1.5")
        self.assertEqual(ver, "1.5")
        qa = cli.audit_pdf(scaled, target_width_mm=141.11, min_latin_pt=6.5, max_pdf_version="1.5")
        self.assertEqual(qa["pdf_version"], "1.5")
        self.assertTrue(qa["latex_pdf_compat"])
        self.assertTrue(qa["pub_qa_pass"], qa["pub_qa_issues"])
        self.assertGreaterEqual(qa["min_latin_body_pt"], 9.5)
        self.assertAlmostEqual(qa["min_latin_script_pt"], 5.4, delta=0.2)

        # Explicitly demanding a high script floor must still catch small subscripts
        qa_strict = cli.audit_pdf(scaled, min_latin_pt=6.5, min_script_pt=6.0)
        self.assertFalse(qa_strict["pub_qa_pass"])
        self.assertTrue(any("min_latin_script_pt" in s for s in qa_strict["pub_qa_issues"]))

        # Subscript split onto its own PyMuPDF line (dy=4.5pt) must still be classified as script
        split_pdf = self.root / "split_sub.pdf"
        with fitz.open() as doc:
            p = doc.new_page(width=300, height=150)
            p.insert_font(fontname="F", fontbuffer=fitz.Font("helv").buffer)
            p.insert_text((30, 50), "R / R", fontsize=10.0, fontname="F")
            p.insert_text((56, 54.5), "max", fontsize=5.2, fontname="F")
            doc.save(split_pdf)
        qa_split = cli.audit_pdf(split_pdf, min_latin_pt=6.5)
        self.assertTrue(qa_split["pub_qa_pass"], qa_split["pub_qa_issues"])
        self.assertAlmostEqual(qa_split["min_latin_script_pt"], 5.2, delta=0.2)

        # Catalog /Version /1.7 overrides a %PDF-1.4 header (ISO 32000-1 §7.7.2)
        sneaky_pdf = self.root / "sneaky_ver.pdf"
        with fitz.open() as doc:
            p = doc.new_page(width=200, height=100)
            p.insert_text((20, 40), "Hi")
            doc.xref_set_key(doc.pdf_catalog(), "Version", "/1.7")
            doc.save(sneaky_pdf, use_objstms=0)
        raw_bytes = sneaky_pdf.read_bytes()
        sneaky_pdf.write_bytes(b"%PDF-1.4" + raw_bytes[8:])
        self.assertEqual(eu.pdf_version_of(sneaky_pdf), "1.7")
        qa_ver = cli.audit_pdf(sneaky_pdf, max_pdf_version="1.5")
        self.assertFalse(qa_ver["pub_qa_pass"])
        self.assertTrue(any("pdf_version=1.7" in s for s in qa_ver["pub_qa_issues"]))

    def test_contact_sheet_grayscale_hide_text_and_side_by_side(self):
        pdf = self.root / "sample.pdf"
        with fitz.open() as doc:
            p = doc.new_page(width=300, height=180)
            p.draw_rect(fitz.Rect(20, 20, 120, 100), color=(0.8, 0.1, 0.1), fill=(0.9, 0.2, 0.2))
            p.insert_text((150, 90), "VISIBLE LABEL", fontsize=18)
            doc.save(pdf)

        # Hide-text strips text pixels while preserving the red rectangle
        hidden_im = eu.render_pdf_without_text(pdf, dpi=150)
        arr = np.asarray(hidden_im)
        # Red box region must retain red color
        red_patch = arr[60:150, 60:180]
        self.assertGreater(float(red_patch[:, :, 0].mean() - red_patch[:, :, 2].mean()), 80.0)
        # Text region on the right must now be pure white
        txt_patch = arr[120:220, 300:580]
        self.assertGreater(float(txt_patch.min()), 250.0)

        # 3-way side-by-side sheet via CLI helper
        out_sheet = self.root / "sheet.png"
        args = cli.build_parser().parse_args([
            "contact-sheet", "--inputs", str(pdf), "--dpi", "120",
            "--grayscale", "--hide-text", "--side-by-side", "--output", str(out_sheet),
        ])
        self.assertEqual(cli.cmd_contact_sheet(args), 0)
        with Image.open(out_sheet) as im:
            # 3 columns * 1500 + 4 * 28 = 4612 px wide
            self.assertEqual(im.width, 4612)
            # Middle panel (grayscale) must have R == G == B
            mid_tile = np.asarray(im)[120:320, 1600:2000]
            self.assertTrue(np.array_equal(mid_tile[:, :, 0], mid_tile[:, :, 1]))
            self.assertTrue(np.array_equal(mid_tile[:, :, 1], mid_tile[:, :, 2]))


class PlottingPrimitivesTests(unittest.TestCase):
    def test_all_primitives_render_valid_svg_and_validate_inputs(self):
        c = kit.JournalCanvas(height=540, width=1000, venue="ieee_double")
        ax = c.mini_axes(
            "ax1", 80, 60, 320, 160,
            xlim=(0, 10), ylim=(-1, 1),
            xticks=[0, 5, 10], yticks=[-1, 0, 1],
            xlabel="Time {i:t}", ylabel="State {i:x}", title="Response",
            zero_line_y=True, bg="#F8FAFC",
        )
        self.assertAlmostEqual(ax.map_x(5.0), 240.0)
        self.assertAlmostEqual(ax.map_y(0.0), 140.0)
        c.plot_band(ax, [0, 5, 10], [-0.4, -0.2, -0.3], [0.4, 0.5, 0.3])
        c.plot_line(ax, [0, 5, 10], [0.0, 0.4, 0.1], smooth=True, halo_color="#FFFFFF", markers="circle")
        c.plot_line(ax, [0, 5, 10], [0.2, 0.2, -0.2], step=True, dash="6 4")
        c.colorbar("cb1", 80, 300, 320, 14, ["#15569A", "#FFFFFF", "#A5351A"], vmin_label="-1", vmax_label="1", center_tick=True)
        c.scale_bar("sb1", 80, 370, 90, label="20 m", end_ticks=8)
        c.legend_row("leg1", 80, 430, [
            {"kind": "line", "color": "#15569A", "label": "Mean"},
            {"kind": "line_marker", "color": "#A5351A", "dash": "5 3", "label": "Target"},
            {"kind": "dot", "color": "#006F65", "label": "Obs"},
            {"kind": "box", "color": "#111827", "fill": "#B8EAD8", "label": "CI"},
            {"kind": "triangle", "color": "#111827", "label": "Mark"},
        ])
        c.callout_leader("cl1", (450, 120), (490, 90), (530, 90), text="Peak", dot_r=4)
        c.matrix_heatmap("hm1", 560, 80, [[-0.5, 0.0, 0.6], [0.2, -0.3, 0.4]], title="{i:W}_{0}")

        root = ET.fromstring(c.to_svg())
        self.assertGreater(len(root.findall(".//{*}text")), 10)
        self.assertGreater(len(root.findall(".//{*}polyline")), 2)

        # Validation edge cases
        with self.assertRaises(ValueError):
            c.mini_axes("bad", 0, 0, 100, 100, xlim=(1, 1))
        with self.assertRaises(ValueError):
            c.plot_line(ax, [1.0], [2.0])
        with self.assertRaises(ValueError):
            c.plot_band(ax, [0, 1], [0], [1, 1])
        with self.assertRaises(ValueError):
            c.matrix_heatmap("badm", 0, 0, [[1, 2], [3]])

    def test_method_plates_no_unicode_superscript_fallback(self):
        for name in ("scene", "control", "evidence", "lora"):
            canvas = getattr(plates, "build_" + name)()
            if hasattr(canvas, "_plot_dir"):
                self.addCleanup(canvas._plot_dir.cleanup)
            svg = canvas.to_svg()
            for bad_char in ("²", "⁺", "ᵀ"):
                self.assertNotIn(bad_char, svg, f"Unicode superscript {bad_char!r} found in {name}")


class VisualReviewV13Tests(unittest.TestCase):
    def setUp(self):
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)

    def test_text_only_boxes_catches_varied_sizes_and_clears_visual_plots(self):
        # 4 text-only boxes with intentionally different widths (repeated_cards misses these!)
        clutter_pdf = self.root / "clutter.pdf"
        with fitz.open() as doc:
            p = doc.new_page(width=600, height=340)
            specs = [
                (20, 20, 210, 130),
                (250, 20, 560, 130),
                (20, 170, 320, 300),
                (350, 170, 580, 300),
            ]
            for x0, y0, x1, y1 in specs:
                p.draw_rect(fitz.Rect(x0, y0, x1, y1), color=(0.1, 0.2, 0.3), fill=(0.94, 0.97, 0.99))
                p.insert_text((x0 + 14, y0 + 36), "Controller Module Stage")
                p.insert_text((x0 + 14, y0 + 66), "Computes nominal update")
                p.insert_text((x0 + 14, y0 + 96), "Applies safety bounds")
            doc.save(clutter_pdf)
        out = vr.analyze(clutter_pdf, "control")
        self.assertIn("text_only_boxes", _codes(out))
        self.assertGreaterEqual(len(out["metrics"]["text_only_boxes"]), 4)
        self.assertEqual(out["status"], "REVIEW")

        # Same 4 boxes, now each contains a real embedded vector curve + axes
        visual_pdf = self.root / "visual.pdf"
        with fitz.open() as doc:
            p = doc.new_page(width=600, height=340)
            for x0, y0, x1, y1 in specs:
                p.draw_rect(fitz.Rect(x0, y0, x1, y1), color=(0.1, 0.2, 0.3), fill=(0.94, 0.97, 0.99))
                p.insert_text((x0 + 14, y0 + 28), "Controller Module")
                p.insert_text((x0 + 14, y0 + 48), "State trace")
                # Axes + polyline plot inside the box
                p.draw_polyline([(x0 + 20, y0 + 60), (x0 + 20, y1 - 15), (x1 - 20, y1 - 15)])
                p.draw_polyline([(x0 + 22, y1 - 20), (x0 + 60, y0 + 85), (x0 + 110, y0 + 70), (x1 - 25, y0 + 75)])
            doc.save(visual_pdf)
        out_vis = vr.analyze(visual_pdf, "control")
        self.assertEqual(out_vis["metrics"]["text_only_boxes"], [])
        self.assertNotIn("text_only_boxes", _codes(out_vis))

        # AI-style cards with rounded header pills (4 lines + 4 Beziers = 8 items) must STILL be flagged
        chrome_pdf = self.root / "rounded_chrome.pdf"
        with fitz.open() as doc:
            p = doc.new_page(width=600, height=340)
            for x0, y0, x1, y1 in specs:
                p.draw_rect(fitz.Rect(x0, y0, x1, y1), color=(0.1, 0.2, 0.3), fill=(0.95, 0.97, 0.99))
                sh = p.new_shape()
                r = 6
                hx0, hy0, hx1, hy1 = x0 + 8, y0 + 8, x1 - 8, y0 + 34
                sh.draw_line((hx0 + r, hy0), (hx1 - r, hy0))
                sh.draw_bezier((hx1 - r, hy0), (hx1, hy0), (hx1, hy0), (hx1, hy0 + r))
                sh.draw_line((hx1, hy0 + r), (hx1, hy1 - r))
                sh.draw_bezier((hx1, hy1 - r), (hx1, hy1), (hx1, hy1), (hx1 - r, hy1))
                sh.draw_line((hx1 - r, hy1), (hx0 + r, hy1))
                sh.draw_bezier((hx0 + r, hy1), (hx0, hy1), (hx0, hy1), (hx0, hy1 - r))
                sh.draw_line((hx0, hy1 - r), (hx0, hy0 + r))
                sh.draw_bezier((hx0, hy0 + r), (hx0, hy0), (hx0, hy0), (hx0 + r, hy0))
                sh.finish(fill=(0.8, 0.9, 0.95), color=None, closePath=True)
                sh.commit()
                p.insert_text((x0 + 16, y0 + 25), "Stage Header")
                p.insert_text((x0 + 16, y0 + 62), "Computes nominal update")
                p.insert_text((x0 + 16, y0 + 92), "Applies safety bounds")
            doc.save(chrome_pdf)
        out_chrome = vr.analyze(chrome_pdf, "control")
        self.assertIn("text_only_boxes", _codes(out_chrome))
        self.assertGreaterEqual(len(out_chrome["metrics"]["text_only_boxes"]), 4)

    def test_prose_units_english_labels_with_symbols_vs_pure_equations(self):
        self.assertEqual(vr.prose_units("5 × 5 window"), 2)
        self.assertEqual(vr.prose_units("13 × 13 peak window"), 4)
        self.assertEqual(vr.prose_units("Step at k = 34"), 4)
        self.assertEqual(vr.prose_units("At k = 34"), 2)
        self.assertEqual(vr.prose_units("In x = 5"), 2)
        self.assertEqual(vr.prose_units("ALL = TOP BOX"), 6)
        self.assertEqual(vr.prose_units("u* = arg min J(u)"), 0)
        self.assertEqual(vr.prose_units("R = det M − 0.04 tr² M"), 0)
        self.assertEqual(vr.prose_units("y = W0x + BAx"), 0)
        self.assertEqual(vr.prose_units("QK = 0.5 / 2"), 0)
        self.assertEqual(vr.prose_units("d_min ≤ d ≤ d_max"), 0)

    def test_bezier_crossing_and_white_pill_mask_order(self):
        def make_curve_pdf(name, mask_mode):
            path = self.root / f"{name}.pdf"
            with fitz.open() as doc:
                p = doc.new_page(width=400, height=200)
                if mask_mode == "before":
                    p.draw_rect(fitz.Rect(70, 74, 240, 102), fill=(1, 1, 1), color=None)
                p.draw_bezier((30, 88), (110, 84), (210, 92), (310, 88), width=1.5)
                if mask_mode == "after":
                    p.draw_rect(fitz.Rect(70, 74, 240, 102), fill=(1, 1, 1), color=None)
                p.insert_text((80, 92), "Curved crossing label", fontsize=12)
                doc.save(path)
            return path

        self.assertIn("line_through_label", _codes(vr.analyze(make_curve_pdf("raw", "none"), "scene")))
        self.assertNotIn("line_through_label", _codes(vr.analyze(make_curve_pdf("masked", "after"), "scene")))
        self.assertIn("line_through_label", _codes(vr.analyze(make_curve_pdf("wrong_order", "before"), "scene")))

        # PyMuPDF ("qu", Quad) drawing items (e.g. rotated rectangles / diamonds) must never crash crossings()
        quad_pdf = self.root / "quad.pdf"
        with fitz.open() as doc:
            p = doc.new_page(width=400, height=200)
            p.draw_quad(fitz.Quad((100, 40), (180, 90), (20, 90), (100, 140)), color=(0.1, 0.2, 0.3), width=1.5)
            p.insert_text((70, 94), "Decision gate", fontsize=12)
            doc.save(quad_pdf)
        out_quad = vr.analyze(quad_pdf, "scene")
        self.assertEqual(out_quad["status"], "CHECKS_CLEAR")

    def test_aspect_ratio_shift_flagged(self):
        ref_img = self.root / "wide.png"
        Image.new("RGB", (400, 160), (255, 255, 255)).save(ref_img)
        style_path = self.root / "style.json"
        vr.learn(SimpleNamespace(input=ref_img, output=style_path, profile="scene", note=None))

        tall_pdf = self.root / "tall.pdf"
        with fitz.open() as doc:
            p = doc.new_page(width=200, height=320)
            p.insert_text((20, 40), "Short label")
            doc.save(tall_pdf)
        out = vr.analyze(tall_pdf, "scene", reference=style_path)
        self.assertIn("aspect_shift", _codes(out))

    def test_unified_evidence_schema_and_svg_plan_crosscheck(self):
        plan_data = {
            "profile": "evidence",
            "claim": "Measured observation and published comparison.",
            "reading_order": "Left to right.",
            "focus": "Core seabed texture.",
            "panels": [
                {
                    "id": "a",
                    "role": "object",
                    "claim": "Field image",
                    "visible": "Texture visible",
                    "features": "Nodules",
                    "view": "Top-down",
                    "interfaces": "Frame",
                    "assets": [
                        {
                            "kind": "reused",
                            "source_url": "https://doi.org/10.1000/demo",
                            "source_panel": "Fig. 2a",
                            "credit": "Author 2025",
                            "license": "CC BY 4.0",
                            "changes": "Cropped",
                            "source_checked": True,
                            "reuse_checked": True,
                            "file": "panel_a.png",
                        }
                    ],
                },
                {
                    "id": "b",
                    "role": "result",
                    "claim": "Measured depth",
                    "visible": "Profile",
                    "assets": [
                        {
                            "kind": "measured",
                            "source": "Cruise log",
                            "conditions": "4100 m depth",
                            "source_checked": True,
                        }
                    ],
                },
            ],
        }
        plan_path = self.root / "plan.json"
        plan_path.write_text(json.dumps(plan_data), encoding="utf-8")

        good_svg = self.root / "good.svg"
        good_svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"><image href="assets/reused/panel_a.png" data-origin="reused"/></svg>',
            encoding="utf-8",
        )
        self.assertEqual(vr.check_plan(plan_path, svg_path=good_svg, pdf_panels=["a", "b"])["status"], "CHECKS_CLEAR")

        # Standalone base64 SVG from bundle_svg must still pass plan cross-check
        img_dir = self.root / "assets" / "reused"
        img_dir.mkdir(parents=True)
        Image.new("RGB", (16, 16), (10, 20, 30)).save(img_dir / "panel_a.png")
        standalone_svg = self.root / "good.standalone.svg"
        eu.bundle_svg(good_svg, standalone_svg)
        self.assertEqual(vr.check_plan(plan_path, svg_path=standalone_svg, pdf_panels=["a", "b"])["status"], "CHECKS_CLEAR")

        # Undeclared generated image in SVG must BLOCK (even without data-origin attr)
        sneak_svg = self.root / "sneak.svg"
        sneak_svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg">'
            '<image href="assets/reused/panel_a.png" data-origin="reused"/>'
            '<image href="assets/generated/fake.png"/>'
            '</svg>',
            encoding="utf-8",
        )
        out_gen = vr.check_plan(plan_path, svg_path=sneak_svg, pdf_panels=[])
        self.assertEqual(out_gen["status"], "BLOCK")
        self.assertIn("undeclared_generated_image", _codes(out_gen))
        self.assertIn("plan_panel_mismatch", _codes(out_gen))


class ReviewFiguresV13Tests(unittest.TestCase):
    def setUp(self):
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)

    def test_inline_equation_number_caption_refs_and_chinese_range(self):
        fig_pdf = self.root / "fig.pdf"
        paper_pdf = self.root / "paper.pdf"
        with fitz.open() as doc:
            p = doc.new_page()
            p.insert_text((50, 50), "(a) Input\n(b) Control")
            doc.save(fig_pdf)
        with fitz.open() as doc:
            p = doc.new_page()
            p.insert_text(
                (50, 50),
                "(a) Input\n(b) Control\n"
                "Fig. 9. Fig. 9(a) input; Fig. 9(b) control, see Eq. (4)-Eq. (7).\n"
                "See Eq. (4)\n"
                "p(z) = k z^n   (4)\n"
                "where z is sinkage depth.\n"
                "u = argmin J(u)   (7)\n"
                "where J is barrier objective.",
            )
            doc.save(paper_pdf)

        spec = {
            "manuscript": "paper.pdf",
            "equations": {"sinkage": "where z is sinkage depth", "cbf": "where J is barrier objective"},
            "figures": [
                {
                    "id": "Fig. 9",
                    "page": 1,
                    "pdf": "fig.pdf",
                    "caption_start": "Fig. 9.",
                    "caption_end": "Eq. (7).",
                    "caption_equation_refs": [["sinkage", "cbf"]],
                }
            ],
        }
        spec_path = self.root / "spec.json"
        spec_path.write_text(json.dumps(spec), encoding="utf-8")
        res = rf.review(spec_path)
        self.assertEqual(res["status"], "CHECKS_CLEAR", res["findings"])
        self.assertEqual(res["figures"][0]["caption_equation_refs"], [["4", "7"]])

        # Verify Chinese & English range syntax 式(4)至式(7), Eq. (4) to (7), and 图9(a)
        self.assertEqual(rf.EQ_REF.findall(rf.compact("见式（4）至式（7）")), [("4", "7")])
        self.assertEqual(rf.EQ_REF.findall(rf.compact("See Eq. (4) to (7)")), [("4", "7")])
        self.assertEqual(rf._panel_letters(rf.compact("见图 9(a) 与图 9(b)")), ["a", "b"])

        # English citations (2024) and mid-sentence refs must NOT match as equation definitions,
        # while displayed equations with trailing comma punctuation ("a = b ∧ c, (12)") MUST match.
        en_sample = (
            "As reported by Smith et al. (2024)\n"
            "and shown in Eq. (4) and (5)\n"
            "and Eq. (4), (6)\n"
            "where x = 1   (1)\n"
            "apermit = a1 ∧ a2, (12)\n"
            "next."
        )
        self.assertEqual([n for n, _, _ in rf._find_eq_numbers(en_sample)], ["1", "12"])

        # review_figures.check_drawio must work on rotated rich-text labels repaired into html=1
        svg_rot = self.root / "rot.svg"
        svg_rot.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 200" width="300" height="200">'
            '<text x="30" y="100" transform="rotate(-90 30 100)">State <tspan font-style="italic">x</tspan></text>'
            '</svg>',
            encoding="utf-8",
        )
        dio_rot = self.root / "rot.drawio"
        dio_rot.write_text(
            '<mxfile><diagram><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
            '<mxCell id="t1" value="State x" style="text;html=0;rotation=-90;" vertex="1" parent="1">'
            '<mxGeometry x="10" y="80" width="60" height="20" as="geometry"/></mxCell>'
            '</root></mxGraphModel></diagram></mxfile>',
            encoding="utf-8",
        )
        dio_rot_fixed = self.root / "rot_fixed.drawio"
        eu.repair_drawio(svg_rot, dio_rot, dio_rot_fixed)
        rot_issues = []
        rf.check_drawio(svg_rot, dio_rot_fixed, lambda sev, code, det: rot_issues.append((sev, code, det)))
        self.assertEqual(rot_issues, [])

        # Mismatched caption equation ref must BLOCK
        spec["figures"][0]["caption_equation_refs"] = [["cbf", "sinkage"]]
        spec_path.write_text(json.dumps(spec), encoding="utf-8")
        res_bad = rf.review(spec_path)
        self.assertEqual(res_bad["status"], "BLOCK")
        self.assertIn("caption_equation_mismatch", _codes(res_bad))

    def test_nature_style_panels_and_unified_manifest_aliases(self):
        fig_pdf = self.root / "nat.pdf"
        paper_pdf = self.root / "nat_paper.pdf"
        with fitz.open() as doc:
            p = doc.new_page()
            p.insert_text((50, 50), "a Synthetic terrain\nb Replanned route")
            doc.save(fig_pdf)
        with fitz.open() as doc:
            p = doc.new_page()
            p.insert_text(
                (50, 50),
                "a Synthetic terrain\nb Replanned route\n"
                "Fig. 1 |\nPath planning (e.g. fast, i.e. online). a, Terrain map. b, Optimal route.",
            )
            doc.save(paper_pdf)

        spec = {
            "manuscript": "nat_paper.pdf",
            "figures": [
                {
                    "id": "Fig. 1",
                    "page": 1,
                    "pdf": "nat.pdf",
                    "caption_start": "Fig. 1 | Path planning",
                    "caption_end": "Optimal route.",
                }
            ],
        }
        spec_path = self.root / "spec.json"
        spec_path.write_text(json.dumps(spec), encoding="utf-8")
        res = rf.review(spec_path)
        self.assertEqual(res["status"], "CHECKS_CLEAR", res["findings"])
        self.assertEqual(res["figures"][0]["panels"], ["a", "b"])

        # Unified manifest aliases
        item = {
            "kind": "paper",
            "claim": "Published terrain view",
            "sha256": "abc",
            "target_figures": ["Fig. 1"],
            "attribution": "Author 2025",
            "source": "https://doi.org/10.1000/x",
            "panel": "2a",
            "source_title": "Study Title",
            "resolved_title": "Study Title",
            "terms": "CC BY 4.0",
            "credit": "Author 2025 CC BY 4.0",
            "changes": "None",
            "claim_supported": True,
            "verified": True,
            "rights_checked": True,
        }
        self.assertEqual(rf.evidence_gaps(item), [])
        item["verified"] = False
        self.assertIn("source_checked", rf.evidence_gaps(item))

    def test_cli_bundle_svg_and_repair_drawio_protect_sources(self):
        img = self.root / "pic.png"
        Image.new("RGB", (16, 16), (10, 20, 30)).save(img)
        svg = self.root / "in.svg"
        svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
            '<image href="pic.png" width="16" height="16"/></svg>',
            encoding="utf-8",
        )
        tool = [sys.executable, str(SKILL / "scripts" / "figure_cli.py")]

        # Must refuse overwriting source SVG
        res_bad = subprocess.run(
            tool + ["bundle-svg", "--svg", str(svg), "--dest", str(svg), "--output", str(self.root / "b.json")],
            capture_output=True, text=True,
        )
        self.assertEqual(res_bad.returncode, 1)

        # Clean run
        dest_svg = self.root / "packed.svg"
        rep_json = self.root / "b.json"
        res_ok = subprocess.run(
            tool + ["bundle-svg", "--svg", str(svg), "--dest", str(dest_svg), "--output", str(rep_json)],
            capture_output=True, text=True,
        )
        self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
        self.assertTrue(dest_svg.is_file())
        self.assertEqual(json.loads(rep_json.read_text("utf-8"))["embedded_images"], 1)

        # repair-drawio must refuse --out-png overwriting --reference-png
        dio = self.root / "in.drawio"
        dio.write_text("<mxfile><diagram><mxGraphModel><root><mxCell id='0'/><mxCell id='1' parent='0'/>"
                       "</root></mxGraphModel></diagram></mxfile>", encoding="utf-8")
        res_png_guard = subprocess.run(
            tool + [
                "repair-drawio", "--svg", str(svg), "--drawio", str(dio),
                "--dest", str(self.root / "out.drawio"),
                "--reference-png", str(img), "--out-png", str(img),
                "--output", str(self.root / "r.json"),
            ],
            capture_output=True, text=True,
        )
        self.assertEqual(res_png_guard.returncode, 1)

    def test_example_plans_match_method_plates_panels_assets_and_object_ids(self):
        examples = SKILL / "examples"

        # 1. scene_plan.json matches 4-panel method-scene SVG & labels
        sc = plates.build_scene()
        self.addCleanup(sc._plot_dir.cleanup)
        scene_svg = self.root / "scene.svg"
        scene_svg_text = sc.to_svg()
        scene_svg.write_text(scene_svg_text, encoding="utf-8")
        self.assertNotIn("Grid units", scene_svg_text)
        self.assertIn("Path length (cells)", scene_svg_text)
        self.assertIn("Δ", scene_svg_text)
        # Ensure (c) vertical Update arrow at x=1097 is solid (not dashed)
        scene_root = ET.fromstring(scene_svg_text)
        update_paths = [
            el for el in scene_root.iter()
            if el.tag.endswith("}path") and "1097" in (el.get("d") or "")
        ]
        self.assertTrue(update_paths)
        for up in update_paths:
            self.assertIn(up.get("stroke-dasharray"), (None, "", "none"))

        scene_plan = json.loads((examples / "scene_plan.json").read_text("utf-8"))
        self.assertEqual([p["id"] for p in scene_plan["panels"]], ["a", "b", "c", "d"])
        sc_check = vr.check_plan(
            examples / "scene_plan.json",
            svg_path=scene_svg,
            pdf_panels=["a", "b", "c", "d"],
        )
        self.assertEqual(sc_check["status"], "CHECKS_CLEAR", sc_check["findings"])

        # A stale single-panel 'example' plan paired with a multi-panel PDF must trigger plan_panel_mismatch
        stale_single = json.loads(json.dumps(scene_plan))
        stale_single["panels"] = [dict(stale_single["panels"][0], id="example")]
        stale_path = self.root / "stale_scene_plan.json"
        stale_path.write_text(json.dumps(stale_single), encoding="utf-8")
        self.assertIn(
            "plan_panel_mismatch",
            _codes(vr.check_plan(stale_path, pdf_panels=["a", "b", "c", "d"])),
        )

        # 2. evidence_plan.json matches 3-panel method-evidence SVG & repeated object_id
        ev = plates.build_evidence()
        ev_svg = self.root / "evidence.svg"
        ev_svg.write_text(ev.to_svg(), encoding="utf-8")
        ev_plan = json.loads((examples / "evidence_plan.json").read_text("utf-8"))
        self.assertEqual([p["id"] for p in ev_plan["panels"]], ["a", "b", "c"])
        cam_panels = [
            p["id"] for p in ev_plan["panels"]
            if any(a.get("object_id") == "camera" for a in p["assets"])
        ]
        self.assertEqual(cam_panels, ["a", "c"])
        ev_check = vr.check_plan(
            examples / "evidence_plan.json",
            svg_path=ev_svg,
            pdf_panels=["a", "b", "c"],
        )
        self.assertEqual(ev_check["status"], "CHECKS_CLEAR", ev_check["findings"])

        # Missing the second camera.png placement in SVG must trigger plan_svg_asset_mismatch
        one_cam_svg = self.root / "one_camera.svg"
        one_cam_svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg">'
            '<image href="assets/photo/camera.png" data-origin="photo"/></svg>',
            encoding="utf-8",
        )
        self.assertIn(
            "plan_svg_asset_mismatch",
            _codes(vr.check_plan(examples / "evidence_plan.json", svg_path=one_cam_svg)),
        )

        # Mutating panel (c)'s camera variant must trigger identity_drift
        drifted = json.loads(json.dumps(ev_plan))
        drifted["panels"][2]["assets"][0]["variant"] = "different.camera"
        drift_path = self.root / "evidence_drift.json"
        drift_path.write_text(json.dumps(drifted), encoding="utf-8")
        self.assertIn("identity_drift", _codes(vr.check_plan(drift_path)))

        # 3. method-control includes explicit residual ticks and r = 0.24 target label
        ctrl_svg = plates.build_control().to_svg()
        self.assertIn("−0.085", ctrl_svg)
        self.assertIn("= 0.24", ctrl_svg)


if __name__ == "__main__":
    unittest.main()
