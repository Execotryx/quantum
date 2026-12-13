"""Replay the earlier linear screen and test every survivor for pair conflicts."""

import argparse
from collections import Counter
from pathlib import Path

from dqi_obstruction_audit import EVIDENCE, FieldTest, span
from dqi_orbit41 import FIELD, pair_cuts, system

from qcompile.io import read_json, sha256, write_json


class Survivors(FieldTest):
    def __init__(self):
        super().__init__()
        self.accepted = []

    def joint(self, labels, tight):
        result = super().joint(labels, tight)
        if result[0]:
            self.accepted.append((labels, result[1], tight))
        return result


def exact_counts(cut):
    """Count ordered 2x2 bracket matrices with each allowed determinant."""
    space = span(cut["null_basis"]) | {0}
    counts = Counter(FIELD.mul(a, b) for a in space for b in space)
    return [sum(n * counts[v ^ FIELD.mul(a, b)] for v, n in counts.items()) for a, b in cut["valid"]]


def representative(x, y):
    """Quotient by exchanging the extras, Frobenius and simultaneous orbit scaling."""
    options = []
    for a, b in ((x, y), (y, x)):
        for k in range(12):
            first = (FIELD.log[a] << k) % FIELD.order
            normalized = first % 105
            second = ((FIELD.log[b] << k) - first + normalized) % FIELD.order
            options.append((FIELD.exp[normalized], FIELD.exp[second]))
    return min(options)


def replay():
    f = Survivors()
    prior = EVIDENCE / "four-block-replay.json"
    if f.orbit_screen() != read_json(prior)["orbit"]:
        raise ValueError("orbit survey changed")
    rejected = []
    by_rank = Counter()
    classes = {}
    for labels, rank, tight in f.accepted:
        # No pair can use this cut if no two labels share at least seven selectors.
        hits = [sum(((v & x).bit_count() & 1) << i for i, x in enumerate(tight)) for v in labels]
        cuts = []
        if any((a & b).bit_count() >= 7 for j, a in enumerate(hits) for b in hits[:j]):
            active, words = system(f, labels)
            if 12 * len(labels) - len(words[0]) + 1 != rank:
                raise ValueError("affine replay changed")
            cuts = pair_cuts(f, active, words)
        key = representative(*labels[-2:])
        reason = next((c for c in cuts if not c["valid"]), None)
        if reason is None:
            reason = next((c for c in cuts if not any(exact_counts(c))), None)
        if reason is not None:
            rejected.append([*labels[-2:], *reason["indices"], "two-products" if reason["valid"] else "span"])
        else:
            by_rank[rank] += 1
        status = (rank, reason is None)
        if classes.setdefault(key, status) != status:
            raise ValueError("symmetry changed result")
    return dict(
        previous=sha256(prior),
        drivers={
            name: sha256(Path(__file__).with_name(name))
            for name in ("dqi_orbit_pair_screen.py", "dqi_orbit41.py", "dqi_obstruction_audit.py")
        },
        joint=len(f.accepted),
        classes=len(classes),
        survivors=sorted([rank, *key] for key, (rank, ok) in classes.items() if ok),
        conflicts=rejected,
        remaining_by_rank=dict(by_rank),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not __debug__ or args.output.exists():
        raise ValueError("use a fresh file and enable assertions")
    write_json(args.output, replay())
