# Low-cost ANGLE payload algebra

**2026-12-12, Asia/Qyzylorda. Normative mathematical appendix for the successor implementation plan.**

This appendix defines two restricted ways to remove one current paired-difference dimension with a small, fully emitted reversible block. It supplies algebraic obligations and constructive gate bounds. The governing implementation plan owns the candidate dictionary, ordering, source registration, resource reservations and branch protocol. Mathematical feasibility for a registered grammar does not establish feasibility of the complete ANGLE encoder or family.

## 1. Physical support and quotient convention

Let `(u_a,v_a)` be the two current physical endpoint states for each ordered physical address, including every alias. All expressions below use the states after the actual emitted prefix. Recompute and bind that support before fitting another operation.

For a Boolean function F, define `ΔF(a)=F(u_a) XOR F(v_a)`. Fix an explicit quotient map π by the span of the constant-one column. One valid implementation is `π(w)_a=w_a XOR w_0` for every row after the registered first row. Keep the row/anchor convention and its mapping back to full physical rows in the witness. A quotient-zero column may have full discrepancy zero **or one**.

Let the k mutable payload coordinates have full difference matrix `D_full`, and set `D=π D_full`. A physical direction d has entries only on these mutable coordinates; its embedding is zero on addresses, raw q7, the selector and previously established invariant coordinates. The selector has paired discrepancy one. Addresses, prior invariant payload and restored work have paired discrepancy zero. These claims MUST be checked on the current support.

The allowed parity pool contains the 11 address and 95 active payload coordinates, for 106 coordinates in total. Raw q7 and work wires are excluded from this pool. A protected coordinate may serve as a temporary parity pivot only inside a block whose literal tape restores it before any accepted boundary or external observer. Raw q7 MUST remain untouched at every gate.

For a parity with mutable homogeneous coefficient restriction ℓ, the protected-discrepancy premise gives `πΔL=Dℓ`. For affine controls write `L(x)=ℓ_full·x+α` and `R(x)=r_full·x+β`. Any permitted offsets are separate registered parameters; preservation tests use the homogeneous coefficient vectors, not affine evaluation at a direction.

## 2. Grammar A: one product and a reversible output direction

For a registered fixed L, consider R in the registered linear coefficient space. Evaluate the full product at both endpoints and set

```text
f = π Δ(LR).
```

The implementation MUST NOT replace this with a product of differences. Common endpoint values matter. Require `f∈col(D)` and retain z with `Dz=f`.

The proposed physical update is

```text
x ↦ x XOR d L(x)R(x).
```

The control-preservation constraints are `ℓ·d=0` and `r·d=0`. They ensure that the product is unchanged by the update and the map is an involution on every basis state. Its quotient difference matrix is

```text
D' = D + f dᵀ = D(I + z dᵀ).
```

### Rank-reduction criterion

Given `f∈col(D)`, the update decreases rank by one exactly when

```text
d ∈ rowspace(D),    zᵀd = 1.
```

If `zᵀd=0`, `I+z dᵀ` is invertible. If `zᵀd=1`, its image is `d⊥`. When d belongs to rowspace(D), ker(D) lies in `d⊥`, so restricting D to this codimension-one subspace removes exactly one image dimension. When d is outside rowspace(D), a kernel vector of D has dot product one with d; adding that kernel vector makes every image obtainable from `d⊥`, so the rank does not decrease. The dot product `zᵀd` is independent of the chosen preimage z because d annihilates ker(D).

Write `d=Dᵀy`. The control and progress constraints then become

```text
yᵀDℓ = 0,    yᵀDr = 0,    yᵀf = 1.
```

Such a y exists exactly when

```text
f ∉ span{Dℓ, Dr} = span{πΔL, πΔR}.
```

This is the fixed-product feasibility criterion. Save and independently check f, z, y, d, both annihilation identities, the full discrepancy update and the exact rank decrease. Do not treat a solver return value as the certificate.

### Complete fixed-L feasibility without enumerating all R

For fixed L, `f(R)=πΔ(LR)` is linear in the permitted coefficients of R. The joint equation

```text
product_columns · R + D z = 0
```

is homogeneous. Compute its complete exact kernel; rank deficiency is expected. Maps depending only on the R projection may be checked directly on a basis of this joint kernel, including any vectors with zero R projection.

Let `a=πΔL`, and let P quotient once more by span{a}. Define

```text
A(R) = P f(R),
B(R) = P(f(R) + πΔR).
```

The direction criterion is exactly `A(R)≠0 AND B(R)≠0`. A witness exists iff neither map vanishes identically on the joint solution space. To construct one, find a solution-basis vector x with A(x) nonzero and one y with B(y) nonzero. Use either if it satisfies both requirements. Otherwise A(y)=0 and B(x)=0, and x+y satisfies both. At most two solution-basis vectors need combining.

A fixed-L exclusion certificate identifies which map vanishes on the entire independently checked kernel basis. Truncating variables, rows or nullspace construction invalidates this completeness claim. A checked exclusion for every member of a finite L dictionary remains an exclusion for that dictionary; it does not cover unregistered parities or future transformed supports.

