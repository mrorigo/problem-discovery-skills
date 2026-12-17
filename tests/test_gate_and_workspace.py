import shutil
import tempfile
import unittest
from pathlib import Path

from discover.gate import check_human_anchor, check_human_frames, run_definition_gate
from discover.workspace import init_workspace, lock_human_file

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestWorkspaceAndGate(unittest.TestCase):
    def test_anchor_lock_detects_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            ws = init_workspace(Path(d) / ".discovery", "lock-test", REPO_ROOT / "templates")
            anchor = ws / "01-anchor.md"
            anchor.write_text("v1", encoding="utf-8")
            h1 = lock_human_file(ws, "01-anchor.md", "anchor")
            anchor.write_text("v2", encoding="utf-8")
            with self.assertRaises(ValueError):
                lock_human_file(ws, "01-anchor.md", "anchor")
            h2 = lock_human_file(ws, "01-anchor.md", "anchor", allow_update=True)
            self.assertNotEqual(h1, h2)

    def test_fresh_templates_blocked_by_gates(self):
        with tempfile.TemporaryDirectory() as d:
            ws = init_workspace(Path(d) / ".discovery", "fresh", REPO_ROOT / "templates")
            self.assertFalse(check_human_anchor(ws / "01-anchor.md").ok)
            self.assertFalse(check_human_frames(ws / "03-frames" / "human-frames.md").ok)
            ok, reps = run_definition_gate(ws)
            self.assertFalse(ok)
            all_codes = {i.code for r in reps for i in r.errors}
            self.assertIn("E_PLACEHOLDER", all_codes)
            self.assertIn("E_NOT_SIGNED", all_codes)
            self.assertIn("E_INVALID_SIGNER", all_codes)

    def test_tier3_requires_probe_bounce_back(self):
        with tempfile.TemporaryDirectory() as d:
            src = REPO_ROOT / "examples" / "greenfield-local-receipts"
            dst = Path(d) / "gf"
            shutil.copytree(src, dst)
            (dst / "05-probes" / "probe-01-bounce.md").write_text("## Bounce-Back Review\n\n", encoding="utf-8")
            ok, reps = run_definition_gate(dst)
            self.assertFalse(ok)
            all_codes = {i.code for r in reps for i in r.errors}
            self.assertIn("E_NO_PROBE_BOUNCE", all_codes)

    def test_ai_signer_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            src = REPO_ROOT / "examples" / "brownfield-slow-onboarding"
            dst = Path(d) / "bf"
            shutil.copytree(src, dst)
            brief = (dst / "06-brief.md").read_text(encoding="utf-8").replace("Alex Lindqvist", "Claude")
            (dst / "06-brief.md").write_text(brief, encoding="utf-8")
            ok, reps = run_definition_gate(dst)
            self.assertFalse(ok)
            all_codes = {i.code for r in reps for i in r.errors}
            self.assertIn("E_INVALID_SIGNER", all_codes)


if __name__ == "__main__":
    unittest.main()
