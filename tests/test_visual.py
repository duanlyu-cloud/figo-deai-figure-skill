"""Reference transfer, real PDF metrics and evidence workflow. No network, manuscript or renderer."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import pymupdf as fitz
from PIL import Image

SKILL = Path(__file__).resolve().parents[1] / "skills" / "my-journal-figure-skill"
sys.path.insert(0, str(SKILL / "scripts"))
import figure_cli as cli
import visual_review as vr

EXAMPLES = SKILL / "examples"


def codes(result):
    return {item["code"] for item in result["findings"]}


class VisualTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.style_path = self.root / "style.json"
        self.plan = json.loads((EXAMPLES / "scene_plan.json").read_text("utf8"))
        self.panel = self.plan["panels"][0]

    def make(self, name="one", body="Input and response", n=1, size=12, graphic=False, crossing=False):
        path = self.root / (name+".pdf")
        with fitz.open() as doc:
            page = doc.new_page(width=500, height=300)
            if n:
                page.insert_font(fontname="TestFont", fontbuffer=fitz.Font("helv").buffer)
            for i in range(n):
                page.insert_text((35, 30+i*23), body, fontsize=size, fontname="TestFont")
            if graphic:
                page.insert_image(fitz.Rect(0, 0, 500, 300), filename=str(EXAMPLES/"data/camera.png"),
                                  keep_proportion=False)
            if crossing:
                page.draw_line((10, 26), (245, 26), width=1)
            doc.save(path)
        return path

    def save(self):
        path = self.root / "plan.json"
        path.write_text(json.dumps(self.plan), encoding="utf8")
        return path

    def test_read_reference_without_saving_input(self):
        ref = self.root / "PRIVATE_NAME.png"
        image = Image.new("RGBA", (300, 100), (0, 0, 0, 0))
        image.paste((200, 60, 20, 255), (0, 0, 100, 100))
        image.save(ref)
        args = SimpleNamespace(input=ref, output=self.style_path, profile="scene", note=["Matched views"])
        self.assertEqual(vr.learn(args), 0)
        raw = args.output.read_text("utf8")
        data = json.loads(raw)
        self.assertNotIn(ref.name, raw)
        self.assertEqual(data["notes"], args.note)
        self.assertEqual(len(data["layout"]["grid"]), 9)
        self.assertAlmostEqual(data["layout"]["white_share"], 2/3, places=3)
        self.assertEqual(data["layout"]["accents"][0], "#C83C14")
        with self.assertRaises(ValueError):
            vr.learn(args)
        self.assertEqual(raw, args.output.read_text("utf8"))

    def test_reference_matches_same_pdf_and_flags_other_profile(self):
        pdf = self.make()
        vr.learn(SimpleNamespace(input=pdf, output=self.style_path, profile="scene", note=None))
        hit = vr.analyze(pdf, "scene", reference=self.style_path)
        self.assertEqual(hit["comparison"]["deltas"]["grid_mean_difference"], 0)
        self.assertEqual(hit["status"], "CHECKS_CLEAR")
        self.assertIn("profile_mismatch", codes(vr.analyze(pdf, "control", reference=self.style_path)))

    def test_wrong_inputs_are_rejected(self):
        with fitz.open() as doc:
            doc.new_page()
            doc.new_page()
            doc.save(self.root/"two.pdf")
        with self.assertRaises(ValueError):
            vr.analyze(self.root/"two.pdf", "control")
        pdf = self.make()
        for width in [0, -3, float("nan")]:
            with self.assertRaises(ValueError):
                vr.analyze(pdf, "scene", width)
        with self.assertRaises(ValueError):
            vr.analyze(pdf, "scene", reference=self.save())

    def test_multilingual_and_formula_units(self):
        self.assertEqual(vr.prose_units("图像配准 A* route"), 6)
        self.assertEqual(vr.prose_units("QK = 0.5 / 2"), 0)
        self.assertEqual(vr.prose_units("x = f(u)"), 0)
        self.assertEqual(vr.prose_units("Input → mask → target"), 6)
        self.assertEqual(vr.prose_units("e = 0 输出"), 2)

    def test_cjk_long_lines_in_real_pdf(self):
        with fitz.open() as doc:
            page = doc.new_page(width=500, height=300)
            for k in range(4):
                page.insert_text((30, 40+k*40), "这里包含应当移到图注中的详细说明以及参数列表", fontname="china-s")
            doc.save(self.root/"zh.pdf")
        out = vr.analyze(self.root/"zh.pdf", "control")
        self.assertEqual(out["status"], "BLOCK")
        self.assertEqual(len(out["metrics"]["long_lines"]), 4)

    def test_high_prose_occupancy_blocks(self):
        out = vr.analyze(self.make(body="Local path data repeated each time", n=11, size=18), "scene", 100)
        self.assertIn("dense_text_share", codes(out))
        self.assertIn("dense_units_per_100cm2", codes(out))
        self.assertEqual(out["status"], "BLOCK")

    def test_same_box_counted_once(self):
        r = fitz.Rect(0, 0, 1, 1)
        self.assertEqual(vr.coverage([r, r], fitz.Rect(0, 0, 2, 2)), .25)

    def test_repeated_cards_contain_prose(self):
        with fitz.open() as doc:
            p = doc.new_page(width=500, height=300)
            for x in (25, 260):
                for y in (25, 155):
                    p.draw_rect((x, y, x+210, y+100))
                    p.insert_text((x+20, y+30), "First process stage")
                    p.insert_text((x+20, y+55), "More explanatory prose")
            doc.save(self.root/"boxes.pdf")
        out = vr.analyze(self.root/"boxes.pdf", "scene")
        self.assertIn("repeated_cards", codes(out))
        self.assertEqual(len(out["metrics"]["repeated_cards"]), 4)

    def test_stroke_through_label(self):
        out = vr.analyze(self.make(crossing=True), "scene")
        self.assertIn("line_through_label", codes(out))
        self.assertIn("response", out["metrics"]["possible_crossings"][0]["sample"])

    def test_revision_regression_same_print_width(self):
        old = self.make("old", size=13)
        new = self.make("new", size=8, n=10)
        out = vr.analyze(new, "scene", 175, old)
        self.assertEqual(out["baseline"]["width_mm"], out["metrics"]["width_mm"])
        self.assertTrue({"prose_growth", "shrunk_type"} <= codes(out))
        self.assertEqual(out["status"], "BLOCK")

    def test_raster_is_an_open_question(self):
        pic = self.make("pic", n=0, graphic=True)
        self.assertIn("text_unverified", codes(vr.analyze(pic, "evidence")))
        out = vr.analyze(self.make(), "scene", baseline=pic)
        self.assertTrue({"lost_imagery", "baseline_unverified"} <= codes(out))

    def test_legacy_preflight_and_optional_latin_limit(self):
        pdf = self.make(size=5)
        self.assertTrue(cli.audit_pdf(pdf)["pub_qa_pass"])
        self.assertFalse(cli.audit_pdf(pdf, min_latin_pt=7.0)["pub_qa_pass"])
        self.assertTrue(cli.audit_pdf(self.make("ticks", body="1.500", size=5), min_latin_pt=7)["pub_qa_pass"])

    def test_plans_and_profiles(self):
        for stem in ("scene", "evidence", "control", "lora"):
            self.assertEqual(vr.check_plan(EXAMPLES/(stem+"_plan.json"))["status"], "CHECKS_CLEAR")
        self.assertEqual(sum(vr.CONFIG["weights"].values()), 100)
        self.assertEqual(set(vr.PROFILES), {"scene", "control", "quantitative", "evidence"})

    def test_no_logo_only_algorithm(self):
        self.panel["assets"] = [dict(kind="logo", identity="Test", terms="provided", source="Owner",
                                     rights_checked=True, verified=True)]
        out = vr.check_plan(self.save())
        self.assertEqual(out["status"], "BLOCK")
        self.assertTrue({"logo_only", "method_missing"} <= codes(out))

    def test_formula_fallback_requires_reason(self):
        self.panel["assets"] = [dict(kind="formula", equation="f=g+h", symbols="path cost and estimate",
                                     source="A* definition")]
        self.assertEqual(vr.check_plan(self.save())["status"], "REVIEW")
        self.panel["fallback_reason"] = "Only the cost definition is relevant here."
        self.assertEqual(vr.check_plan(self.save())["status"], "CHECKS_CLEAR")

    def test_illustration_cannot_stand_in_for_data(self):
        self.panel.update(role="result", assets=[dict(kind="generated", as_data=False)])
        out = vr.check_plan(self.save())
        self.assertTrue({"generated_result", "result_unsupported"} <= codes(out))
        self.assertEqual(out["status"], "BLOCK")

    def test_sourced_object_and_identity_drift(self):
        photo = dict(kind="photo", source="Owner", terms="Permission", rights_checked=True, verified=True,
                     object_id="camera", variant="v1", view="Side", anchor="One port")
        self.panel.update(role="object", features="Port", view="Pair", interfaces="One port",
                          assets=[photo, dict(photo, view="Top")])
        self.assertEqual(vr.check_plan(self.save())["status"], "CHECKS_CLEAR")
        self.panel["assets"][1]["variant"] = "v2"
        self.assertIn("identity_drift", codes(vr.check_plan(self.save())))
        photo["rights_checked"] = False
        self.assertEqual(vr.check_plan(self.save())["status"], "BLOCK")

    def test_real_subject_requires_identifiable_view(self):
        self.panel.update(role="object", features="Lens", view="Side", interfaces="Mount")
        self.assertIn("physical_subject_missing", codes(vr.check_plan(self.save())))

    def test_source_and_computation_require_confirmation(self):
        self.panel["assets"][0]["executed"] = False
        self.assertEqual(vr.check_plan(self.save())["status"], "BLOCK")
        self.panel["assets"] = [dict(kind="paper", source="Paper", panel="a", credit="Author", terms="CC BY",
                                     changes="None")]
        self.assertTrue({"paper_unverified", "rights_unverified"} <= codes(vr.check_plan(self.save())))

    def test_ranking_needs_comparable_evidence(self):
        self.panel.update(sota=True, assets=[dict(kind="architecture", method="Model", source="Author",
                                                  structure="Residual", verified=True)])
        out = vr.check_plan(self.save())
        self.assertTrue({"sota_unsupported", "incomplete_record"} <= codes(out))
        self.assertEqual(out["status"], "BLOCK")

    def test_scores_do_not_override_conflicts(self):
        self.plan["scores"] = dict.fromkeys(vr.CONFIG["weights"], 5)
        self.plan["scores"]["manuscript_consistency"] = 2
        out = vr.check_plan(self.save())
        self.assertEqual(out["human_score_100"], 97)
        self.assertEqual(out["status"], "BLOCK")

    def test_final_review_requires_actual_inspection_and_exact_pdf(self):
        pdf = self.make(body="(a); (b); (c); (d) Input and response")
        with self.assertRaises(ValueError):
            vr.audit(pdf, "scene", final=True)
        self.plan["pdf_sha256"] = vr.digest(pdf)
        self.assertEqual(vr.audit(pdf, "scene", plan=self.save(), final=True)["status"], "REVIEW")
        self.plan["inspection"] = dict.fromkeys(vr.CHECKS, True)
        self.plan["inspection"]["observation"] = "Test fixture. Verified labels and input."
        self.assertEqual(vr.audit(pdf, "scene", plan=self.save(), final=True)["status"], "CHECKS_CLEAR")
        self.assertIn("inspection_stale", codes(vr.audit(self.make("second", body="(a); (b); (c); (d) Changes"), "scene",
                                                       plan=self.save(), final=True)))
        self.plan["inspection"]["science"] = False
        self.assertEqual(vr.audit(pdf, "scene", plan=self.save(), final=True)["status"], "BLOCK")

    def test_revision_protects_baseline_and_checks_profile(self):
        self.plan.update(revision=True, retained="Input", changed="Labels", reason="Reduce prose")
        pdf = self.make()
        self.assertIn("baseline_missing", codes(vr.audit(pdf, "scene", plan=self.save(), final=True)))
        self.assertIn("plan_profile_mismatch", codes(vr.audit(pdf, "control", plan=self.save())))

    def test_protect_source_path_and_export_baseline(self):
        src = self.save()
        raw = src.read_bytes()
        tool = [sys.executable, str(SKILL/"scripts/figure_cli.py")]
        res = subprocess.run(tool+["check-plan", "--plan", str(src), "--output", str(src)],
                             capture_output=True, text=True)
        self.assertEqual(res.returncode, 1)
        self.assertEqual(src.read_bytes(), raw)
        pdf = self.make()
        original = pdf.read_bytes()
        args = cli.build_parser().parse_args(["gate-export", "--script", "missing", "--func", "build",
                  "--fig-id", "one", "--title", "Demo", "--out-dir", str(self.root), "--profile", "scene",
                  "--baseline", str(pdf), "--output", str(self.root/"review.json")])
        with self.assertRaisesRegex(ValueError, "baseline"):
            cli.cmd_gate_export(args)
        self.assertEqual(pdf.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
