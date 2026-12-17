import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "shims" / "claude" / "hooks" / "block_anchor_read.py"


class TestClaudeHook(unittest.TestCase):
    def _invoke(self, payload: dict) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(HOOK)],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=False,
        )

    def test_blocks_anchor_and_human_frames(self):
        for path in [
            ".discovery/foo/01-anchor.md",
            ".discovery/foo/03-frames/human-frames.md",
            ".discovery/foo/06-brief.md",
            ".discovery/foo/.state.json",
        ]:
            proc = self._invoke({"tool_input": {"file_path": path}})
            self.assertEqual(proc.returncode, 2, f"Expected block for {path}")

    def test_allows_evidence_and_source_code(self):
        proc = self._invoke({"tool_input": {"file_path": "src/jobs/activate.py"}})
        self.assertEqual(proc.returncode, 0)
        proc2 = self._invoke({"tool_input": {"file_path": ".discovery/foo/02-evidence.jsonl"}})
        self.assertEqual(proc2.returncode, 0)


if __name__ == "__main__":
    unittest.main()
