# DQI field multiplication research

Creative Investigator proposed reducing each full GF(4096)
multiply-accumulate to 45 charged gates. The construction uses three
15-term GF(64) products in a quadratic extension. The scan's masked
field pairing has a different interface and its rank remains 12 for
every nonzero mask. [GF(64) circuit](https://arxiv.org/html/2610.22367)
· [Runtime-mask analysis](degree35-dqi-runtime-mask-bound-10-12-2026-04-27-36.md)

Astra reviewed the proposal against the repository and public source.
The earlier D4 audit already verified both the 45-term construction and
Nasir Ali's 42-term interpolation tensor on all **16,777,216** field input
pairs. Banked D4 executes **5,119** full-field products per shot, each
at 42 charged gates. Replacing those products with the proposed 45-term
construction would add **15,357** gates per shot. Syed Asad Ali's v12
generator separately lowers its 42-term multiply-accumulate without
allocating scratch. [D4 audit and retained receipts](dqi-multiplier-audit-15-11-2026-15-21-00.md)
· [Nasir Ali's generator](../third_party/dqi-scheme42/SOURCE.json)
· [Syed Asad Ali's source](../third_party/dqi-syed-v12/SOURCE.json)

## The v227 resource gate

The exact three-anchor v227 member still needs approximately **12,479**
fewer gates per shot at Q900 for the development budget, conditional
on inverse-square-root cost 56,000 and chemistry cost 230M. A 42-term
replacement would require the following counts of eligible executed
products per shot at unchanged width.

| Incumbent product cost | Saving per product | Replacements needed |
|---:|---:|---:|
| 63 | 21 | 595 |
| 54 | 12 | 1,040 |
| 51 | 9 | 1,387 |
| 42 | 0 | No saving |

The v227 dataset supplies compressed circuit members and a NOTICE.
Tony Li's earlier generator exposes four D16 arithmetic substitutions
and supplies the large inherited decoder bodies as KMX fragments.
The substitutions combine physical input and output banks with 70-term
and 84-term tables. In the exact v227 profile, all four field entry
intervals together execute **850** charged gates on each of the two
panels, bounding any replacement confined to those intervals.
[Three-anchor dataset](https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi/versions/4)
· [Tony Li's source package](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2)
· [v227 profile and full member hash](degree35-dqi-v227-landmarks-07-12-2026-05-47-06.md)

Attributing the inherited operations requires the full native export
`f9604288b5e93b2d063d6c3b2b360d084bfc6fb4155b1838887dead1125e6e76`.
The 32-line landmarks identify interval boundaries. An eligible word
operation must establish its full product tensor in the live wire
basis, preserve inputs and existing target value, and repay all phase
and classical effects across the replacement boundary. Price disjoint
calls by actual guard execution on both registered panels. Verify
zero-head and rejected paths with the original runtime mask addresses.
The public byte inventory has yet to establish enough eligible calls
for a v227 transplant.

The archive published by **jday96314** reports a different source-level
mechanism in a raw continued-fraction decoder. It X-measured a redundant
numerator after quotient recovery, reused the measured wires and repaid
their phase from live factors. The complete decoder saved **12,572**
static charged gates and **four qubits**, including a 42-gate correction.
This precedent motivates looking for the same lifetime and product
identity during attribution. Its circuit and recurrence differ from
v227. [Destructive quotient experiment](https://github.com/jday96314/QuantumAI-archive/blob/main/docs/optimization_iteration_6.md#agent14-dqi-experiments)
