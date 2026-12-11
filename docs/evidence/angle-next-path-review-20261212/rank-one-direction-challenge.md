# Mathematical challenge: basis-aware one-CCX payload reduction

**12 December 2026. Synthetic theorem checks only; no ANGLE search or candidate was run.**

## Verdict

The proposed criterion is correct with explicit quotient and protection premises. It supports a new registered search over output relations, rather than repricing an unchanged high-polar-rank polynomial. Two improvements make it more concrete: fixed-L feasibility can be solved completely through a single homogeneous solution space, and the physical block has an O(n)-CX scratch-free construction.

The theorem does not prove that the ANGLE data has a suitable witness at every step. A bounded L dictionary supplies only dictionary-scoped evidence; a successful complete encoder still needs full replay, wrapper and family qualification.

## 1. Definitions and required premises

Work over GF(2). There are m ordered physical endpoint pairs `(u_a,v_a)`. Fix the quotient map `π: GF(2)^m → GF(2)^m / span{1}` explicitly, including its row/anchor convention. A convenient implementation is `π(w)_a = w_a XOR w_0` for rows after the first.

Let k mutable payload coordinates have full paired-difference matrix `D_full`, and set `D=π D_full`. A direction `d∈GF(2)^k` is embedded as zero on all protected physical coordinates. Addresses, raw q7, the selector and earlier invariant coordinates cannot change at accepted boundaries. Every permitted protected parity input must have constant paired discrepancy: selector one; addresses, already equal payload and restored work zero. Under this premise, for a parity with mutable coefficient restriction ℓ, `πΔL = Dℓ`.

Write controls as `L(x)=ℓ_full·x+α` and `R(x)=r_full·x+β`, allowing optional affine offsets. The reversibility conditions are on their **homogeneous parts**: `ℓ·d=r·d=0`. Define `f=πΔ(LR)` by evaluating L and R on both complete current endpoints. It is not the product of their quotient differences.

Require `f∈col(D)` and retain a coefficient vector z satisfying `Dz=f`.

## 2. Rank-drop theorem

The direction update is

`x ↦ x + d L(x)R(x)`.

Its paired-difference matrix becomes `D'=D+f dᵀ=D(I+z dᵀ)`. A rank decrease occurs exactly when

1. `d∈rowspace(D)`, and
2. `zᵀd=1`.

For sufficiency, `I+z dᵀ` has image `d⊥` and kernel span{z}. Because `d∈rowspace(D)`, `ker(D)⊆d⊥`; consequently D restricted to the codimension-one subspace d⊥ has rank `rank(D)-1`. Conversely, if `zᵀd=0`, that update matrix is invertible. If `zᵀd=1` but d is outside rowspace(D), a kernel vector of D has dot product one with d, so every image under D remains obtainable from d⊥ and the rank does not drop.

The condition `zᵀd=1` is independent of the chosen preimage z because d annihilates ker(D).

Adding control preservation, write `d=Dᵀy`. The three requirements become

`yᵀf=1`, `yᵀDℓ=0`, `yᵀDr=0`.

A dual vector y exists exactly when

`f ∉ span{Dℓ,Dr} = span{πΔL,πΔR}`.

Thus the proposed iff is sound, provided `f∈col(D)` and the protected-input premise used in the equality is checked. Save the actual d and z and verify all identities independently; a nonzero-rank diagnostic alone is insufficient.

## 3. Complete fixed-L search requires at most two solution-basis directions

For fixed L, `f(R)=πΔ(LR)` is linear in the coefficients of R, including an optional constant coefficient. The permitted R satisfying `f(R)∈col(D)` form a linear space S. It can be represented directly by the homogeneous joint kernel `[product_columns, D]` in variables `(R,z)`; no expensive projected-space construction is needed.

Set `a=πΔL`, and let P quotient once more by span{a}. Define two linear maps on S:

`A(R)=P f(R)`;

`B(R)=P(f(R)+πΔR)`.

The direction criterion is exactly `A(R)≠0 AND B(R)≠0`. A vector space cannot be the union of two proper linear subspaces. Consequently a suitable R exists iff neither A nor B vanishes identically on S.

Construct it deterministically by scanning a complete basis of the joint solution kernel. Find one basis vector x with A(x) nonzero and one y with B(y) nonzero. If either satisfies both, use it. Otherwise A(y)=0 and B(x)=0, so x+y satisfies both. At most two basis directions are combined. This is a complete feasibility test for the fixed L, unlike trying a zero canonical particular solution and a few arbitrary kernel moves.

A no-witness certificate for that L is that A or B vanishes on the entire independently checked solution-space basis. It is not a certificate for untried L values. If an implementation truncates the feature inventory or nullspace computation, it loses this completeness claim.

## 4. A one-CCX realization exists without scratch

The successful condition forces nonzero d and independent control homogeneous parts. Constant controls or equal/dependent affine controls produce a constant or affine product, whose quotient difference lies in the forbidden span.

