import json
import tempfile
import unittest
from pathlib import Path

from discover.linter import lint_blind_frames, lint_evidence, lint_falsification


class TestEvidenceLinter(unittest.TestCase):
    def _write(self, tmp: Path, name: str, text: str) -> Path:
        p = tmp / name
        p.write_text(text, encoding="utf-8")
        return p

    def test_valid_brownfield_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            ev = self._write(
                Path(d),
                "02-evidence.jsonl",
                json.dumps({
                    "id": "E-001",
                    "epistemic_tag": "user_quote",
                    "source_ref": "ticket://1",
                    "source_date": "2026-12-01",
                    "stakeholder_role": "operator",
                    "raw_excerpt": "I wish you had a recommended workflow button.",
                    "agent_note": "Verbatim quote."
                }) + "\n"
            )
            rep = lint_evidence(ev, profile="brownfield-product")
            self.assertTrue(rep.ok, rep.to_dict())

    def test_rejects_banned_keys_and_prescriptive_agent_note(self):
        with tempfile.TemporaryDirectory() as d:
            ev = self._write(
                Path(d),
                "02-evidence.jsonl",
                json.dumps({
                    "id": "E-001",
                    "epistemic_tag": "observed_log",
                    "source_ref": "log://1",
                    "raw_excerpt": "timeout=3",
                    "recommendations": ["add retry"],
                    "agent_note": "We should build an MVP dashboard."
                }) + "\n"
            )
            rep = lint_evidence(ev)
            codes = {i.code for i in rep.errors}
            self.assertIn("E_BANNED_FIELD", codes)
            self.assertIn("E_PRESCRIPTIVE_NOTE", codes)

    def test_greenfield_rejects_web_secondary_without_cost_signal(self):
        with tempfile.TemporaryDirectory() as d:
            ev = self._write(
                Path(d),
                "02-evidence.jsonl",
                json.dumps({
                    "id": "E-001",
                    "epistemic_tag": "web_secondary",
                    "source_ref": "https://blog.example/ai-thoughts",
                    "source_date": "2026-12-01",
                    "stakeholder_role": "observer",
                    "raw_excerpt": "Many enterprises talk about wanting better visibility."
                }) + "\n"
            )
            rep = lint_evidence(ev, profile="greenfield-market")
            self.assertFalse(rep.ok)
            self.assertIn("E_NO_COST_SIGNAL", {i.code for i in rep.errors})

            rep_override = lint_evidence(ev, profile="greenfield-market", allow_weak_evidence=True)
            self.assertTrue(rep_override.ok)


class TestBlindFramesAndFalsification(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.ev = self.d / "02-evidence.jsonl"
        self.ev.write_text(
            "\n".join(json.dumps({
                "id": f"E-00{i}",
                "epistemic_tag": "observed_log",
                "source_ref": f"log://{i}",
                "raw_excerpt": f"obs {i}"
            }) for i in (1, 2, 3)) + "\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_rejects_dropped_id_and_insufficient_inversions(self):
        bf = self.d / "blind-frames.json"
        bf.write_text(json.dumps({
            "frames": [
                {
                    "id": f"B{i}",
                    "title": f"t{i}",
                    "causal_mechanism": "desc",
                    "mechanism_type": "other",
                    "inverts_obvious": (i == 1),
                    "affected_stakeholders": ["op"],
                    "who_benefits_if_true": "a",
                    "who_loses_if_true": "b",
                    "predictions": ["p"],
                    "explained_ids": ["E-001"],
                    "contradicted_ids": [],
                    "unexplained_ids": ["E-002"],
                } for i in (1, 2, 3)
            ]
        }), encoding="utf-8")
        rep = lint_blind_frames(bf, self.ev)
        codes = {i.code for i in rep.errors}
        self.assertIn("E_PART_MISSING", codes)
        self.assertIn("E_INSUFFICIENT_INVERSIONS", codes)

    def test_rejects_overlapping_partition_and_unaddressed_residual(self):
        fp = self.d / "frame-b1.json"
        fp.write_text(json.dumps({
            "frame_id": "B1",
            "verdict": "survived",
            "why_not_solved_already": "unidentified_hard_blocker",
            "kill_conditions": ["k1"],
            "disconfirming_evidence": [],
            "explained_ids": ["E-001", "E-002"],
            "contradicted_ids": ["E-002"],
            "unexplained_ids": ["E-003"],
            "residual_anomalies": [],
            "blocked_unknowns": []
        }), encoding="utf-8")
        rep = lint_falsification(fp, self.ev)
        codes = {i.code for i in rep.errors}
        self.assertIn("E_PART_OVERLAP", codes)
        self.assertIn("E_UNADDRESSED_RESIDUALS", codes)
        self.assertIn("E_VERDICT_BLOCKER_CONFLICT", codes)


if __name__ == "__main__":
    unittest.main()
