# ANGLE loader blocker: investigation of the current branch

**Repository:** [Execotryx/quantum](https://github.com/Execotryx/quantum)  
**Branch:** `codex/invsqrt-chemistry`  
**Inspected commit:** [`f44a665641ca8962cac0b7382ee0900d1b82e3ce`](https://github.com/Execotryx/quantum/commit/f44a665641ca8962cac0b7382ee0900d1b82e3ce), “Compact padded chemistry addresses and price lookup cache schedules”  
**Commit date:** 10 December 2026, 12:35:44 UTC+05:00  
**Investigation date:** 10 December 2026  
**Repository changes:** none. The proposal and its Boolean probe were evaluated outside the checkout.

## 1. Finding and recommended next action

The branch was reached successfully through both the GitHub connector and Git. A local checkout and a second remote-ref check resolved to the same commit above.

**The current blocker is the absence of a complete B128 ANGLE circuit family that meets both its width and cost limits.** The branch contains passing recorded decoded chemistry and native address-routing evidence. Its word-writing constructions either require too much workspace or use too many charged gates. The latest source-emitted six-bit experiment uses 2,515 charged gates in its first slot, while the allowance for all five slots together is 1,303 integer gates per pass. The branch explicitly retains the full-family and release gates as open. [R1, R2, R3]

This investigation also identifies a concrete next experiment: **keep the comparator's factors live through the parent-address update, erase the now-redundant borrow predicate from those unchanged factors, and then clean the comparator.** This makes the predicate wire available for a seventh low-cache position without evicting a high-cache value. In the abstract accounting, the route still costs 16 charged products per round trip. An exhaustive Boolean replay of the actual router source and an in-memory proposed variant passed for all 4,096 twelve-bit inputs, including all 2,380 legal inputs, with and without compact parent recoding. This is new diagnostic evidence from this investigation, not native phase verification or a completed loader.

If the native implementation preserves that charge, the applicable optimistic seven-cache family floor remains 1,180. The 1,303 integer allowance leaves 123 gates above that lower bound. **There is no construction attaining that floor yet.** The proposed router change makes a bounded synthesis experiment worth attempting; a substantially better mixed-product decomposition and full native composition are still necessary.

The recommended order is:

1. Implement the predicate-clearing router as an optional, separately registered candidate and check it with the pinned native backend.
2. Emit the common word encoding and its inverse, with explicit physical wire reuse.
3. Attempt a seven-cache writer with the complete native routing cost charged from the beginning.
4. Reject a partial family when its emitted charge plus valid lower bounds for the unfinished slots exceeds the exact allowance.
5. Advance only a complete eligible family to official chemistry verification and paired portfolio qualification.

## 2. What was checked, and what remains recorded evidence

| Evidence class | Work performed | Limitation |
| --- | --- | --- |
| Current source | Read branch instructions, relevant implementation, OpenSpecs, contracts, receipts, and archived replay code at the pinned commit | No repository edits |
| Fresh portable execution | 14 focused endpoint/chemistry/budget tests passed; the serialization-error reporting regression also passed | These tests do not certify a native B128 loader |
| Native test availability | Five native loader tests were invoked and skipped by their own missing-backend guard | The checkout lacks `vendor/backend.json` and the supplied native binary |
| Exact budget arithmetic | Independently recomputed the held-companion chemistry ceiling, complete charge allowance, integer boundaries, and five-percent reserve | Conditional on the specified recorded companion prices and chemistry model inputs |
| Bound verification | Replayed all 20 stored-rank lifetime calculations; verified all 25 exact rational Delsarte certificates | Did not regenerate GF(2) rank vectors from the missing candidate NPZ |
| New router experiment | Exhaustive Boolean execution of the pinned router and proposed variant over all 4,096 inputs in both header modes | No measurement outcomes, quantum phase, serialized width, word writer, or complete chemistry simulation |
| Remote CI | Read current head workflow results and Linux/plugin job logs | CI stops before test execution |

The tests used CPython 3.13.5 and dependencies from the frozen project lock. An ordinary project installation could not fetch the pinned setuptools build dependency through this environment's network path. Installing the frozen dependencies with `--no-install-project --offline` succeeded; the project was imported through `PYTHONPATH=src:.`. The source and lock were unchanged.

The original October reports were read only as background. They expressly lacked execution of the official metric and do not diagnose the current December branch. The current repository evidence is authoritative for this investigation.

## 3. What ANGLE must do here

ANGLE is the reversible lookup family that supplies quantized Givens rotation words. For the padded candidate, the relevant layout is:

| Quantity | Current B128 candidate |
| --- | ---: |
| Physical factorization shape `(R,B,C)` | `(18,128,23)` |
| Orbitals | 76 |
| Givens columns | 75 |
| Word precision | 7 bits |
| Words per loader | 15 |
| Loader count | 5 |
| Named target-word wires | 105 |
| Physical legal selection addresses | `76 + 18*128 = 2,380` |
| Physical selection width | 12 bits |
| Distinct internal folded rows | 1,228 |
| Individual serialized ANGLE width cap | 128 qubits |
| Full address-shot coverage | `2,380*64 = 152,320` |

The 1,228-row compact table is an internal representation. It does not reduce the official physical input domain to 1,228 addresses. The 128-qubit cap applies to each ANGLE circuit; the full modeled chemistry task width is a different quantity and may be larger. [R2, R4, R5]

The target registers begin at zero. The first loader produces the first packet. Later loaders transform the preceding packet into the next one through the appropriate XOR difference. Traversing the family backward clears the words. Shared named registers are `selection` and `word_0` through `word_14` for this layout. Word bits are little-endian, and a word encodes an angle of `pi*word/2^(brot-1)`. At every forward and reverse boundary, the original selection, correct words, clean scratch, and phase behavior must satisfy the pinned verifier. [R4]

The source-reconciled contract explicitly distinguishes these legal successive endpoint states from a generic arbitrary-target XOR oracle. Endpoint-specific synthesis is a legitimate research direction if both complete endpoint families and all required phase/measurement behavior are respected. It should not be rejected just because it does not establish a stronger arbitrary-initial-target oracle claim. Conversely, passing a finite sampled verifier is not proof of every possible measurement branch. [R4]

## 4. The chemistry and address-routing progress is real but scoped

The B126 construction has paired sibling groups sharing 125 projector rows, with one exclusive row per sibling. Padding each group to 128 inserts the missing sibling-exclusive row and one shared duplicate with zero new weight. This gives the siblings the same ordered lookup table while preserving their physical contributions. [R2, R5]

The compact receipt records:

| Decoded quantity | Recorded value |
| --- | ---: |
| One-body residual | 0.019999990000000512 Ha |
| Two-body residual | 0.019903430876783805 Ha |
| Gap | 3.914898005001305 Ha |
| Effective normalization | 47.42216863569229 |

The padded NPZ is pinned to SHA-256 `c16732801d52d70fa5c22ae27030932af9a891a8de5f597928aab55bfa4ffdca`. These are recorded evaluations of decoded words; the original NPZ and evaluator assets are not present in the checkout used here, so the numerical evaluation was not rerun. [R5]

The compact parent recoding is:

```python
parent ^ ((parent & 1) * 6)
```

It is an involution implemented with two CNOTs. Together with a matching row permutation, it moves the one-body header into a contiguous reachable prefix. The branch's recorded native route has 8 charged gates forward, 16 per round trip, 19 standalone wires, and 9,520 trajectories. The latter is 2,380 legal addresses times four measurement samples. The receipt deliberately limits its scope to decoded evaluation and native address routing. [R1, R5, R6]

The routing experiment applies the forward and backward address transforms without a word writer between them. Its result therefore establishes a component boundary, not a fully composed ANGLE slot.

For comparison, the public v245 chemistry family has a complete recorded native PASS: 15 loaders, 78,016 address-shots, 3,223 gates per pass, and cost 244,220,532.91585553. That proves a working public chemistry control exists under the pinned environment. It does not qualify the new five-slot B128 family. [R7]

## 5. Exact budget: 1,303 is the entire family allowance

The B128 driver selects the following held companions:

| Component | Exact recorded decimal price | Evidence status |
| --- | ---: | --- |
| Retuned Q36 inverse square root | 60,127.72656482887 | Reported external; published bytes |
| Tony Li DQI | 305,794,457,804.63184 | Catalog estimate from a 96-draw sweep; rebuilt pending qualification |

Their identities are respectively `1e3077c34b0888390dbaeff60eda4748d7e47a14359cff04137bda3495743019` and `4b5721411adc239f61fc11c773a2358b75dfe7cb15586efae4f0459c77d77e52`. The resulting chemistry ceiling is **216,044,156.4627255**. This is a development projection under explicit companion observations, not a promise of the final independently sampled portfolio price. [R6, R8]

For the recorded B128 normalization and modeled task width,

\[
C_{\rm chem}=47.42216863569229\times478\times(6924+T_f+T_r).
\]

For equal deterministic forward and reverse family charges, put `T_f=T_r=A`:

\[
A\le\frac{216044156.4627255/(47.42216863569229\times478)-6924}{2}
\approx1303.4423630174103.
\]

Thus the maximum integer charge is 1,303, summed across all five slots in one pass. Five 16-gate route round trips consume 80, leaving 1,223 for word writing and cleanup. The independently recomputed critical boundary is:

| Family charge `A` | Modeled chemistry cost | Result against the held ceiling |
| ---: | ---: | --- |
| 1,300 | 215,888,094.89326733 | Below |
| 1,303 | 216,024,101.6729145 | Below by about 20,055 |
| 1,304 | 216,069,437.26613024 | Above |
| 1,315 | 216,568,128.79150316 | Above |

At 1,303 the remaining modeled chemistry margin is only about 0.00928%. Applying the separately registered five-percent development cost-product reserve would reduce the integer allowance to 1,065. The 1,303 number is the inclusive release-floor projection, not the reserve-backed allowance.

For measurement-dependent fractional costs, do not impose an artificial integer cap or assume that both directions have equal means. Compare the actual complete `T_f+T_r`, declared width, normalization, and exact component product.

A subtle identity distinction also matters: the frontier's named `v245-with-rebuilt-dqi` projection uses original Q36, while the B128 driver selects retuned Q36. Their chemistry ceilings differ by about 214.94 cost units, although both have the same integer ANGLE allowance. The audit JSON preserves both tuples. [R6, R8]

## 6. Why the current compiler approaches fail

### Five low address bits

The archived `b128-core-upper-envelope.py` invokes the pinned ThemBones compiler with low bits `(2,3,4,5,6)`, 15-word packets, and a virtual cap of 126. The two remaining physical wires retain raw-child and routing information. All five slots encounter:

```text
caches do not fit: 57 high monomials, 10 slots (lb=5)
```

The diagnostic then relaxes the cap to 512. Its selected decomposition requires 3,806 mixed products plus 415 side preparations across the family, before routing. The receipt explicitly says no circuit was emitted. Increasing workspace alone cannot make this particular decomposition satisfy the cost budget. This is a compiler-family observation, not a lower bound against all possible five-bit circuits. [R9, R10]

### Six low address bits

The archived `b128-core-compact-six.py` already addresses several genuine implementation limitations: it widens coefficient masks from `np.uint32` to `np.uint64`, permits recomputation of low-cache ancestors across phases, charges each recreation, and emits each pure-low correction only once. The original planner reports `no feasible low-cache phase plan`; the patched experiment gets past that condition. [R10]

After clearing ten common affine word coordinates mathematically, its layout is:

| Role | Wires |
| --- | ---: |
| Live encoded words | 95 |
| Folded address | 11 |
| Retained raw-child and borrow bits | 2 |
| High cache | 14 |
| Low cache | 6 |
| Total | 128 |

The resulting slot-zero core has 2,421 mixed products and 94 feature-preparation/recreation gates: **2,515 charged gates before routing**. This first slot alone exceeds the entire family's allowance. The original mask/planner/correction issues are therefore not the remaining explanation for the score blocker. [R1, R11]

There is a separate integration limitation. The helper `encode()` transforms endpoint tables and returns linear relations; it does not emit a complete native `E` and `E^-1` around the core. The source probe also omits native composition with the router. A full slot must contain address routing, actual reversible endpoint encoding, the writer, inverse encoding, and restoration of the raw selection. Reusing the reported 128-wire source count as a complete native certificate would overstate the evidence. [R10, R11]

## 7. Lower bounds close particular architectures, not the whole problem

| Covered architecture or relaxation | Family floor | Interpretation |
| --- | ---: | --- |
| Original-parent-order five-bit interval family | 1,334 | Excluded under that model |
| Compact-parent-order five-bit interval family | 1,289 | Only 14 gates above its floor remain |
| Compact-parent-order six-bit interval relaxation | 1,067 | Too weak to establish feasibility |
| Ordered clean five-bit stripe schedule | 1,252 writing + 80 routing = 1,332 | Excluded; writer alone exceeds 1,223 |
| Six low-cache monomials, 14 high features, complete legal prefix | 1,315 | Excluded under the stated cache architecture |
| Six low-cache positions, complete banks, any fixed independent separately prepared 57-function low basis | 1,305 | A fixed basis change alone is insufficient in this class |
| Seven low-cache positions, high eviction/reload granted free | 1,180 | Open optimistic relaxation |
| Natural low-four single-product family with optimized router and coding certificate | 1,300 | Leaves three gates; no construction established |
| Natural low-four two-product relaxation | 975 | Open lower bound, not a circuit |

These are different models; the smallest number in the table cannot be combined with the favorable assumptions of another model. The older 1,305 low-four figure used the earlier 22-gate router. It should not be confused with the latest six-cache 1,305 complete-bank bound. [R1, R2, R12]

The six-cache legal-prefix calculation can be reproduced directly from its recorded rank vectors. There are 57 nonlinear low coefficients: seven have rank 19 and fifty have rank 18, giving a rank sum of 1,033. With capacity six, the incidence floor is `ceil(1033/6)=173`. The lifetime calculation requires at least three repeats at its minimizing point. Including first preparations and routing gives:

\[
5(57+14+3+173+16)=1315.
\]

For the complete banks, the corresponding calculation is `5*(57+14+3+171+16)=1305`. With seven low positions, the legal-prefix relaxation becomes `5*(57+14+1+148+16)=1180`. All 20 stored per-slot arithmetic records were reproduced in this investigation. The underlying rank arrays remain archived evidence because the original angle NPZ is unavailable here. [R12]

The exact Delsarte certificates were checked separately with rational arithmetic, including every relevant inequality. All 25 stored certificates matched. The critical length-164, distance-75 certificate bounds the code size by approximately 28,880.119, below the required 32,768. Its use still depends on the certified distance for that table and synthesis model; it is not a universal circuit lower bound. [R13]

Other inexpensive-looking avenues also have scoped negative evidence. Holding the original decoded Gram, loader bytes, and address order, the same-loader shape certificate has a best covered chemistry floor of 243.828M. Repacking the paired construction into original v245 addresses prices at 247.143M. Neither reaches 216.044M. Address orders that improve Hamming distance can worsen the compiler's useful ranks, and the fixed-endpoint literal/parity product searches leave general nonlinear intermediate networks open. [R1]

## 8. New proposal: return the redundant router flag to the cache

### The observation

In `tools/chem_b128_pad_address.py`, the borrow predicate is

\[
b=[\mathrm{local}<76]\land[\mathrm{rawChildParity}=0].
\]

Its controls are selection bits 0–6 and bit 7. The decrement and compact-parent transform change bits 8–11. Consequently, the predicate's controls remain available and unchanged after routing. The current implementation cleans the comparator immediately after computing `b`, then keeps `b` live through the writer. There is a better lifetime to test: postpone comparator cleanup until after the parent update, use its still-live factors to erase `b`, then clean the comparator before the writer starts. [R6]

The proposed optional behavior is:

```python
# Conceptual scheduling change, not a native-verified patch.
begin_borrow()  # Compute comparator and b; retain comparator factors.
if inverse:
    # Existing inverse compact recoding, then parent increment.
    undo_parent_update()
else:
    # Existing parent decrement, then optional compact recoding.
    apply_parent_update()
builder.del_and(high[0], outside, borrow)
finish_comparator_cleanup()  # Also restore complemented control bits.
```

At the erasure instruction, `high[0]` and `outside` are deliberately still in the complemented frame in which the source created `borrow`. Local bits 4 and 5 also stay complemented until comparator cleanup. The parent update does not touch any of these factors. Restoring those controls too early would invalidate this schedule.

The proposal was tested by compiling only the hash-checked `build()` AST in memory, rearranging the reviewed operations, adding the erasure, and executing its Boolean operations. It does not edit the source or substitute a new official backend. The standalone probe is included as `angle-router-lifetime-probe.py`; a second independent invocation reproduced its output exactly.

### What the fresh probe establishes

For both compact and noncompact modes, and all 4,096 raw twelve-bit values:

- Proposed forward selection equals the existing router's forward selection.
- The proposed borrow and every temporary bit are zero at the writer boundary.
- Both the original and proposed inverse restore the original selection and scratch.
- Every `init_and` target is clean.
- Every `del_and` still sees factors whose Boolean product equals the stored bit.
- The abstract charged-product count remains 8 per direction: six `init_and` operations and two CCX operations, or 16 per round trip.
- One additional `del_and` operation occurs per direction; its native phase handling and charged accounting still require verification.

The probe reports the 2,380 legal inputs separately. Testing the additional 1,716 binary inputs is an extra Boolean check; it does not redefine the chemistry contract. The probe checks 106,496 product-erasure factor conditions per header mode across the control and proposed paths.

**What it does not establish:** native Kickmix measurement outcomes, phase repayment, classical guards, serialized width, the word encoding, the writer, or full composition. Those are mandatory subsequent checks. In particular, treating abstract `del_and` as an asserted Boolean erasure is not a substitute for its native measurement-and-phase implementation.

There is relevant native precedent in this branch. The B126 router computes a temporary product with CCX, uses that product as a control, then calls `del_and` on its original factors. Its archived native route records 9,376 trajectories with scratch and phase checks. The branch's cleanup argument also permits a phase-free AND followed by controlled operations that preserve its factors, including operations on entangled targets: X-basis measurement followed by conditional CZ cancels the outcome-dependent phase. These support the proposed interface but do not validate the new B128 schedule automatically. [R18]

### Workspace and cost consequences

During writing, the candidate accounting becomes:

\[
95\text{ encoded words}+11\text{ folded address}+1\text{ raw child}
+14\text{ high cache}+7\text{ low cache}=128.
\]

The retained raw-child bit remains necessary; the proposal reuses only the recomputable predicate bit. The router's fresh-allocation Boolean width remains 19, and `19+105=124` at the unencoded routing boundary. A real composed emitter must explicitly reuse the zero router wires and endpoint-clean word coordinates. Appending independently allocated router and writer circuits would not establish this width.

The lifetime change does not add an `init_and` or CCX operation. Therefore its abstract routing charge remains 16 per round trip, or 80 across five slots. Under the same deterministic charge model, and conditional on native verification:

| Quantity | Current routing | Proposed cleared predicate |
| --- | ---: | ---: |
| Routing per slot | 16 | 16 |
| Routing per family pass | 80 | 80 |
| Integer writer allowance | 1,223 | 1,223 |
| Low-cache capacity with 14 high values | 6 | 7 |
| Applicable legal-prefix relaxed family floor | 1,315 | 1,180 |

The seven-cache floor is `5*(57+14+1+148+16)=1180`; its writer portion is 1,100. That leaves 123 gates for excess cost above the relaxed floor. It is not a predicted circuit price. The existing 2,515-gate source core is still far too expensive. In the committed certificate, seven low-cache positions were a relaxation with high-feature eviction and reload granted free; the proposed wire reuse supplies another way to obtain that capacity. It does not construct an optimal decomposition or schedule.

An earlier, simpler variant also passed Boolean replay: call the complete comparator again to clear `b` after forward routing and recompute it before inverse routing. That variant costs 26 abstract products per round trip, raising the seven-cache family floor to 1,230 and leaving 73 gates. The retained-factor variant above supersedes it as the preferred native experiment; it does not require the two extra comparator computations.

If the next compiler probe uses this layout, its virtual core cap would be 127 with one retained raw-child wire outside it, replacing the present 126-plus-two accounting. This change is justified only after actually clearing and mapping the predicate wire; merely increasing the cap would be invalid.

## 9. A bounded experiment that can resolve the next uncertainty

**First gate: native router.** Preserve the original 16-gate control and its receipts. Add an optional clean-boundary variant, reserve its source and candidate identities, and use the pinned native backend to check the full raw address domain, zero scratch at the writer boundary, restored selection, phase, and charged counts. Extend the routing verifier to expect a zero midpoint predicate for this variant; do not silently reuse the original midpoint assertion or overwrite historical receipts.

**Second gate: real endpoint encoding.** Emit the actual invertible CNOT/X transform `E` and `E^-1` corresponding to the common endpoint relations. Validate both endpoint families, not just the zero initial target. Confirm ten coordinates are usable on entry and every borrowed coordinate is restored before inverse encoding.

**Third gate: resource-screened seven-cache synthesis.** Use the frozen padded words and compact order. Keep fourteen high features while streaming at most seven low features through the now-clean predicate wire. Charge every creation, recreation, guard repair, and routing operation. Preserve the existing correction rule: a pure-low output correction occurs once per invocation, while every measured product instance needs its own correct repayment.

The current seven-cache rank/lifetime model gives a per-slot lower bound of 236 including a 16-gate router. If one complete deterministic slot exceeds 359 gates, that slot plus four other slots at their optimistic 236-gate floors already exceeds 1,303. Equivalently, a core-only first-slot cutoff is 343 before its 16 routing gates. This supplies a useful early rejection rule within the fixed independent low-feature/14-high separated model, conditional on the native router retaining its modeled cost. It does not require each slot to meet an artificial uniform 260-gate allocation and must not exclude materially different remaining-slot architectures.

**Fourth gate: complete family.** Assemble each slot as clean-boundary routing, endpoint encoding, writer, inverse encoding, and inverse routing. Read the actual serialized circuit width and measure actual forward-plus-reverse charges. Any different lifetime scheme must reprice whole-task temporary width as well.

**Fifth gate: scientific and release acceptance.** Recover all 75 word columns across all 2,380 physical addresses with the official 64-shot schedule, yielding 152,320 address-shots through the full family. Evaluate both decoded residuals and all physical thresholds using the same NPZ, ordered tree, fixed symmetry constants, and recovered words. Independently rebuild identical complete artifacts twice. Recalculate the exact portfolio product with qualified compatible companions, then perform the complete metric and fresh confirmation roles on the same immutable bytes. [R3, R4]

If this route fails its synthesis screen, the next alternatives should change the construction class: joint high/low eviction schedules, or multi-level XOR–AND networks with nonlinear intermediates. Reversible pebbling provides a relevant formulation of computation versus storage cost. Exact SAT synthesis is most credible for constrained small cuts; the cited work demonstrates small-function or low-multiplicative-complexity cases and does not establish scalability to this entire multi-output table. These are research methods, not guarantees of the required saving. [P1, P2]

## 10. Separate infrastructure and CI findings

### Historical native serialization incident

The November 26 failure occurred with only 128 KiB free on the VM boot filesystem. The branch records byte-identical serialization of the same chemistry circuit after `/tmp` was moved to suitable storage. Original receipts and development salt were retained for the retry. This is a distinct, documented storage incident. [R14]

Current production callers enable `check_serialization=True` in `hybrid_preflight`, which serializes the largest ANGLE member to exercise the native temporary-file path. The corresponding injected-error reporting regression passed during this investigation. The standalone preflight CLI does not expose that flag and uses the default false; exposing the existing option is a small separate usability improvement. It does not resolve B128 synthesis. [R15]

### Current GitHub Actions failures

The head's [Independent checks run](https://github.com/Execotryx/quantum/actions/runs/48496982899) is failed:

- Linux and macOS test jobs stop at Ruff with nine `I001` import-order diagnostics; subsequent test steps are skipped.
- The plugin job installs its environment under `plugins/quantum-operations/vendor/plugin-linux-env` because `UV_PROJECT_ENVIRONMENT` is relative to the selected project, then tries to execute `vendor/plugin-linux-env/bin/ruff` from the repository root. The log reports that the executable does not exist and exits 127.

A consistent absolute `UV_PROJECT_ENVIRONMENT`, or consistent invocation of the actual installed path, addresses the plugin path mismatch. Import sorting addresses the reported Ruff gate. These observations prevent treating current CI as a passing qualification run, but do not explain the loader's 2,515-gate construction. No fixes were committed. [R16]

## 11. Dependency and reproduction limits

The checkout does not contain the official `vendor/` assets, the padded candidate NPZ, or the exact external ThemBones core. The repository records their pins, but a pin is not a fresh local execution.

| Input | Recorded pin |
| --- | --- |
| Metric notebook v10 | `df418aff0d6eff16ec341da20150255abb49b252256d6abfb253ef8d2643ac73` |
| Native Kickmix binary | `c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e` |
| PREPARE model | `7f1e190c42fc5325f3e6689fbbef51f95b0cb12f1c828cda92b6c088e72206da` |
| ThemBones loader core | `b183352b347455bd121c2e3cd5587f72b82ebfb1c94b0ccce494c5c16465f04f` |
| Qualtran revision associated with starter-kit v4 metadata | `c58703d00b01c346d3e77d3913cf2d6e9e556be3` |

The Qualtran commit was independently confirmed through GitHub. The starter-kit source lock explicitly covers its `pyproject.toml`, not a complete independently rebuilt starter kit or provenance for the separately supplied native binary. The native binary requires Linux x86-64 CPython 3.13. Changing or upgrading it would invalidate the relevant pinned evidence without providing a demonstrated remedy for the present resource failure. [R17]

The web reader could not retrieve the referenced Kaggle compiler and loader pages during this investigation. The associated historical claims were therefore checked through committed receipts and replay code, not represented as a fresh download of those source assets.

### Reproduce the portable checks

From a checkout of the exact commit, using Bash/Linux or the project's configured WSL environment:

```bash
UV_PROJECT_ENVIRONMENT=../angle-audit-env uv sync --frozen --python 3.13 --no-install-project

PYTHONPATH=src:. ../angle-audit-env/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_chem_b128_endpoint_controls.py \
  tests/test_chem_b126_paired_channels.py \
  tests/test_chem_v245_grouped_b126.py \
  tests/test_chem_v245_address_order.py \
  tests/test_degree35_plan.py

PYTHONPATH=src:. ../angle-audit-env/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_portfolio.py::test_portfolio_preflight_reports_native_serialization_failure \
  tests/test_chemistry_loaders.py

PYTHONPATH=src:. ../angle-audit-env/bin/python tools/degree35_budget.py \
  --registration optimization-v2
```

Observed results were 14 passed, then 1 passed and 5 skipped. The budget command succeeds portably and correctly reports `runtime_inputs_verified: false`. Adding `--verify-runtime` requires the exact native asset inventory; no claim is made that it passed here.

Run the separately supplied probe with a source checkout path and a new output filename:

```bash
python angle-router-lifetime-probe.py --repo /path/to/quantum \
  --output angle-router-lifetime-probe-fresh.json
```

It requires no third-party packages, refuses a changed router source hash, and never modifies the repository. Its output explicitly labels the Boolean-only evidence.

The companion `angle-loader-audit-f44a665.json` contains the exact arithmetic, all certificate checks, both root-reproduced header-mode probe results, tested source hashes, and the execution limitations. The older double-comparator alternative is explicitly marked superseded in that audit.

## 12. Current project outcome

The best complete public cloud comparison recorded on this branch remains **33.20483975**. The mixed-source v245 component projection of about **33.59920070** is a different evidence class. The historical independently rebuilt archive has paired scores around **26.78303**. None of those is a newly qualified score-35 B128 archive. [R1, R8]

The recommended next commit should make the clean-boundary router and the seven-cache writer experiment concrete, with separate control and candidate receipts. The research question is now precise: **can a complete seven-cache word writer, with its routing, endpoint transforms, phase repayment, and cleanup, stay below the held 1,303.442 mean-equivalent allowance at 128 declared wires?** The existing evidence rules out several fixed constructions, and the new router probe provides a justified way to test a construction that is not yet excluded.

## Source index

All repository links below are pinned to the inspected commit.

- **R1 — Current compact-cache report:** [docs/degree35-compact-angle-cache-10-12-2026-12-26-47.md](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/degree35-compact-angle-cache-10-12-2026-12-26-47.md), especially lines 18–32, 52–85, and 112–118.
- **R2 — Paired chemistry and routing:** [docs/degree35-paired-chemistry-routing-10-12-2026-11-59-19.md](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/degree35-paired-chemistry-routing-10-12-2026-11-59-19.md).
- **R3 — Active task gates:** [openspec/changes/optimize-degree35-components/tasks.md](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/openspec/changes/optimize-degree35-components/tasks.md), particularly tasks 3.8, 3.9, and 3.12.
- **R4 — Source-reconciled contract:** [contracts/contract.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/contracts/contract.json), chemistry full-cost, angle-unit, unused-address, and full-coverage entries.
- **R5 — Compact control receipt:** [chem-b128-compact-header-cloud.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/chem-b128-compact-header-cloud.json).
- **R6 — Exact routing implementation and budget selection:** [tools/chem_b128_pad_address.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/chem_b128_pad_address.py), lines 64–121 and 155–172.
- **R7 — Complete v245 component receipt:** [chem-v245-full-cloud.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/chem-v245-full-cloud.json).
- **R8 — Evidence registration and frontier:** [degree35-optimization-freeze-v2.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/degree35-optimization-freeze-v2.json), [tools/degree35_budget.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/degree35_budget.py).
- **R9 — Five-bit compiler receipt:** [chem-b128-source-five-bit-cloud.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/chem-b128-source-five-bit-cloud.json).
- **R10 — Archived exact replay drivers:** [degree35-b128-cache-replay-sources.tgz](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/degree35-b128-cache-replay-sources.tgz), especially `b128-core-upper-envelope.py`, `b128-core-compact-six.py`, and `astra-b128-six-cache-lifetimes-1210.py`.
- **R11 — Six-bit compiler receipt:** [chem-b128-compact-six-cloud.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/chem-b128-compact-six-cloud.json).
- **R12 — Lifetime and basis evidence:** [chem-b128-six-cache-lifetimes-wsl.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/chem-b128-six-cache-lifetimes-wsl.json), [chem-b128-six-low-rank-cloud.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/chem-b128-six-low-rank-cloud.json).
- **R13 — Exact coding certificates:** [chem-b128-loader-coding-certificate-cloud.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/chem-b128-loader-coding-certificate-cloud.json).
- **R14 — Historical serialization incident:** [docs/above-34-angle-gauge-and-cloud-retry-26-11-2026-06-02-23.md](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/above-34-angle-gauge-and-cloud-retry-26-11-2026-06-02-23.md), lines 44–55.
- **R15 — Serialization guard:** [tools/hybrid_preflight.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/hybrid_preflight.py), lines 46–63 and 108–114; [tests/test_portfolio.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tests/test_portfolio.py), serialization reporting regression.
- **R16 — CI workflow and actual head run:** [.github/workflows/test.yml](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/.github/workflows/test.yml), [run 48496982899](https://github.com/Execotryx/quantum/actions/runs/48496982899).
- **R17 — Dependency lock:** [contracts/sources.lock.json](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/contracts/sources.lock.json); [confirmed Qualtran commit](https://github.com/quantumlib/Qualtran/commit/c58703d00b01c346d3e77d3913cf2d6e9e556be3).
- **R18 — Existing CCX-to-measured-erasure pattern:** [tools/chem_b126_fold_address.py](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/tools/chem_b126_fold_address.py), `unique_guard()` and `verify()`; [native B126 routing receipt](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/evidence/aggregate36-20261126/chem-b126-fold-final-cloud.json); [temporary AND cleanup argument](https://github.com/Execotryx/quantum/blob/f44a665641ca8962cac0b7382ee0900d1b82e3ce/docs/step3-and-cleanup-02-11-2026-03-20-00.md).
- **P1 — Meuli et al.:** [The Role of Multiplicative Complexity in Compiling Low T-count Oracle Circuits](https://arxiv.org/abs/1908.01609), 2019. Constructive XOR–AND compilation and a SAT-based qubit/T trade-off; relevant methodology rather than a B128 cost guarantee.
- **P2 — Soeken:** [Determining the Multiplicative Complexity of Boolean Functions using SAT](https://arxiv.org/abs/2005.01778), 2020. Exact small-function synthesis and counterexample-guided search; see the paper's stated small-function/low-complexity scope.