### Scratch-free sparse realization

A feasible witness has nonzero d and independent control homogeneous parts. Constant controls or dependent affine controls yield a constant/affine product whose quotient difference lies in the forbidden span.

Use the following constructive realization on the allowed physical coordinates:

1. Select a mutable pivot t with `d_t=1`. Apply `CX(t→j)` for each other mutable j with `d_j=1`. This invertible map F sends d to the single-coordinate direction `e_t`.
2. Express L and R after F. The annihilation constraints make both transformed parity coefficients at t zero.
3. Gather the first parity into a non-t pivot a by CX operations. Transform the second parity's coefficient vector by that exact gather and choose a distinct pivot b for it. Independence guarantees such b. Gather the second parity while preserving the value already placed in a.
4. Apply any registered affine-control X offsets, one `CCX(a,b,t)`, and then the literal reverse of the offsets, both gathers and F.

This tape implements the stated direction update on all basis states without helper wires. For n allowed coordinates and k mutable coordinates, it uses at most `2[(k−1)+(n−2)+(n−2)]` CX, at most four offset X gates, and exactly one CCX. The implementation MUST retain the actual tape and independently verify the bound and global block identity.

### Materializing the new invariant and lifting the quotient

After the update, `D'z=0` in the quotient. On full physical rows, the parity `z·payload` has a constant discrepancy c. Compute c from the registered anchor and verify it on every physical pair.

Choose a mutable coordinate j with `z_j=1`. Gather `z·payload` into j using CXs from the other mutable coordinates. This is invertible and preserves prior protected coordinates. If c=1, apply `CX(selector→j)` to make j's paired discrepancy zero. The selector's common baseline may depend on address; only its paired discrepancy one is required. Protect j after this exact operation has been replayed.

The materialization costs at most k CX. For n=106 and k=94 decreasing to one, 94 one-product reductions plus materialization have a conservative bound of **52,311 CX**, before the retained selector and the eventual literal inverse. This is a derived bound on the specified construction, conditional on finding all reductions; it is not an observed ANGLE circuit, a resource reservation, or permission to omit actual event accounting.

## 3. Grammar B: two fixed literal factors and a scalar payload target

Choose one mutable physical target t and exclude it from the parity inputs. There are then 105 permitted address/payload variables. Freeze two distinct positive literal variables `L1=x_i` and `L2=x_j` from those controls. The restricted polynomial is

```text
Q = L1 R1 + L2 R2 + h,
R1 = Σ a_p x_p,    R2 = Σ b_p x_p,
h = Σ c_p x_p,    constant correction = 0.
```

R1 and R2 are dense target-free homogeneous parities. h is the target-free affine correction with its unidentifiable constant fixed to zero. This fixes the current common-value gauge; it does not authorize an unregistered gauge search in later steps.

### Exact 315-coefficient system

The solve has 105 coefficients for each of R1, R2 and h: **315 formal variable coefficients**. For every current physical pair, solve

```text
Σ a_p Δ(L1 x_p) + Σ b_p Δ(L2 x_p) + Σ c_p Δx_p = Δx_t.
```

Use full physical differences, rather than only the quotient: an accepted target must become equal on its two endpoints. The selector's permitted linear h coefficient can supply a constant paired discrepancy when needed. A separate constant-polynomial column would be identically zero under Δ and MUST NOT be included as an extra unknown.

There is no full-rank requirement. Even before support-specific relations, the parameterization is redundant: `L1²=L1`, `L2²=L2`, and the cross product L1L2 occurs in both products. These account for three formal parameter dependencies; the Boolean monomial inventory has 105 linear terms and 207 distinct quadratic terms incident to the two chosen variables. Actual endpoint data can introduce further dependencies. Require exact consistency, substitution of every retained witness and a checked full-system dual certificate before reporting inconsistency.

### Boolean normalization and emitted price

Normalize over the Boolean ring: replace every square `x_p²` by `x_p`, XOR duplicate unordered products, and combine the linear correction. Keep the target excluded from the complete normalized polynomial.

If e_i and e_j denote the two fixed literal coefficient vectors, the quadratic polar matrix is

```text
M = e_i aᵀ + a e_iᵀ + e_j bᵀ + b e_jᵀ.
```

Its rank is even and at most four. The existing restored-polar-pivot construction emits one CCX per alternating pivot pair, so the normalized polynomial has an explicit implementation using at most two CCX, with the linear and constant corrections emitted separately. The implementation MUST compute the actual matrix rank independently and reconcile it with the saved compiler factors and actual tape; the compiler's reported rank alone is not an independent certificate.

Every accepted scalar block MUST restore its controls, satisfy the exact current-support equation, preserve all protected coordinates, and decrease the current quotient rank by **exactly one** after replay. Clearing a dependent coordinate without decreasing that rank is not paid progress under this mechanism. Count the actual emitted CCX, including any restoration or additional lowering operations; a rank upper bound cannot replace a gate ledger.

