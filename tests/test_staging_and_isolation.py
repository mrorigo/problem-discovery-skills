import json
import stat
import tempfile
import unittest
from pathlib import Path

from discover.staging import FORBIDDEN_FILENAMES, build_static_prompt, cleanup_stage, stage_role_workspace
from discover.workspace import init_workspace

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestStagingIsolation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.droot = Path(self.tmp.name) / ".discovery"
        self.ws = init_workspace(self.droot, "demo", REPO_ROOT / "templates")
        (self.ws / "02-evidence.jsonl").write_text(
            json.dumps({
                "id": "E-001",
                "epistemic_tag": "observed_log",
                "source_ref": "log://1",
                "raw_excerpt": "timeout"
            }) + "\n",
            encoding="utf-8",
        )
        (self.ws / "03-frames" / "human-frames.md").write_text(
            "## Frame H1: Alpha\nAlpha causal explanation here.\n\n## Frame H2: Beta\nBeta causal explanation here.\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_blind_framer_contains_only_evidence_and_schema(self):
        sdir, manifest = stage_role_workspace("blind-framer", self.ws, REPO_ROOT)
        try:
            files = {p.name for p in sdir.rglob("*") if p.is_file()}
            self.assertEqual(files, {"02-evidence.jsonl", "schema.json", ".manifest.json"})
            for bad in FORBIDDEN_FILENAMES:
                self.assertNotIn(bad, files)
            ev_mode = (sdir / "02-evidence.jsonl").stat().st_mode
            self.assertFalse(ev_mode & stat.S_IWUSR)
            self.assertEqual(manifest["staged_files"], ["02-evidence.jsonl", "schema.json"])
        finally:
            cleanup_stage(sdir)
        self.assertFalse(sdir.exists())

    def test_falsifier_extracts_strictly_one_human_frame(self):
        sdir, _ = stage_role_workspace("falsifier", self.ws, REPO_ROOT, frame_id="H1")
        try:
            files = {p.name for p in sdir.rglob("*") if p.is_file()}
            self.assertEqual(files, {"02-evidence.jsonl", "frame.json", "schema.json", ".manifest.json"})
            frame_text = (sdir / "frame.json").read_text(encoding="utf-8")
            self.assertIn("Alpha", frame_text)
            self.assertNotIn("Beta", frame_text)
        finally:
            cleanup_stage(sdir)

    def test_cartographer_refuses_forbidden_source_file(self):
        with self.assertRaises(RuntimeError):
            stage_role_workspace(
                "cartographer",
                self.ws,
                REPO_ROOT,
                domain_files=[self.ws / "01-anchor.md"],
            )

    def test_static_prompt_replaces_placeholders_without_leaking_anchor(self):
        (self.ws / "01-anchor.md").write_text("SECRET_HYPOTHESIS_TOKEN", encoding="utf-8")
        prompt = build_static_prompt("blind-framer", REPO_ROOT, profile="brownfield-product")
        self.assertNotIn("SECRET_HYPOTHESIS_TOKEN", prompt)
        self.assertNotIn("{{PROFILE}}", prompt)


if __name__ == "__main__":
    unittest.main()
