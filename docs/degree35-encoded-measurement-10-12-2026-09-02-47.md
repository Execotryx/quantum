# Degree-35 bridge through the first return measurement

## Emitted circuit

The 35-wire bridge now covers native lines **12,016–12,093**, including
the measurement of `q30` into `b534`. Its phase repair adds **0.75**
mean Toffoli-like gates. The shorter bridge stopped at **12,031** and
added **2.5**. The first measurement is unchanged and leaves the
encoded `q30` slot clean. Both native CCXs remain. The classical
scratch bit for the new guard is cleared at exit.
[Driver](../tools/invsqrt_q36_encoded_measurement.py)
· [Cloud KMX](evidence/aggregate36-20261126/invsqrt-v245-q36-encoded-measurement-cloud.kmx)
· [Cloud receipt](evidence/aggregate36-20261126/invsqrt-v245-q36-encoded-measurement-cloud.json)

The emitter transports the phase difference back to the encoded entry,
where the omitted value is `t = P ⊕ A B` with affine `P,A,B`.
The phase difference has factor `t` multiplied by four terms.
Two terms multiply the live parities
`q18 ⊕ q20 ⊕ q21 ⊕ q27` and `q18 ⊕ q20 ⊕ q21 ⊕ q22`
by `b533` and `b531`, respectively. The other terms are `b465`
and `b468`. Astra 6.2 pointed out that the latter two terms need
only Clifford correction. A conditional affine change picks the
correct third operand for **one CCZ** under `b531 OR b533`,
whose exact execution probability is **3/4**.

The circuit reproduced the projected values, both measurement outcomes,
and the exact phase on **32,768 exhaustive local cases**. The omitted
bit's entry formula matched all **3,133,452 legal inputs** on the
fixed-zero measurement branch. Cloud Shell reproduced the emitted KMX
and receipt byte for byte and verified 35 declared wires after native
KMB serialization and reload.

## Where this encoding stops

For the emitted direction, the projected words have **zero** ambiguous
keys immediately after the `q30` measurement. After the following
`q19` measurement at native line **12,117**, **2,189** projected keys
require both values of the omitted bit. For example, legal inputs
**1,587,250** and **2,119,235** both give projected key `0x14692e0`
and have opposite `q35` values. Measuring and forgetting the encoded
`q20` at line **12,125** under the same representation would leave
**3,620** ambiguous keys. The representation must therefore change
before the `q19` reset.
[Direction and collision driver](../tools/invsqrt_q36_measurement_rays.py)
· [Full-domain collision receipt](evidence/aggregate36-20261126/invsqrt-v245-q36-measurement-rays-cloud.json)

The separate entry search combines all full-domain quadratic relations
with the constraints for preserving each native nonlinear control and
measured operand. A fixed affine entry direction can pass the constraints
through `q19`, where the selected ray then has the collision above.
All three measurement constraints together exclude entry recovery by
any quadratic decoder in this fixed-frame class.

The clean `q30` slot provides room to materialize the omitted bit at
the first exit. A separate exact fixed-outcome experiment found a
degree-four decoder there. Its direct monomial realization is too
expensive for a source transfer. A low-cost factorization or a different
encoding must preserve `b534`, including its later phase readers.
[After-reset decoder](evidence/aggregate36-20261126/invsqrt-v245-q36-measurement-decoder-wsl.json)
· [Alternative injective directions](evidence/aggregate36-20261126/invsqrt-v245-q36-measurement-ray-alternatives-wsl.json)

## Chemistry check at the 64-row resource boundary

The `(18,64,23)` follow-up allows one shared separator row in each
former group and allocates 23 and 22 complementary latent directions.
Both quantized starting layouts miss the decoded accuracy gate. The
better spectral start has **3.69652 Ha** two-body residual. Relaxing to
arbitrary continuous channel operators with common rank-64 orbital
support reduces it to **0.042228 Ha**. Six bounded latent and support
sweeps reach **0.040339 Ha**, above the **0.019 Ha** continuous
admission gate. That relaxation grants more freedom than fitting 64
shared projectors and quantizing their angle words. The proxy improves
on the final sweep while the actual residual increases slightly.
[Separator experiment](evidence/aggregate36-20261126/chem-v245-b64-separator-wsl.json)
· [Bounded relaxed trace](evidence/aggregate36-20261126/chem-v245-b64-spatial-alternation-wsl.json)

Replacing the factor-space proxy with line searches on the actual
shifted two-body objective lowered the relaxed residual to **0.024278 Ha**
in six accepted steps on fixed orbital supports. Each accepted trial
reproduced its predicted value with direct residual evaluation. This
clears the previous proxy plateau and remains above the **0.019 Ha**
gate. Shared projector fitting and decoded accuracy are separate gates.
[Exact-objective descent](evidence/aggregate36-20261126/chem-v245-b64-fixed-support-descent-wsl.json)

The best complete cloud comparison remains **33.20483975**. No complete
component price or archive score changes from these interval and
chemistry experiments.

## Reproducibility

The measurement and collision records match between E-backed WSL and
Cloud Shell. The bridge KMX matches byte for byte. Pyright, Ruff,
eleven focused tests and both strict OpenSpec validations passed.

```bash
export PYTHONPATH=src:.
inv=runs/aggregate36-public-v245/invsqrt/19ac00a3612d.kmx
py=vendor/linux-env/bin/python
"$py" -B -m tools.invsqrt_q36_encoded_measurement \
  "$inv" runs/q36-encoded-measurement.json runs/q36-encoded-measurement.kmx
"$py" -B -m tools.invsqrt_q36_measurement_rays "$inv" runs/q36-measurement-rays.json
```