A general affine conjugation can map d to one target coordinate and L/R to two control coordinates. More economically:

1. Choose a mutable pivot t with `d_t=1`.
2. Apply `F = ∏ CX(t→j)` for other mutable j with `d_j=1`. This sends direction d to `e_t`.
3. Because the control homogeneous parts annihilate d, the transformed control parities exclude t.
4. Gather the first transformed parity into a non-t pivot a by CX operations. Express the second parity in these new coordinates and gather it into a distinct pivot b. Independence guarantees such b exists, and the second gather preserves the value already placed in a.
5. Apply optional control X offsets, one `CCX(a,b,t)`, then undo the offsets, both gathers and F in reverse order.

The net map is exactly `x+dL(x)R(x)` on **all basis states**, not merely the promised endpoints. It is an involution. No clean or dirty helper wire is required. Intermediate parity pivots can be protected address/selector/invariant wires only under the existing restored-block contract; q7 must be excluded from the entire permitted wire pool so no emitted gate touches it.

With n allowed physical wires and k mutable coordinates, the block uses at most `2[(k−1)+(n−2)+(n−2)]` CX and four X, plus one CCX. The bound is conservative and includes uncomputation. Full saved tapes must still be counted and independently recognized.

For n=106 and k=94 down to 1, all 94 blocks plus at most k CX for each output canonicalization below use at most **52,311 CX**. Adding the retained q22 selector and taking the literal inverse yields a conservative complete-body size around 110,000 static events, comfortably below 250,000 for this specific construction. This is a constructive event-count ceiling conditional on finding all steps, not an observed ANGLE circuit or a new charged-cost result.

## 5. Quotient lifting and output canonicalization

After the update, `D'z=0` in the quotient. The physical parity `z·payload` therefore has a **constant** paired discrepancy c; it need not already be zero. Compute c from the full physical rows and verify constancy on every alias.

Select a mutable pivot j with `z_j=1` (z is nonzero because `z·d=1`). Gather `z·payload` into that pivot with CXs from other mutable coordinates. This is invertible, preserves all prior protected coordinates, and makes j a new constant-difference coordinate. If c=1, apply `CX(selector→j)` to make its paired discrepancy zero. Only the selector's difference one is needed; its common baseline may depend on address.

This produces one new invariant physical payload coordinate and decreases the remaining quotient rank by one. A rank-zero quotient alone must never be reported as a fully invariant payload without this lifting step.

Tiny example: bits `(s,address,z)` and paired states `u=[0,3]`, `v=[5,2]`. The relative selector baseline equals address. Initially `Δz=[1,0]`. For `L=s`, `R=address`, `Δ(LR)=[0,1]`, although `(ΔL)(ΔR)=0`. One CCX makes `Δz=[1,1]`, rank zero modulo the constant. The following selector-to-z CX makes it `[0,0]`. This simultaneously checks nonconstant selector baselines, full-value product differences and the need to lift the quotient.

## 6. Errors the implementation must reject

- **Affine evaluation instead of homogeneous annihilation:** with `L=x0+1`, `R=x1`, `d=e0`, naïvely L(d)=R(d)=0. Nevertheless the map sends both inputs `(x0,x1)=(0,1)` and `(1,1)` to `(1,1)` and is not reversible. The correct test `ℓ·d=0` fails.
- **Fixed-target grammar silently reused:** the new relation can use all 106 allowed address/payload coordinates as parity variables. Some changed physical coordinates may occur in L/R. The target becomes excluded in the adapted coordinate system through the annihilation conditions. Preserve the old 105-controls/fixed-physical-target validator and introduce a versioned direction/affine-block proof.
- **Ignoring common values:** use actual `Δ(LR)`, including both endpoint baselines. Product of differences is generally wrong.
- **Unregistered wider conclusion:** a complete R-space proof for one L or a finite L dictionary is not a global one-CCX impossibility result.
- **Fixed-polynomial polar-rank claim:** affine input basis changes do not lower the polar rank of an unchanged polynomial. This mechanism instead jointly selects a new output parity z and a new product relation on the current support. It does not turn the old 13-CCX selector polynomial into a one-CCX realization.

## 7. Exact synthetic checks

`rank_one_direction_check.py` verifies all binary matrices of dimensions m=1..3 and k=1..3, every control restriction and every f in the matrix image: **186,356 cases**, with **110,047 feasible direction checks**. Both the general affine construction and sparse construction were checked on **2,688 blocks** and **41,664 basis states each**, including all affine control offsets in dimensions three and four. The fixed-L two-linear-map lemma is exhaustively tested on all linear-map pairs for domain and output dimensions one through three. All checks passed; exact counts are in `rank-one-direction-checks.json`.

These tests support the algebra and physical construction. They supply no evidence that the actual ANGLE support will admit a complete sequence. A useful next experiment must freeze the L dictionary, source, full-space R solver, witness rule, caps and stopping policy, then replay every accepted current-support block and the eventual complete body independently.
