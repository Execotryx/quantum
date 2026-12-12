# ANGLE v3 original witness screen

2026-12-12 04:57:16 +05:00

The original post-q22 cut returned `complete_no_witness`. Both registered
grammars finished with zero retained candidates. No seed qualified for the
original pilot, so the pilot and five-member family stayed gated. The pilot
body, family cost and matched comparison are unavailable.

## Fixed-prefix budget

The literal-left control reproduced **0 positive anchors out of 106**.
Each frozen q22 prefix independently reopened and replayed against all
4,760 physical endpoint states for its member.

| Original slot | Decoder floor | Prefix CCX | Remaining rank | Fixed-prefix floor |
|---|---:|---:|---:|---:|
| 0 | 95 | 13 | 94 | 107 |
| 1 | 90 | 13 | 89 | 102 |
| 2 | 90 | 13 | 89 | 102 |
| 3 | 90 | 13 | 89 | 102 |
| 4 | 90 | 13 | 89 | 102 |

The fixed-prefix floors sum to **515**. Slots 1–4 reserve 408 CCX, giving
`C0 = min(225, 585 − 408) = 177` encoder CCX. That makes 354 CCX the
operative upper bound for a complete slot-zero body. These are registered
budget bounds. The screen produced no complete body to price.

## Witness searches

| Grammar | Completed queries | GF(2) eliminations | Local passes | Time used / reserved |
|---|---:|---:|---:|---:|
| G1, weight-two left parity with the complete right-space test | 5,565 / 5,565 | 5,566 | 0 | 78.50 / 900 s |
| G2, fixed-target two-product system with paired literal left controls | 43,680 / 43,680 | 43,680 | 0 | 443.74 / 1,800 s |

Every G1 anchor had a vanishing right-product quotient across its joint
kernel. Every G2 system was inconsistent. The archived attempts cover the
registered order exactly, including all 5,460 pairs for each target wire
q23–q30. The independent closeout reconciled both attempt meters and the
empty retained-component lists. The attempt ledgers carry the G1 kernel
certificates and G2 dual witnesses for further checking. The result applies
to these grammars on the pinned original slot-zero support.

The supervisor completed all six phases in 627.87 seconds of compute
time. Peak charged cgroup memory was 224,059,392 bytes under the 4 GiB cap.
The earlier screen stopped at a query-cap lookup before starting G1.
The corrected source binds the registered cap and passed a fresh
production-shape capability before this new registration. Both screen
attempts retain their original receipts.

## Source and evidence

| Identity | Digest |
|---|---|
| Frozen base | `1735490da076e16f58fe587a88c57f9751ce48dc` |
| Approved implementation | `4b81c7a91277af00e4f6b942b7c7f4f8b827894c` |
| Witness execution HEAD | `031727c22eddd9d92b9ae37197fc8a04eb13e025` |
| Dependency closure | `6e1e20dcb92950384f742cc1aa45b06ab1e745b3d7563e3562a3aad59d9f2b66` |
| Policy | `ccb3d9f5912f88f72ed443af770f6a928c81aee743935752cf837d60068002f0` |
| Corrected registration | `721810b0a35bafc373b7ac7aaf98a0a648184268fc9d0d6eb0a4433f21056e44` |
| Supervisor final | `8f8336e44d844c41b9b4cd1ed4d148f5e421b3f7f11e94280064a71b0f2b1927` |
| Independent witness decision | `a0c7f157cbdcf19a954cbc7619296ef666cd14d1f24e8e04add77021865cf3a4` |

- [Corrected run with five prefix tapes, ordered attempts, and verification](../evidence/angle-v3-witness-20261212/corrected-screen/original-witness.zip) · [Archive digest](../evidence/angle-v3-witness-20261212/corrected-screen/original-witness-archive.json)
- [Stopped first run](../evidence/angle-v3-witness-20261212/initial-screen/original-witness.zip) · [Archive digest](../evidence/angle-v3-witness-20261212/initial-screen/original-witness-archive.json)
- [Capability and source requalification](angle-low-cost-v3-capability-12-12-2026-04-36-55.md) · [Method and circuit attribution](angle-low-cost-v3-implementation-12-12-2026-04-24-39.md)
- [OpenSpec checklist](../../openspec/changes/probe-angle-low-cost-payload-v3/tasks.md)
