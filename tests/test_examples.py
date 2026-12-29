"""Numerical and editable-source regressions for the public examples."""
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from xml.etree import ElementTree as ET

import numpy as np

SKILL = Path(__file__).resolve().parents[1] / "skills" / "my-journal-figure-skill"
sys.path[:0] = [str(SKILL/"scripts"), str(SKILL/"examples")]
import algorithm_cases as cases
import figure_cli as cli
import method_plates as plates


class NumericExamples(unittest.TestCase):
    def test_astar_matches_dijkstra_and_excludes_diagonals(self):
        data = cases.scene()
        c = data["cost_grid"]
        cx, cy, radius = data["disk"]
        disk = {(x,y) for y in range(c.shape[0]) for x in range(c.shape[1])
                if (x-cx)**2+(y-cy)**2 <= radius**2}
        self.assertTrue(set(data["before"]["path"]) & disk)
        for key, excluded in (("before", set()), ("after", disk)):
            a = data[key]
            expected = cases.astar(c, data["start"], data["goal"], excluded, use_heuristic=False)
            self.assertAlmostEqual(a["cost"], expected["cost"], places=8)
            self.assertEqual((a["path"][0], a["path"][-1]), (data["start"], data["goal"]))
            self.assertFalse(set(a["expanded"]) & excluded)
            self.assertLessEqual(len(a["expanded"]), len(expected["expanded"]))
            for (x,y), (u,v) in zip(a["path"], a["path"][1:]):
                self.assertEqual(max(abs(x-u), abs(y-v)), 1)
                self.assertNotIn((x,v), excluded)
                self.assertNotIn((u,y), excluded)
        with self.assertRaisesRegex(ValueError, "feasible"):
            cases.astar(np.ones((2,2)), (0,0), (1,1), {(1,0),(0,1)})

    def test_control_state_feedback_and_candidate_costs(self):
        data = cases.control()
        hist, fan = data["history"], data["fan"]
        for row, nxt in zip(hist, hist[1:]):
            self.assertAlmostEqual(nxt["x"], row["next"])
            self.assertAlmostEqual(row["actual_bias"], row["residual"])
            self.assertAlmostEqual(nxt["d"], row["d"]+data["gain"]*(row["residual"]-row["d"]))
        ref = hist[fan["step"]]
        self.assertEqual(fan["candidates"].shape, (41,9))
        trials = fan["candidates"][:,1:]
        losses = ((trials-ref["target"])**2).sum(axis=1) + 8*data["penalty"]*data["choices"]**2
        np.testing.assert_allclose(losses, fan["losses"])
        self.assertEqual(ref["u"], data["choices"][np.argmin(losses)])

    def test_filter_variance_increases_when_observations_are_missing(self):
        example = cases.intermittent()
        hist = example["history"]
        self.assertEqual(hist, cases.intermittent()["history"])
        for k in range(15,29):
            self.assertIsNone(hist[k]["observation"])
            self.assertEqual(hist[k]["mean"], hist[k-1]["mean"])
            self.assertAlmostEqual(hist[k]["sigma"]**2-hist[k-1]["sigma"]**2, example["q"])
        self.assertLess(hist[29]["sigma"], hist[28]["sigma"])

    def test_actual_camera_frame_and_ranked_peaks(self):
        h = cases.harris()
        photo = SKILL/"examples"/h["frame"]
        digest = hashlib.sha256(photo.read_bytes()).hexdigest()
        self.assertIn(digest, (photo.parent/"NOTICE.md").read_text("utf8"))
        self.assertEqual(len(h["peaks"]), 178)
        self.assertEqual(h["shown"], 24)
        for j,(x,y,val) in enumerate(h["peaks"]):
            self.assertGreater(val, h["threshold"])
            self.assertTrue(6 <= x < 506 and 6 <= y < 506)
            self.assertFalse(any(max(abs(u-x),abs(v-y)) <= 6 for u,v,_ in h["peaks"][:j]))
            if j:
                self.assertLessEqual(val, h["peaks"][j-1][2])

    def test_lora_identity_rank_and_training_objective(self):
        model = cases.lora()
        delta = model["B"] @ model["A"]
        self.assertEqual(np.linalg.matrix_rank(delta), 2)
        np.testing.assert_allclose(model["y"], model["base_y"]+model["update_y"])
        np.testing.assert_allclose(model["y"], (model["W0"]+delta)@model["x"])
        self.assertLess(model["losses"][-1], model["losses"][0]*1e-5)
        self.assertTrue(all(abs(m).max() <= .75 for m in (model["W0"], model["A"], model["B"])))
        self.assertLess(abs(model["x"]).max(), 2)
        self.assertLess(max(abs(model["y"]).max(), abs(model["base_y"]).max()), 1)

    def test_all_examples_serialize(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"cases.json"
            cases.run(out)
            result = json.loads(out.read_text("utf8"))
            self.assertEqual(len(result["astar"]["cost_grid"]), 80)
            self.assertEqual(len(result["mpc"]["history"]), 62)
            self.assertTrue(math.isfinite(result["lora"]["losses"][-1]))
            with self.assertRaises(FileExistsError):
                cases.run(out)


class SourceTests(unittest.TestCase):
    def test_editable_layers_and_asset_kinds(self):
        for name in ("scene", "control", "evidence", "lora"):
            canvas = getattr(plates, "build_"+name)()
            if hasattr(canvas, "_plot_dir"):
                self.addCleanup(canvas._plot_dir.cleanup)
            node = ET.fromstring(canvas.to_svg())
            self.assertGreater(len(node.findall(".//{*}text")), 6)
            assets = node.findall(".//{*}image")
            if name in ("scene","evidence"):
                origin = "simulation" if name == "scene" else "photo"
                self.assertTrue(assets)
                self.assertTrue(all(a.attrib["data-origin"] == origin for a in assets))
                self.assertTrue(all(a.source_ref and a.source_path.is_file() for a in canvas.placed_assets))
            else:
                self.assertEqual(assets, [])

    def test_different_camera_files_must_not_share_destination(self):
        with TemporaryDirectory() as tmp:
            photo = SKILL/"examples/data/camera.png"
            other = Path(tmp)/photo.name
            shutil.copyfile(photo, other)
            c = plates.Plate(400)
            c.vignette("a",photo,10,10,w=130,origin="photo")
            with self.assertRaisesRegex(ValueError,"Conflicting"):
                c.vignette("b",other,150,10,w=130,origin="photo")
            c.vignette("legacy",other,300,10,w=130)
            self.assertEqual(c.placed_assets[-1].origin, "generated")
            with self.assertRaises(ValueError):
                cli.asset_target(Path(tmp), SimpleNamespace(origin="photo",dest_filename="../other.png"))

    def test_fallback_keeps_assets_and_does_not_claim_pdf_review(self):
        # Exercise this branch even on a development workstation with Figo installed.
        program = (
            "import runpy, sys\n"
            "sys.modules['figo'] = None\n"
            "sys.argv = sys.argv[1:]\n"
            "runpy.run_path(sys.argv[0], run_name='__main__')\n"
        )
        with TemporaryDirectory() as tmp:
            qa = Path(tmp)/"review.json"
            cmd = [sys.executable, "-c", program, str(SKILL/"scripts/figure_cli.py"), "gate-export",
                   "--in-figo-subprocess", "--script", str(SKILL/"examples/method_plates.py"),
                   "--func", "build_evidence", "--fig-id", "photo", "--venue", "ieee_double",
                   "--title", "Test", "--out-dir", tmp, "--output", str(qa)]
            for more, code in (([], 0), (["--profile", "evidence"], 2)):
                res = subprocess.run(cmd+more, capture_output=True, text=True)
                self.assertEqual(res.returncode, code, res.stderr)
                result = json.loads(qa.read_text("utf8"))
                self.assertEqual(result["mode"], "standalone_fallback")
                self.assertEqual(result["technical_status"], "NOT_RUN")
                self.assertIsNone(result["outputs"]["pdf"])
                self.assertTrue((Path(tmp)/"photo.svg").is_file())
                self.assertEqual(len(result["asset_records"]), 2)
                for asset in result["asset_records"]:
                    self.assertEqual(asset["origin"], "photo")
                    self.assertEqual(asset["sha256"], cli.digest(Path(tmp)/asset["file"]))
                if more:
                    self.assertEqual(result["visual_review"]["status"], "NOT_RUN")


if __name__ == "__main__":
    unittest.main()
