# DQI affine width witness

The measured v227 decoder needs at most 882 qubits to meet the
companion-dependent development budget with its measured gate count.
The rank screen tests a fixed affine encoding at ten exact circuit
cuts. For a common classical frame, the affine span of the sampled
900-wire values must have dimension at most the proposed encoded
width. This is a necessary condition at each cut.
[Measured execution and width budget](degree35-dqi-v227-landmarks-07-12-2026-05-47-06.md)

The witness uses 1,024 seeded weight-35 syndromes, one fixed runtime
mask, and replays every active X-basis measurement at outcome zero for
the wire values. It preserves the guarded reset and outcome-bit write.
The native reset used in the replay can introduce random phases. The
unmodified circuit therefore verifies the phase independently on the
same inputs. Both lanes check the final syndrome and scratch. Taking differences
relative to the first shot removes the constant term before binary
row reduction. The receipt binds the pinned circuit, landmark receipt
and each sampled wire matrix.

The result applies to fixed affine re-encoding of the sampled cuts
with that mask and outcome assignment. A smaller rank leaves a
possibility that requires a constructive encoding and further verifier
evidence. A nonlinear re-encoding or a decoder with different stored
state has its own resource analysis.

## Result

The unmodified native circuit passed phase, syndrome and scratch checks
on all **1,024** weight-35 shots. The fixed-outcome replay accounted
for all **80,632** HMR sites and restored the syndrome and scratch on
the same inputs. A reduced native fixture confirmed that the reset
instruction can add random phase, which explained the first replay's
phase discrepancy.
Google Cloud Shell reproduced the WSL ranks on all 1,024 shots.
[Cloud receipt](evidence/aggregate36-20261126/dqi-v227-width-witness-cloud.json)

| Cut | Observed affine rank |
|---|---:|
| Before quantum decoder to field 1 | 840 |
| Field 1 entry and exit | 864 |
| Field 2 entry and exit | 852 |
| Before root-1330 phase to field 3 | 890 |
| Field 3 entry and exit | **898** |
| Field 4 entry and decoder return | 864 |
| Final output | 840 |

Fixed affine representations of the sampled field-3 wire states need
at least **898** bits. A reduction from Q900 to Q898, if realizable
throughout the circuit, would still leave at least **11,125** mean
charged gates to remove at the companion-dependent development budget.
The best complete cloud comparison remains **33.20483975**.
