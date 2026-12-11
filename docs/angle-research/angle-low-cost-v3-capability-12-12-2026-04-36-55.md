# ANGLE v3 production-shape capability

2026-12-12 04:36:55 +05:00

The corrected implementation at `7b1b57b3ec6f7d0e1f9d38f9418de00439cc5da0` passed the
production-shape capability. It reproduced the complete 94-dimensional
initial quotient and the planted 94 reductions on 2,380 physical
addresses, including every alias. Both actual oracles recovered
witnesses. The saved literal encoder and inverse passed all 4,760
endpoint checks at 94 encoder CCX and 188 body CCX. The complete
supervised computation took 52.96 seconds.

The first registration stopped before the oracle searches because its
capability worker used an incorrect query-limit key. The correction used
a distinct approved commit and external campaign. Both terminal
receipts and their exact original artifacts are retained.

- [Initial registration and stopped receipt](../evidence/angle-v3-capability-20261212/initial/capability.zip)
- [Requalified source, exact tapes and independent replay](../evidence/angle-v3-capability-20261212/requalification/capability.zip)
