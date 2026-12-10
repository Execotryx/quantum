import unittest
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from qcompile.invsqrt.checkpoint_model import (
    REMAINDER_WIRES,
    ROOT_WIRES,
    SCALE_WIRES,
    WORD_WIRES,
    WeightedWordCheckpoint,
    read_word,
)
from qcompile.invsqrt.checkpoint_search import InterpolatedCurvature
from qcompile.io import sha256, write_json
from tools.degree35_budget import (
    CURRENT_FREEZE,
    CURRENT_SHA256,
    OPTIMIZATION_BASE,
    OPTIMIZATION_FREEZE,
    OPTIMIZATION_SHA256,
    ROOT,
    allowance,
    current_frontier,
    receipt_cost,
    verify_current_freeze,
    verify_freeze,
    verify_optimization_freeze,
)


class PlanTests(unittest.TestCase):
    def test_joint_dqi_budgets(self) -> None:
        baselines = {"dfthcsos": 3355599588.3155375, "dqi": 24439461432712.35, "invsqrt": 2076774.233715282}
        costs = {"invsqrt": Fraction(56000), "dfthcsos": Fraction(230000000)}
        first = allowance(baselines, costs, width=900)
        second = allowance(baselines, {**costs, "invsqrt": Fraction(58000)}, width=900, failures=8)
        self.assertAlmostEqual(first["component_ceiling"] / 1e9, 308.411848622, places=8)
        self.assertAlmostEqual(second["component_ceiling"] / 1e9, 297.776957290, places=8)
        self.assertLess(second["mean_gate_ceiling"], first["mean_gate_ceiling"])
        bound = Fraction(first["exact_component_ceiling"])
        dev_bound = Fraction(first["exact_development_component_ceiling"])
        self.assertEqual(dev_bound, bound * Fraction(19, 20))
        self.assertTrue(allowance(baselines, {**costs, "dqi": bound})["clears_35"])
        self.assertFalse(allowance(baselines, {**costs, "dqi": bound + Fraction(1, 100)})["clears_35"])
        self.assertTrue(allowance(baselines, {**costs, "dqi": dev_bound})["clears_development_margin"])
        self.assertFalse(
            allowance(baselines, {**costs, "dqi": dev_bound + Fraction(1, 100)})["clears_development_margin"]
        )
        remaining = allowance(baselines, {"dfthcsos": costs["dfthcsos"], "dqi": Fraction("305778717495.14")})
        self.assertAlmostEqual(remaining["component_ceiling"], 56482.23, places=2)
        for invalid in (
            lambda: allowance(baselines, costs, width=0),
            lambda: allowance(baselines, costs, width=900, shots=0),
            lambda: allowance(baselines, costs, width=900, failures=-1),
            lambda: allowance(baselines, costs, width=900, shots=1024, failures=1025),
            lambda: allowance(baselines, costs, margin=Fraction(1)),
        ):
            with self.assertRaises(ValueError):
                invalid()

    def test_versioned_freeze_requires_independent_manifest_and_canonical_inputs(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "registration.json"
            self.assertEqual(sha256(OPTIMIZATION_FREEZE), OPTIMIZATION_SHA256)
            trusted = OPTIMIZATION_FREEZE.read_bytes()
            for raw in (
                trusted.replace(b'"7e1d1d91fe04"', b'"substituted"'),
                trusted.replace(b'"uv.lock"', b'"omitted.lock"'),
                trusted.replace(OPTIMIZATION_BASE.encode(), b"0" * 40),
            ):
                path.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "trusted digest"):
                    verify_optimization_freeze(root, path)
            path.write_bytes(b'{"format":"wrong","format":"degree35-optimization-freeze-v1"}')
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                verify_optimization_freeze(root, path, sha256(path))
            path.write_bytes(trusted)
            with self.assertRaisesRegex(ValueError, "Missing pinned input"):
                verify_optimization_freeze(root, path)
            # Model an independently pinned but defective registration, with prior paths present.
            record = {
                "format": "degree35-optimization-freeze-v1",
                "parent_commit": OPTIMIZATION_BASE,
                "controls_registration": "../uv.lock",
                "selected_controls": dict.fromkeys(("invsqrt", "dfthcsos", "dqi"), "test"),
                "inputs": {"../uv.lock": "a" * 64},
            }
            path.unlink()
            write_json(path, record)
            with self.assertRaisesRegex(ValueError, "Invalid pinned input"):
                verify_optimization_freeze(root, path, sha256(path))

    def test_freeze_rejects_changed_backend_and_metric(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            lock = {}
            for name, path in (
                ("metric", "vendor/metric/google-quantum-ai-metric.ipynb"),
                ("backend", "vendor/backend.json"),
            ):
                item = root / path
                item.parent.mkdir(parents=True, exist_ok=True)
                item.write_text(name)
                lock[name] = {"path": path, "sha256": sha256(item)}
            write_json(root / "contracts/sources.lock.json", {"sources": lock})
            write_json(root / "control.json", {"baseline_costs": {}})
            pins = {item["path"]: item["sha256"] for item in lock.values()}
            pins.update(
                {name: sha256(root / name) for name in ("control.json", "contracts/sources.lock.json")}
            )
            record = {"format": "portfolio-v5", "inputs": pins, "controls_registration": "control.json"}
            self.assertEqual(verify_freeze(root, record), {})
            for item in lock.values():
                path = root / item["path"]
                before = path.read_bytes()
                path.write_bytes(b"different")
                with self.assertRaisesRegex(ValueError, "Frozen bytes changed"):
                    verify_freeze(root, record)
                path.write_bytes(before)

    def test_current_frontier_uses_bound_receipts_and_preserves_evidence_classes(self) -> None:
        record = verify_current_freeze(ROOT, CURRENT_FREEZE)
        result = current_frontier(record)
        self.assertEqual(result["registration_sha256"], CURRENT_SHA256)
        self.assertFalse(result["runtime_inputs_verified"])
        self.assertAlmostEqual(result["public_cloud_comparison"]["observed_score"], 33.20483975308007)
        self.assertAlmostEqual(
            result["historical_rebuilt_archive"]["roles"]["confirmation"]["observed_score"],
            26.783031917711348,
        )
        components = result["component_observations"]
        self.assertEqual(components["v245-chemistry"]["evidence_class"], "official_component")
        self.assertEqual(components["tony-dqi"]["source_status"], "rebuilt_pending_qualification")
        self.assertEqual(Fraction(components["tony-dqi"]["exact_cost"]), Fraction("305794457804.63184"))
        planning = result["projections"]["v245-public-combination"]["budget"]
        self.assertAlmostEqual(planning["projected_score"], 33.5992006960155)
        dqi = Fraction(planning["component_ceilings"]["dqi"]["release"])
        self.assertAlmostEqual(float(dqi) / 1e9, 270.51413279, places=4)
        self.assertAlmostEqual(
            float(Fraction(planning["exact_required_cost_product_reduction"])), 0.11532688, places=6
        )
        self.assertFalse(planning["clears_35"])

    def test_current_freeze_rejects_replaced_bytes_before_reading_receipts(self) -> None:
        with TemporaryDirectory() as temp:
            path = Path(temp) / "registration.json"
            path.write_bytes(CURRENT_FREEZE.read_bytes().replace(b"v245-chemistry", b"replaced"))
            with self.assertRaisesRegex(ValueError, "trusted digest"):
                verify_current_freeze(ROOT, path)
            path.write_bytes(CURRENT_FREEZE.read_bytes())
            with self.assertRaisesRegex(ValueError, "Missing pinned input"):
                verify_current_freeze(Path(temp), path)
        for value in (True, "Infinity", -1, "0", float("nan"), "1/0"):
            with self.assertRaises(ValueError):
                receipt_cost(value)

    def test_checkpoint_bit_order_and_rounding(self) -> None:
        coefficients = [(0, 0, 0)] * 256
        coefficients[0] = (10, -(1 << 18), 0)
        coefficients[128] = (22, 0, 0)
        model = WeightedWordCheckpoint(tuple(coefficients), 10)
        first = (1 << ROOT_WIRES[0]) | (1 << WORD_WIRES[1])
        second = first | (1 << ROOT_WIRES[-1]) | (1 << SCALE_WIRES[0])
        # A weighted word of two contributes exactly -1; a word of one gives a -0.5 tie rounded up.
        tie = first | (1 << WORD_WIRES[0])
        np.testing.assert_array_equal(
            model.phase64(np.array([first, second, tie], dtype=np.uint64)),
            np.array([9 << 14, 22 << 15, 10 << 14], dtype=np.uint64),
        )

    def test_curvature_matches_scalar_for_every_remainder(self) -> None:
        row = ((1 << 41) + 2048, -(1 << 41) + 2048, (1 << 42) - 2048)
        control = WeightedWordCheckpoint((row,) * 256, 10)
        states = np.array(
            [
                sum(((r >> bit) & 1) << wire for bit, wire in enumerate(REMAINDER_WIRES[3:]))
                for r in range(1024)
            ],
            dtype=np.uint64,
        )
        for low_bits in (5, 6, 7):
            cell = 1 << low_bits
            for fractional in (28, 40):
                model = InterpolatedCurvature(control, low_bits, fractional)
                quantum = 1 << (40 - fractional)
                const, slope, curve = [(value + quantum // 2) // quantum for value in row]
                expected = []
                unrounded = []
                for r, raw in enumerate(read_word(states, WORD_WIRES)):
                    low = r % cell
                    square = r * r + low * (cell - low) - cell * cell // 8
                    word = (int(raw) ^ 1) - 1
                    phase = const + (slope * word + 2**18) // 2**19 + (curve * square + 2**19) // 2**20
                    expected.append((phase << (54 - fractional)) % (1 << 64))
                    if fractional == 28:
                        unrounded.append(
                            ((const << 26) + (slope * word << 7) + (curve * square << 6)) % (1 << 64)
                        )
                np.testing.assert_array_equal(model.phase64(states), np.asarray(expected, dtype=np.uint64))
                if fractional == 28:
                    exact = InterpolatedCurvature(control, low_bits, fractional, round_products=False)
                    np.testing.assert_array_equal(
                        exact.phase64(states), np.asarray(unrounded, dtype=np.uint64)
                    )
                    midpoint = InterpolatedCurvature(
                        control, low_bits, fractional, round_products=False, omit_low_remainder_bits=1
                    )
                    corrections = [
                        (curve * (2 * (r >> low_bits) + 1) * (1 - 2 * (r & 1))) << (5 + low_bits)
                        for r in range(1024)
                    ]
                    expected_midpoint = [
                        (v + adjustment) % (1 << 64)
                        for v, adjustment in zip(unrounded, corrections, strict=True)
                    ]
                    np.testing.assert_array_equal(
                        midpoint.phase64(states, normalized=True),
                        np.asarray(expected_midpoint, dtype=np.uint64),
                    )
                    for cut in (24, 27, 30):
                        rounded = InterpolatedCurvature(
                            control, low_bits, fractional, round_products=False, drop_phase64_bits=cut
                        )
                        expected_once = [
                            ((v + (1 << (cut - 1))) & -(1 << cut)) % (1 << 64) for v in unrounded
                        ]
                        np.testing.assert_array_equal(
                            rounded.phase64(states), np.asarray(expected_once, dtype=np.uint64)
                        )


if __name__ == "__main__":
    unittest.main()
