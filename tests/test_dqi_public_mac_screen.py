from io import BytesIO
from random import Random

from tools.dqi_public_mac_screen import Accumulations, screen


def binary_span(vectors: list[int]) -> set[int]:
    span = {0}
    for vector in vectors:
        span |= {row ^ vector for row in span}
    return span


def test_suffix_packing_matches_exhaustive_windows():
    rng = Random(35)
    for _ in range(80):
        gates = []
        for _ in range(12):
            a, b = rng.sample(range(1, 16), 2)
            d = rng.choice(
                [
                    wire
                    for wire in range(1, 16)
                    if not ((a & wire).bit_count() & 1 or (b & wire).bit_count() & 1)
                ]
            )
            gates.append((a, b, d))

        accumulation = Accumulations(field_width=1, replacement_gates=2)
        best = [0]
        for stop, gate in enumerate(gates, 1):
            accumulation.add(*gate)
            earliest = stop
            gain = best[-1]
            for start in range(stop):
                terms = gates[start:stop]
                controls = binary_span([v for a, b, _ in terms for v in (a, b)])
                directions = binary_span([d for _, _, d in terms])
                if (
                    len(controls) <= 4
                    and len(directions) <= 2
                    and all((v & d).bit_count() % 2 == 0 for v in controls for d in directions)
                ):
                    earliest = min(earliest, start)
                    gain = max(gain, best[start] + stop - start - 2)
            best.append(gain)
            assert accumulation.best == best
            assert accumulation.start == earliest


def test_native_phase_and_guard_fences():
    gate = b"CCX q0 q1 q2\n"
    body = gate * 21 + b"CZ q3 q1 if b0\n" + gate * 22 + b"CCX q0 q1 q3 if b0\n"
    strict = screen(BytesIO(body), len(body), 4, transparent_phase=False)
    relaxed = screen(BytesIO(body), len(body), 4, transparent_phase=True)
    assert strict["direct_mac_gate_savings_ceiling"] == 0
    assert relaxed["direct_mac_gate_savings_ceiling"] == 1
    assert relaxed["inline_guarded_ccx"] == 1
    assert relaxed["maximal_window_histogram"] == {43: 1}


def test_affine_transport_detects_a_nonlinear_dependency():
    body = b"CCX q0 q1 q2\nSWAP q2 q3\nCCX q3 q1 q4\n"
    result = screen(BytesIO(body), len(body), 5, transparent_phase=True)
    assert result["maximal_window_histogram"] == {1: 1}
