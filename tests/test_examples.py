import unittest
from pathlib import Path

from discover.gate import run_definition_gate

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestWorkedExamples(unittest.TestCase):
    def test_brownfield_example_passes_gate(self):
        ws = REPO_ROOT / "examples" / "brownfield-slow-onboarding"
        ok, reps = run_definition_gate(ws)
        errors = [i.to_dict() for r in reps for i in r.errors]
        self.assertTrue(ok, f"Brownfield example failed gate: {errors}")

    def test_greenfield_example_passes_gate(self):
        ws = REPO_ROOT / "examples" / "greenfield-local-receipts"
        ok, reps = run_definition_gate(ws)
        errors = [i.to_dict() for r in reps for i in r.errors]
        self.assertTrue(ok, f"Greenfield example failed gate: {errors}")


if __name__ == "__main__":
    unittest.main()
