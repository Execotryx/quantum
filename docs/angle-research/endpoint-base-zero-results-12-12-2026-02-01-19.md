# ANGLE BASE zero completion

**2026-12-12 02:01:19 +05:00.**

The original slot-zero `zero` arm ran 100,000 registered epochs from
the admitted implementation `3873fab4267800bedd08c9694acf1f4a03726dac`.
It verified 64 of 64 snapshot records and 3 distinct complete
bodies. The lowest independently verified body cost was 5,578 CCX,
with 125,416 CX, peak work of 18 qubits and 16 charged operations in the
fixed wrapper per visit. Supervised computation took 187.20 seconds.

The three distinct factor snapshots all compiled and passed. The other
61 snapshots refer to checked identical snapshots in the same arm.

The [exact run archive](../evidence/angle-base-zero-20261212/base-zero.zip)
includes tensor and factor identities, all attempts, saved body and
wrapped member, independent checks and attribution for each complete
circuit. The scientific scope is portable slot-zero verification.