### Scope of the restricted grammar

Every quadratic interaction is incident to one of the two chosen literal variables. This is not the space of all polar-rank-at-most-four polynomials. For example, `(x0+x1+x2)(x3+x4+x5)` has polar rank two, but its nine quadratic terms form all edges of a three-by-three bipartite graph. No choice of two literal variables covers every edge, so it lies outside this literal-factor grammar as a formal polynomial. Domain-specific alternative identities remain possible and must be solved and verified on their stated support.

Trying another literal pair or another target defines another registered system. Exhaustion of a selected collection of systems does not establish that all rank-four or all quadratic reversible maps fail.

## 4. Proof boundaries and acceptance obligations

Grammar A uses all 106 allowed coordinates and an output direction. Changed physical coordinates may occur individually in L or R; the homogeneous annihilation identities make the target excluded in the adapted coordinate system. Grammar B retains the old scalar target-free 105-control interface. Their witness schemas and physical proof owners MUST remain distinct. Preserve historical validators and add the direction-block proof explicitly.

Affine input changes preserve the polar rank of an unchanged polynomial. These mechanisms search a different output relation or a different restricted polynomial; they do not reprice the old 13-CCX selector polynomial as one CCX.

The complete canonical encoder must still establish equal nonselector payload, relative selector difference one and restored work on every physical pair. It must be followed by the selector X and its actual literal unitary inverse. The decoder-floor-only canonical upper gates are **225 encoder CCX**, **450 complete-body CCX**, and **585 for the sum of all five encoder charges**, subject to their existing physical and wrapper premises. The v3 policy tightens the operative pilot ceiling to C0=min(225,585-sum(later ell_i)) after all five fixed prefixes are independently verified, with ell_i=max(decoder_floor_i,c_i+r_i). A seed also needs c0+block_CCX+post_block_rank<=C0. These fixed-prefix bounds apply only while those exact tapes and the append-only/literal-inverse premises are retained. Correct local blocks do not by themselves establish full-family acceptance.

The saved tape, current support, quotient convention, protected map, normalized polynomial or direction witness, complete cost and circuit/source attribution MUST agree. Replay protected coordinates and all public boundaries. Reject any raw-q7 use, stale support, omitted alias, incorrect affine annihilation, absent quotient lift, or claimed rank progress that the emitted tape does not reproduce.

## 5. Evidence and required adversarial cases

The proofs above are algebraic. Synthetic review checks covered 186,356 small matrix/control/image cases and 110,047 feasible direction checks; 2,688 affine blocks and 41,664 basis states for each of the general and sparse constructions; and 270,756 pairs of linear maps for the fixed-L feasibility lemma. The two-literal grammar was separately checked on 6,144 normalized polynomials and 196,608 basis states, with emitted charges zero, one or two and independent polar-rank agreement. These are synthetic mechanism checks, not successful ANGLE payload synthesis.

Required regression cases include:

- Affine controls `L=x0+1`, `R=x1`, `d=e0`: affine evaluations at d are zero, but the homogeneous annihilation fails and the proposed update merges two inputs.
- A selector with a nonconstant common baseline, an invariant address control, and `Δ(LR)` nonzero despite `(ΔL)(ΔR)=0`.
- A new quotient-null parity whose full paired discrepancy is one, requiring the selector CX correction.
- Fixed-L solution spaces where the first witness for A fails B, the first witness for B fails A, and their XOR satisfies both.
- Dependent controls, a zero product, a truncated kernel basis, a direction outside rowspace(D), and a corrupted full-row lift.
- Boolean squares and cross-product cancellations in the 315-coefficient system, rank-deficient consistent systems, exact inconsistent systems and the dense rank-two polynomial outside the two-literal grammar.
- A correct scalar equality that clears a dependent target but does not reduce quotient rank.

The actual merged selector v2 result remains a scoped negative: its registered coordinate-by-coordinate search reached depth nine and rejected its next window under the existing bound. None of the synthetic checks changes that historical outcome or demonstrates that these new grammars complete the actual support.

## Primary implementation and evidence references

- [Merged selector results](endpoint-selector-results-12-12-2026-01-54-57.md) and [selector evidence directory](../evidence/angle-selector-successor-20261212/): actual observations and immutable source/registration identities.
- [Selector successor implementation](../../tools/chem_angle_selector_successor.py): existing current-support equations, component replay and rank accounting to inspect before adding a new schema.
- [Boolean quadratic compiler](../../src/qcompile/chemistry/quadratic_compiler.py), especially `BooleanQuadratic.polar_rows`, `compile_correction`, and `CompiledQuadratic.gates`: restored parity-pivot realization and actual charge.
- [Successor physical contract](../../tools/chem_angle_successor_contract.py), especially `_slot_premises` and `verify_wrapped_member`: physical rank premises and wrapped-member replay.
- [Shared successor contract](endpoint-successor-experiments-12-12-2026.md): canonical accounting, full endpoint verification and separate qualification boundaries. The new implementation plan supplies its own execution policy.
