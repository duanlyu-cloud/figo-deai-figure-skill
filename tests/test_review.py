"""Offline regression cases using synthetic figures and manuscript pages."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import pymupdf
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/my-journal-figure-skill/scripts"))
import review_figures as rf
from figure_cli import cmd_report, cmd_crop_assets


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.spec = self.root / "spec.json"
        self.figure = {"id": "Fig. 1", "page": 1, "pdf": "f.pdf",
                       "caption_start": "Fig. 1.", "caption_end": "plotted velocity.",
                       "equation_refs": [["v"]]}
        self.config = {"manuscript": "paper.pdf", "equations": {"v": "denotes the velocity"},
                       "figures": [self.figure]}
        self.make()

    def make(self, text="(a) q(t) Eq. (3)", extra="", caption="(a) plotted velocity."):
        for filename, body in [("f.pdf", text),
                               ("paper.pdf", f"{text}\nFig. 1. {caption}\n(3)\nv denotes the velocity.{extra}")]:
            with pymupdf.open() as doc:
                page = doc.new_page()
                page.insert_text((60, 60), body)
                doc.save(self.root / filename)

    def audit(self):
        self.spec.write_text(json.dumps(self.config), encoding="utf-8")
        return rf.review(self.spec)

    def test_clean_figure_and_function(self):
        report = self.audit()
        self.assertEqual(report["status"], "CHECKS_CLEAR")
        self.assertTrue(report["human_review_required"])
        self.assertEqual(report["figures"][0]["panels"], ["a"])

    def test_version_matches_entry_point_and_report(self):
        scripts = Path(rf.__file__).resolve().parent
        skill = (scripts.parent / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f'  version: "{rf.SKILL_VERSION}"', skill.split("---", 2)[1])
        self.assertEqual(self.audit()["version"], rf.SKILL_VERSION)
        result = subprocess.run([sys.executable, str(scripts / "figure_cli.py"), "--version"],
                                check=True, capture_output=True, text=True)
        self.assertEqual(result.stdout.strip(), f"my-journal-figure-skill v{rf.SKILL_VERSION}")

    def test_two_stale_references_and_missing_panel(self):
        self.make("q(t) Eq. (1) Eq. (1)")
        self.figure["equation_refs"] *= 2
        r = self.audit()
        self.assertEqual(r["status"], "BLOCK")
        self.assertCountEqual([i["code"] for i in r["findings"]],
                              ["equation_mismatch"]*2 + ["panel_mismatch"])

    def test_range_and_unicode(self):
        self.assertEqual(rf.EQ_REF.findall(rf.compact("式（1）–（4）")), [("1", "4")])
        self.make("(a) Eq. (3)-(4)", "\n(4)\nlength parameter")
        self.config["equations"]["len"] = "length parameter"
        self.figure["equation_refs"] = [["v", "len"]]
        self.assertEqual(self.audit()["status"], "CHECKS_CLEAR")

    def test_ambiguity_is_not_a_mismatch(self):
        self.make(extra="\n(4)\nv denotes the velocity twice.")
        self.assertEqual(self.audit()["findings"][0]["code"], "ambiguous_equation")

    def test_invalid_confirmations_are_not_evidence(self):
        item = {"kind":"reused", "target_figures":"Fig. 10", "source_checked":"false",
                "claim_supported":"false", "reuse_checked":"false"}
        self.assertFalse(rf.targets(item))
        self.assertTrue({"source_checked", "claim_supported", "reuse_checked",
                         "target_figures"}.issubset(rf.evidence_gaps(item)))
        del item["claim_supported"]
        self.assertIn("claim_supported", rf.evidence_gaps(item))
        item["target_figures"] = ["Fig. 10"]
        self.assertNotIn("Fig. 1", rf.targets(item))

    def test_drawio_rotation_and_equation_baseline(self):
        self.figure.update(svg="art.svg", drawio="art.drawio")
        (self.root / "art.svg").write_text('<svg><text transform="rotate(-90 3 4)">Update</text></svg>', encoding="utf8")
        f = self.root / "art.drawio"
        f.write_text('<mxGraphModel><mxCell value="Update"/><mxCell value="y ⁼ x"/></mxGraphModel>', encoding="utf8")
        self.assertCountEqual([i["code"] for i in self.audit()["findings"]],
                              ["drawio_rotation", "drawio_math_baseline"])
        f.write_text('<mxGraphModel><mxCell value="Update" style="rotation=270;"/></mxGraphModel>', encoding="utf8")
        self.assertEqual(self.audit()["status"], "CHECKS_CLEAR")
        f.write_text('<mxfile><diagram>compressed</diagram></mxfile>', encoding="utf8")
        self.assertEqual(self.audit()["status"], "REVIEW")

    def test_viewport_loss_only_on_slice(self):
        self.figure["svg"] = "a.svg"
        a = self.root / "a.svg"
        Image.new("RGB", (36, 24)).save(self.root / "x.png")
        for mode in ("slice", "meet"):
            a.write_text(f'<svg><image href="x.png" width="10px" height="10" preserveAspectRatio="xMidYMid {mode}"/></svg>', encoding="utf8")
            losses = [v["detail"]["estimated_loss_percent"] for v in self.audit()["findings"] if v["code"]=="slice_crop"]
            self.assertEqual(losses, [33.3] if mode=="slice" else [])

    def test_wrong_build_and_existing_output_preserved(self):
        self.config["manuscript_sha256"] = "old"
        with self.assertRaises(ValueError):
            self.audit()
        before = rf.digest(self.spec)
        with self.assertRaises(ValueError):
            rf.run(SimpleNamespace(output=str(self.spec), spec=str(self.spec)))
        self.assertEqual(rf.digest(self.spec), before)

    def test_source_conflict_missing_usage_and_hash(self):
        self.figure["svg"] = "a.svg"
        self.config["manifest"] = "m.json"
        (self.root / "a.svg").write_text('<svg><image href="x.png"/></svg>',encoding="utf8")
        (self.root / "x.png").write_bytes(b"changed")
        entry = {"source_title": "Expected study", "resolved_title": "Different study",
                 "target_figures": ["Fig. 2"], "sha256": "old", "license": "Open Access"}
        (self.root / "m.json").write_text(json.dumps({"items": {"x.png": entry}}),encoding="utf8")
        result = self.audit()
        self.assertEqual(result["status"], "BLOCK")
        self.assertCountEqual([i["code"] for i in result["findings"]],
                              ["source_title_conflict", "asset_changed", "use_not_declared", "asset_evidence_missing"])

    def test_rotated_resolution_and_print_size(self):
        with pymupdf.open() as doc:
            p = doc.new_page(width=144, height=180)
            src = pymupdf.Pixmap(pymupdf.csRGB, (0, 0, 100, 200), 0)
            src.clear_with(25)
            p.insert_image((0, 0, 144, 72), pixmap=src, rotate=90)
            self.assertAlmostEqual(rf.image_stats(p)[0]["min_ppi"], 100)
            self.assertAlmostEqual(rf.image_stats(p, 25.4)[0]["min_ppi"], 200)

    def test_claim_decisions_do_not_transfer_between_figures(self):
        self.figure["svg"] = "a.svg"
        self.config["figures"].append(dict(self.figure, id="Fig. 2"))
        self.config["manifest"] = "manifest.json"
        (self.root / "a.svg").write_text('<svg><image href="x.png"/></svg>', encoding="utf8")
        Image.new("RGB", (16, 16)).save(self.root / "x.png")
        record = {"kind": "original", "target_figures": ["Fig. 1", "Fig. 2"],
                  "sha256": rf.digest(self.root / "x.png"),
                  "claims_by_figure": {"Fig. 1": {"claim": "Simulation", "claim_supported": True},
                                       "Fig. 2": {"claim": "Field data", "claim_supported": False,
                                                  "review_note": "Simulation only"}}}
        manifest = self.root / "manifest.json"
        manifest.write_text(json.dumps({"items": {"x.png": record}}), encoding="utf8")
        conflicts = [i for i in self.audit()["findings"] if i["severity"] == "block"]
        self.assertEqual([i["figure"] for i in conflicts], ["Fig. 2"])
        self.assertEqual(conflicts[0]["detail"]["review_note"], "Simulation only")
        qa, target = self.root / "qa.json", self.root / "report.md"
        qa.write_text("{}", encoding="utf8")
        cmd_report(SimpleNamespace(qa_json=qa, manifest=manifest, output=target))
        lines = [s for s in target.read_text(encoding="utf8").splitlines() if "x.png" in s]
        self.assertEqual(len(lines), 2)
        self.assertNotIn("BLOCK", lines[0])
        self.assertIn("Simulation only", lines[1])

    def test_missing_or_malformed_placement_stays_open(self):
        for incomplete in ({}, None, {"Fig. 1": "yes"}, {"Fig. 1": {"claim_supported": "true"}}):
            item = dict(kind="original", claim="General", claim_supported=True, claims_by_figure=incomplete)
            self.assertIn("claim_supported", rf.evidence_gaps(rf.for_figure(item, "Fig. 1")))
        item = dict(claim_supported=False, claims_by_figure={"Fig. 1": {"claim_supported": True}})
        self.assertIs(rf.for_figure(item, "Fig. 1")["claim_supported"], False)
        self.assertFalse(rf.title_conflict(dict(source_title="Title\n(1)", resolved_title="TITLE（1）")))

    def test_crop_preserves_evidence_and_source(self):
        src = self.root / "raw.png"
        Image.new("RGB", (32, 16)).save(src)
        data = {"filename":"crop.png","source":str(src),"box":[0, 0, .5, 1],
                "source_panel":"2b","source_checked":True,"claim":"example",
                "claims_by_figure":{"Fig. 1":{"claim":"example","claim_supported":True}}}
        self.spec.write_text(json.dumps({"crops":[data]}),encoding="utf8")
        result = self.root / "crops.json"
        cmd_crop_assets(SimpleNamespace(spec=self.spec, out_dir=self.root, output=result, contact_sheet=None))
        item = json.loads(result.read_text(encoding="utf8"))["items"]["crop.png"]
        self.assertEqual(item["sha256"],rf.digest(self.root / "crop.png"))
        self.assertEqual(item["source_panel"],"2b")
        self.assertEqual(item["claims_by_figure"],data["claims_by_figure"])
        self.assertEqual(item["license"],"unknown")
        self.assertEqual(item["width"],16)

    def test_report_does_not_pass_warnings(self):
        qa = dict(figo_gate_passed=True, figo_counts={"error":0,"warning":0},
                  provenance_findings=0, pub_qa={"pub_qa_pass":True}, drawio_warnings=["lost arrow"])
        self.spec.write_text(json.dumps(qa),encoding="utf8")
        target = self.root / "report.md"
        cmd_report(SimpleNamespace(qa_json=self.spec, manifest=None, output=target))
        report = target.read_text(encoding="utf8")
        self.assertIn("**REVIEW**", report)
        self.assertNotIn("**PASS**", report)
        self.assertNotIn("No external open-access crops used", report)


if __name__ == "__main__":
    unittest.main()
