# Qualify a v259 portfolio at 33.6

## Why

The [paired Q900 results](../../../docs/evidence/dqi-triple-fusion-20261212/registration.json) scored 33.57490173 and 33.57497245. Each incurred one DQI value error. A verified chemistry component from the [v259 catalog](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits/versions/259) reduces the projected development shortfall to 2.98963 Q36 equivalents. The existing carry rewrite saves 9.75 before spending 67 on sign recovery. A materially cheaper recovery or a different carry schedule could close the gap.

The lower-cost public decoder still fails four historical replays. A score improvement and a decoder repair need independent evidence.

## What Changes

- Establish an immutable comparison control with retained triple-fusion Q900, the original Q36 and all sixteen v259 chemistry files. Preserve the old comparison and its exact inputs.
- Prioritize bounded, reversible five- and six-product sign synthesis. Investigate a three-wire carry schedule if recovery is too expensive. Keep positive partial gains for composition.
- Use the measured residual shortfall to size an ANGLE synthesis search on five transitions with one-body refitting. Keep the rank-44 alternative conditional on a distinct numerical witness.
- Diagnose DQI failures independently. Treat the public decoder as a separate whole-member comparison. Admit a correction only after causal replay and native checks.
- Rank complete combinations before committing to one fresh paired full verification. Publish both role results, residual defects and reasons for stopping.

## Capabilities

### New Capabilities

- `v259-portfolio-comparison` — control identity, budget, selection and paired verification.
- `q36-recovery-synthesis` — resource-constrained sign and carry synthesis with value and phase proofs.
- `v259-angle-resynthesis` — numerical and reversible changes to the chemistry family.
- `v259-dqi-restoration` — independent fault isolation, public comparison and repair qualification.

### Modified Capabilities

None. The v245 replay, [carry experiment](../test-q36-carry-loan/tasks.md) and [earlier DQI study](../repair-dqi-restoration-and-price-arithmetic/tasks.md) retain their original gates.

## Impact

Add offline research drivers, tests, provenance records and a versioned comparison path using the pinned official verifier. The change leaves the verifier, baseline constants, old certificates, submission workflow and cloud defaults unchanged. No external upload is in scope.

Read [design](design.md), [research input hashes](research-inputs.json) and [tasks](tasks.md) in that order. The input hashes identify evidence and a comparison control. They confer no eligibility or score.
