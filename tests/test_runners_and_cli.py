import json
import tempfile
import unittest
from pathlib import Path

from discover.cli import main as cli_main
from discover.config import _parse_toml_fallback, load_toml_file
from discover.runners import _extract_pi_json_mode_text

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestConfigAndRunners(unittest.TestCase):
    def test_toml_configs_parse(self):
        for p in [
            REPO_ROOT / "schemas" / "config.example.toml",
            REPO_ROOT / "templates" / "config.toml",
            REPO_ROOT / "adapters" / "brownfield-product.toml",
            REPO_ROOT / "adapters" / "greenfield-market.toml",
        ]:
            parsed = load_toml_file(p)
            self.assertIsInstance(parsed, dict)
        fb = _parse_toml_fallback((REPO_ROOT / "schemas" / "config.example.toml").read_text(encoding="utf-8"))
        self.assertEqual(fb["default_backend"], "mock")
        self.assertEqual(fb["backends"]["claude"]["bin"], "claude")
        self.assertIn("read-only", fb["backends"]["codex"]["argv"])

    def test_pi_json_mode_extractor(self):
        raw = "\n".join([
            json.dumps({"type": "turn_start"}),
            json.dumps({"type": "message_end", "message": {"content": [{"type": "text", "text": '{"ok": true}'}]}}),
        ])
        self.assertEqual(_extract_pi_json_mode_text(raw), '{"ok": true}')

    def test_end_to_end_cli_mock_pipeline(self):
        with tempfile.TemporaryDirectory() as d:
            droot = Path(d) / ".discovery"
            self.assertEqual(cli_main(["--discovery-dir", str(droot), "init", "e2e", "--tier", "2"]), 0)
            ws = droot / "e2e"

            (ws / "01-anchor.md").write_text(
                "---\nslug: e2e\nprofile: brownfield-product\ntier: 2\n---\n"
                "## Raw Friction or Anomaly\nRetries spike.\n"
                "## Current Presented Problem (Tentative)\nTimeout too short.\n"
                "## Suspected Assumptions\nAssuming network issue.\n"
                "## Why It Might Matter\nOps spends 3h/week.\n",
                encoding="utf-8",
            )
            self.assertEqual(
                cli_main(["--discovery-dir", str(droot), "run", "cartographer", "e2e", "--backend", "mock"]),
                0,
            )
            # Blind-framer MUST fail before human-frames.md is written
            self.assertEqual(
                cli_main(["--discovery-dir", str(droot), "run", "blind-framer", "e2e", "--backend", "mock"]),
                1,
            )
            (ws / "03-frames" / "human-frames.md").write_text(
                "## Frame H1: Replica lag\nReplica reads lag behind primary writes causing retries.\n\n"
                "## Frame H2: Client bug\nRetry loop lacks exponential backoff and floods server.\n",
                encoding="utf-8",
            )
            self.assertEqual(
                cli_main(["--discovery-dir", str(droot), "run", "blind-framer", "e2e", "--backend", "mock"]),
                0,
            )
            self.assertEqual(
                cli_main(["--discovery-dir", str(droot), "run", "falsifier", "e2e", "--frame-id", "all", "--backend", "mock"]),
                0,
            )
            self.assertTrue((ws / "04-falsification" / "frame-h1.json").exists())
            self.assertTrue((ws / "04-falsification" / "frame-b1.json").exists())
            self.assertEqual(cli_main(["--discovery-dir", str(droot), "lint", "e2e"]), 0)

            # Dry-run checks backend argv generation cleanly
            self.assertEqual(
                cli_main(["--discovery-dir", str(droot), "run", "blind-framer", "e2e", "--backend", "codex", "--dry-run"]),
                0,
            )
            self.assertEqual(
                cli_main(["--discovery-dir", str(droot), "run", "falsifier", "e2e", "--frame-id", "B1", "--backend", "claude", "--dry-run"]),
                0,
            )
            self.assertEqual(
                cli_main(["--discovery-dir", str(droot), "run", "falsifier", "e2e", "--frame-id", "B1", "--backend", "pi", "--dry-run"]),
                0,
            )
            self.assertEqual(
                cli_main(["--discovery-dir", str(droot), "run", "cartographer", "e2e", "--backend", "opencode", "--dry-run"]),
                0,
            )

    def test_install_skills_with_claude_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "user-repo"
            target.mkdir()
            self.assertEqual(cli_main(["install-skills", str(target), "--claude-symlink"]), 0)
            self.assertTrue((target / ".agents" / "skills" / "problem-discovery" / "SKILL.md").exists())
            self.assertTrue((target / ".claude" / "skills").is_symlink())
            self.assertTrue((target / ".claude" / "skills" / "friction-intake" / "SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()
