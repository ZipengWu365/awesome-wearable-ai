"""Verify deterministic 3D data generation, anchor integrity, and built 3D pages."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
explorer = runpy.run_path(str(ROOT / "explorer3d.py"))
research = (ROOT / "research-map.html").read_text(encoding="utf-8")
payload = json.loads(
    re.search(r'<script id="research-data" type="application/json">(.*?)</script>', research, re.S).group(1)
)
editorial = json.loads((ROOT / "editorial-briefs.json").read_text(encoding="utf-8"))


class Explorer3DTests(unittest.TestCase):
    def test_3d_payload_preserves_exact_atlas_counts_and_valid_anchors(self):
        data = explorer["build_3d_payload"](payload, editorial)
        self.assertEqual(len(data["layers"]), 6)
        self.assertEqual(len(data["scenarios"]), 4)
        self.assertEqual(data["meta"]["accepted"], 396)
        self.assertEqual(data["meta"]["watchlist"], 45)
        self.assertEqual(data["meta"]["totalRecords"], 441)
        # Strata primary totals must conserve all 441 records exactly
        strata_total = sum(r["totalPrimary"] for r in data["strata"]["routes"])
        self.assertEqual(strata_total, 441)
        valid_ids = {r["id"] for r in payload["records"]} | {"signal-" + s["id"] for s in payload["radar"]["signals"]}
        for scenario in data["scenarios"]:
            self.assertGreaterEqual(len(scenario["links"]), 3)
            for link in scenario["links"]:
                self.assertIn(link["anchor"], valid_ids)
                self.assertTrue(link["href"].endswith("#" + link["anchor"]))

    def test_3d_serialization_is_deterministic(self):
        js1 = explorer["serialize_3d_data_js"](explorer["build_3d_payload"](payload, editorial))
        js2 = explorer["serialize_3d_data_js"](explorer["build_3d_payload"](payload, editorial))
        self.assertEqual(hashlib.sha256(js1.encode("utf-8")).hexdigest(), hashlib.sha256(js2.encode("utf-8")).hexdigest())
        self.assertNotIn("</script>", js1)

    def test_built_pages_embed_3d_widgets_and_timeinfra_ecosystem_link(self):
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="hero-3d-canvas"', home)
        self.assertIn('id="frontier-brief"', home)
        self.assertIn('id="wa3d-canvas"', home)
        self.assertIn('id="wa3d-story-strip"', home)
        self.assertIn('id="start-here"', home)
        self.assertIn('28 DECEMBER 2026', home)
        self.assertIn('https://timeinfra.tech/', home)
        self.assertIn('explorer3d.css?v=', home)
        self.assertIn('explorer3d.js?v=', home)
        self.assertIn('hero3d.js?v=', home)

        history = (ROOT / "history.html").read_text(encoding="utf-8")
        self.assertIn('id="wa3d-history-canvas"', history)
        self.assertIn('atlas3d.js?v=', history)


if __name__ == "__main__":
    unittest.main()
