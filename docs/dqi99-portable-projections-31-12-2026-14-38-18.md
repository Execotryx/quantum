# DQI99 comparison on Linux and macOS

Created 31-12-2026-14-38-18 (UTC+05:00).

The first [Linux](https://github.com/Execotryx/quantum/actions/runs/52940554781/job/163905412653) and [macOS](https://github.com/Execotryx/quantum/actions/runs/52940554781/job/163905412200) runs both failed the same equality test. On each platform six of the eight hypothetical three-error scores differed from the Windows reference by one unit in the last place and two differed by two units. The largest absolute discrepancy was approximately 1.42 × 10⁻¹⁴.

The [test](../tests/test_dqi99_evidence.py) allows up to two units in the last place only for `at_three_errors`. It still compares the rest of the receipt exactly, including the measured estimates, samples, counts, sets of passing errors and threshold decisions. This keeps the existing numerical evidence intact and adds no computation to the verifier. Neither the scoring code nor the [submitted archive](dqi99-refit-submission-31-12-2026-14-32-24.md) changed.
