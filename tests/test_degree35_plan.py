from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from qcompile.invsqrt.checkpoint_model import ROOT_WIRES, SCALE_WIRES, WORD_WIRES, WeightedWordCheckpoint
from qcompile.io import sha256, write_json
from tools.degree35_budget import allowance, verify_freeze


class PlanTests(unittest.TestCase):
    def test_joint_dqi_budgets(self) -> None:
        baselines = {"dfthcsos": 3355599588.3155375, "dqi": 24439461432712.35, "invsqrt": 2076774.233715282}
        costs = {"invsqrt": Fraction(56000), "dfthcsos": Fraction(230000000)}
        first = allowance(baselines, costs, width=900)
        second = allowance(baselines, {**costs, "invsqrt": Fraction(58000)}, width=900, failures=8)
        self.assertAlmostEqual(first["component_ceiling"] / 1e9, 308.411848622, places=8)
        self.assertAlmostEqual(second["component_ceiling"] / 1e9, 297.776957290, places=8)
        self.assertLess(second["mean_gate_ceiling"], first["mean_gate_ceiling"])
        self.assertTrue(allowance(baselines, {**costs, "dqi": Fraction(first["exact_component_ceiling"])})["clears_35"])

    def test_freeze_rejects_changed_backend_and_metric(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            lock = {}
            for name, path in (("metric", "vendor/metric/google-quantum-ai-metric.ipynb"), ("backend", "vendor/backend.json")):
                item = root / path
                item.parent.mkdir(parents=True, exist_ok=True)
                item.write_text(name)
                lock[name] = {"path": path, "sha256": sha256(item)}
            write_json(root / "contracts/sources.lock.json", {"sources": lock})
            write_json(root / "control.json", {"baseline_costs": {}})
            pins = {item["path"]: item["sha256"] for item in lock.values()}
            pins.update({name: sha256(root / name) for name in ("control.json", "contracts/sources.lock.json")})
            record = {"format": "portfolio-v5", "inputs": pins, "controls_registration": "control.json"}
            self.assertEqual(verify_freeze(root, record), {})
            for item in lock.values():
                path = root / item["path"]
                before = path.read_bytes()
                path.write_bytes(b"different")
                with self.assertRaisesRegex(ValueError, "Frozen bytes changed"):
                    verify_freeze(root, record)
                path.write_bytes(before)

    def test_checkpoint_bit_order_and_rounding(self) -> None:
        coefficients = [(0, 0, 0)] * 256
        coefficients[0] = (10, -(1 << 18), 0)
        coefficients[128] = (22, 0, 0)
        model = WeightedWordCheckpoint(tuple(coefficients), 10)
        first = (1 << ROOT_WIRES[0]) | (1 << WORD_WIRES[1])
        second = first | (1 << ROOT_WIRES[-1]) | (1 << SCALE_WIRES[0])
        # A weighted word of two contributes exactly -1; a word of one gives a -0.5 tie rounded up.
        tie = first | (1 << WORD_WIRES[0])
        np.testing.assert_array_equal(model.phase64(np.array([first, second, tie], dtype=np.uint64)),
                                      np.array([9 << 14, 22 << 15, 10 << 14], dtype=np.uint64))


if __name__ == "__main__":
    unittest.main()
