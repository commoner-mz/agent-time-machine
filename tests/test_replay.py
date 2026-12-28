import json
import unittest
from pathlib import Path
from agenttimemachine import audit, snapshot

EX = Path(__file__).resolve().parents[1] / "examples"
EVENTS = json.loads((EX / "events.json").read_text())
CUT = "2025-01-07T22:00:00+08:00"


class Replay(unittest.TestCase):
    def test_revision_boundary(self):
        self.assertEqual(snapshot(EVENTS, CUT)["evidence"][0]["id"], "E2")
        self.assertEqual(snapshot(EVENTS, "2025-01-07T13:59:59Z")["evidence"][0]["id"], "E1")

    def test_no_future_metadata(self):
        self.assertEqual(snapshot(EVENTS, CUT), snapshot(EVENTS[:2], CUT))
        self.assertEqual(snapshot(EVENTS, "2024-12-31T00:00:00Z")["evidence"], [])

    def test_citations(self):
        report = audit(EVENTS, CUT, json.loads((EX / "claims.json").read_text()))
        self.assertEqual(report["flagged"], 4)
        self.assertEqual(report["future_claims"], 1)
        self.assertEqual(report["claims"][2]["citations"]["E1"], "superseded")
        self.assertEqual(report["claims"][3]["citations"]["E99"], "unknown")

    def test_requires_timezone(self):
        with self.assertRaises(ValueError):
            snapshot(EVENTS, "2025-01-07")

    def test_ambiguous_revision(self):
        with self.assertRaises(ValueError):
            snapshot(EVENTS + [dict(EVENTS[1], id="other")], CUT)

    def test_mixed_citations(self):
        report = audit(EVENTS, CUT, [{"text":"Claim", "citations":["E2","E3"]}])
        self.assertEqual(report["flagged"], 1)
