# DQI forward triple compilation

12 December 2026, Asia/Qyzylorda. The [OpenSpec](../openspec/changes/implement-dqi-triple-fusion/tasks.md) follows the [product audit](dqi-product-audit-12-12-2026-17-41-03.md) and [joint analysis](dqi-joint-12-12-2026-18-02-59.md).

The builder processes nine disjoint forward triples. It checks the unmodified assembly and control KMB, tests commuting cancellations, schedules dependencies and shares XOR fanouts with restored pivots. Products are interned by their exact input expressions. The proof checks final values, measured and reset expressions, destination bits and event order. The separate paired comparison uses a public Q36 circuit and all sixteen public chemistry files. A lower CX count alone carries no DQI score credit.

## Source comparison

Two separate invocations produced identical [build records](evidence/dqi-triple-fusion-20261212/build.json) and the same serialized decoder, SHA-256 `ed4acd2f02b136dcc762cd7ab0f3c905e64139ca7c7979135c086b203c63c30f`. The record is stored once. The original circuit is [Tony Li and Areeb Ali’s v2 decoder](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2). The assembly digest covers all fifteen fragments. The other members are Márcio Santos’s Q36 inverse square root, Ertuğrul Özer’s factorization and maoxin123’s fifteen loaders. See the [v245 sources and upstream credits](degree35-v245-cloud-chemistry-10-12-2026-04-36-45.md).

| Complete decoder | Original | Compiled |
|---|---:|---:|
| Qubits | 900 | 900 |
| CX | 38,856,018 | 38,804,806 |
| Static CCX + CCZ | 318,972 | 318,972 |
| Mean charged gates, seed 36071 | 316,123.482910 | 316,123.482910 |
| Mean charged gates, seed 36073 | 316,114.655029 | 316,114.655029 |

Both [matched panels](evidence/dqi-triple-fusion-20261212/matched.json) used 4,096 shots per circuit. No value, phase, scratch or mask errors occurred. The saving of 51,212 CX operations produces **0% matched DQI cost improvement**. The 1% gate failed. In the largest triple the operation count fell from 145,784 to 134,510 but the 4,158 CCXs remained, above the 3,570 pilot limit. Across all nine triples the charged count stayed at 567 × 42. No saving is credited to the return path.

## Why a wider algebraic change is needed

The [additional control audit](evidence/dqi-triple-fusion-20261212/control-rank-v2.json) uses the two hash-pinned 1,536-shot snapshot streams from the joint analysis. It independently replays each window to all 900 output wires, collects the 124 reset and measurement values, and records both operands of each middle-layer CCX. Group consecutive sets of 42 CCXs by the original field call. Compute GF(2) ranks modulo a constant and the window inputs.

For the largest triple, the outputs and reset transcript add 804 directions. The first operand bank contributes zero more. The second adds 384. A full field multiplication supplying only its 12 output coordinates can increase the span by at most 12 dimensions. Retaining all middle operands therefore forces at least (804 + 384) / 12 = **99 calls**. Every one of the nine windows attains its original call count under this constraint.

Omitting any single middle group still leaves 384 extra directions. Each further omission can remove at most 12. A budget of 85 calls allows at most 1,020 new directions, so at least 168 must disappear. Consequently **at least 15 of the 33 second-operand groups must change**. This is a necessary condition. It provides no construction. The result assumes fixed affine value maps between whole products with the same endpoints and measured values. Individual AND outputs, history-dependent maps and different representations may evade the bound. The sample certifies a lower bound because any exact implementation must work on these inputs too.

Prioritize a two-output recurrence that bypasses the first intermediate and changes at least those 15 groups. Identify the actual source maps before assuming polynomial recurrence relations. Reject formulas above 85 products or Q900. Preserve the 48 ordered measurements, ordinary reset values and classical readers, then test raw phase and scratch separately. A second route is asymmetric or incomplete-orbit multiplication with at most 41 terms. The [orbit exclusion](dqi-joint-12-12-2026-18-02-59.md) applies only to the complete-orbit symmetric family.
