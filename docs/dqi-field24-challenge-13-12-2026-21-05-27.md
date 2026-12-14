# What the 428 field products can contribute to 33.8

**Update 13-12-2026-22-40-48.** The [independent follow-up](dqi-field24-review-13-12-2026-22-40-48.md) supersedes the nine-product lower bound and suggested 8+1 experiment below. At least **11 original products must change**, including a requirement for at least five nonlocal replacement gates, under the one-layer assumptions. The next proposed test is 8+3 with a rank-two triple. It remains unproved. The follow-up includes caller-specific quadratic tests and an affine storage check for the 34 repeated site pairs.

Created 13-12-2026-21-05-27, Asia/Qyzylorda, on `codex/dqi-bounded-synthesis` at 18022bac. [Original alternatives](dqi-alternatives-13-12-2026-19-52-31.md) · [Challenge to the 40-product route](dqi-challenge40-13-12-2026-20-21-02.md) · [Computed evidence](evidence/score338-20261213/field24-challenge.json)

## Decision

Treat these sites as a **conditional source of extra margin**. Replacing 99 by 98 at each site saves 428 charged gates. That alone projects to 33.59498 at one error on the editable control. With a separate 40-product multiplier at all 3,495 smaller sites it projects to 33.80285 at two errors. Neither multiplier has been found. The previous 116 shortlisted lists and ten extra probes remain excluded. The 972 specific paired designs per layout still fail through depth three.

In the one-layer model below, a successful replacement must change **at least nine of the 99 original products** and use **at least five products crossing the eleven local blocks**. These are simultaneous necessary conditions. This study does not establish a global optimum for GF(2²⁴).

Cognitive Research used strong inference and model-based reasoning. Three Astra 6.3 reviewers tested physical coverage, small edits and cross-block geometry. If a deletion were enough, an original AND value should be recoverable from its peers and the linear inputs. If a local substitution were enough, eight products should suffice in a four-bit field. Both predictions failed. Independent recalculation from the first raw site reproduced the template hash, block ranks, low-rank enumeration and local inverse checks. The final counting argument extends the reviewers’ seven-product bound to eight.

## Measured scope

The [site inventory](evidence/dqi-product-audit-20261212/sites.json) for [Tony Li and Areeb Ali’s v2 source](dqi-product-audit-12-12-2026-17-41-03.md) contains 428 ordinary products with polynomial 0x194461d. Exclude four products over a repeated-factor algebra. The ordinary sites are disjoint from each other and the 3,495 short products. Their 42,372 CCX, 1,503,327 CX and 1,121 X instructions are unconditional. The 428 count breaks down as 163, 4, 48, 62, 0, 151 in fragment order. The [independent Syed Asad Ali implementation](../third_party/dqi-syed-v12/src/src/controller_work/night_root/extension24_tensor.py) also spends 11 × 9 products. It is a comparator only.

From the concatenated stage assembly and snapshot hashes in the evidence, map fragment f to stage 3 + 2f under `~/bridge-followup-1212`. Use one-based inclusive ranges. Track the CX frame on control rows and inverse frame on output directions. Give independent vectors in each of the three modes successive basis bits in order of appearance. All 428 sites have the same ordered homogeneous template. Hash its three rows as compact JSON without a newline. The first physical site is stage 03, lines 24,711–33,652.

The source reviewer replayed 420 affected layers on 1,536 lanes, matching all 900 output wires. Each snapshot is 900 little-endian 192-byte vectors. Use entries 2i and 2i+1 for layer i. Adjoining each site's 99 actual AND vectors to the constant and all incoming wire vectors increased binary rank by 99. The combined layer gains were 407 × 99, 8 × 141, 2 × 396, 2 × 198 and 1 × 99. In the exceptional 111-gate layer the preceding 12 operations used q837, zero throughout the sample. None of those 12 earns a saving. The first target varied at 62 sites. A replacement must preserve arbitrary target contents and restore every borrowed wire. These observations disprove affine deletion on this sample with the remaining products fixed. They do not certify a new native circuit.

## Cost sensitivity

Use the two [companion vectors](evidence/score338-20261213/budget.json) and take the lower projection at each error count. At Q900 the editable mean is 316,135.1499511719 before substitutions. Savings equal 3,495 × (42 − small cost) + 428 × (99 − large cost) minus all new overhead.

| Small cost | Large cost | Net savings before overhead | One error | Two errors |
|---:|---:|---:|---:|---:|
| 42 | 99 | 0 | 33.57981 | 33.53637 |
| 42 | 98 | 428 | 33.59498 | 33.55152 |
| 42 | 84 | 6,420 | 33.81025 | 33.76651 |
| 42 | 81 | 7,704 | 33.85710 | 33.81330 |
| 41 | 90 | 7,347 | 33.84405 | 33.80026 |
| 40 | 99 | 6,990 | 33.83101 | 33.78725 |
| 40 | 98 | 7,418 | 33.84664 | 33.80285 |

At one and two errors the required net savings are 6,138.252 and 7,339.795 mean gates. With 40 at every smaller call, 350 of the 428 one-gate substitutions would cover two errors at zero other overhead. All 428 leave just 78.205 gates in total. The previous Q899 projection with 56.52 bridge overhead gives 33.81024 at two errors, but five exterior peaks remain. With no smaller-site improvement, the whole-site targets are 84 and 81 respectively. Pricing assumes unchanged width and error counts.

## Why four or fewer cross-block products cannot work

Allow arbitrary linear readout and repairs, and ANDs of two binary linear forms mixing the 48 input bits. Compare alternating polar matrices, so affine terms disappear. Each product contributes a rank-two wedge. A local product's endpoints belong to the combined eight-dimensional control space Uᵢ of one original nine-term block. Cᵢ denotes its four-dimensional output space. An arbitrary first-layer collection of mixed products is a relaxation of a reversible XOR update. Higher nonlinear depth and caller-specific restrictions require separate analysis.

1. All 462 choices of six blocks span 24 coordinates in each mode. Within each block, first-appearance normalization gives the same nine terms. Let L(x) = M(x,1) and R(y) = M(1,y). Evaluating M(L⁻¹x,R⁻¹y) on all 256 pairs gives GF(16) under the recorded basis map, polynomial 0x13. The eleven exterior squares of Uᵢ span 308 = 11 × 28 dimensions. Their sum S is direct.
2. A rank-two wedge in S must be local. Project its row and column spaces separately along disjoint groups of five other blocks to isolate block i. The projected matrix equals its component in block i, so each nonzero component has rank two. If k components are nonzero, concatenate bases of their support planes into V. For k ≤ 6 the rank is 2k. Otherwise rank(VJVᵀ) ≥ 2 rank(V) − 2k ≥ 24 − 2k, with J blockwise swap. Rank two requires k = 11 and rank(V) = 12. Each later plane then projects onto each of the first six planes. Write A_gi for the four-bit columns of block g on coordinate chunk i, using positions 0,1,3,4 inside g. The same map acts on both inputs. Plane zero would be invariant under two copies of A₆₀ A₆₁⁻¹ A₇₁ A₇₀⁻¹. Its binary columns [5,10,11,13] give order five with no nonzero fixed vector. An invariant binary plane is impossible since GL(2,2) has order six.
3. A complete local product requires at least nine gates. For nonzero GF(16) selector t the polar rank is eight. At weight four the four products form a symplectic basis, hence each active plane with trace-coordinate determinant δ satisfies Tr(δ/t) = 1. With eight labels the 15 weights sum to 64 and their squares sum to at least 288 by pair counting. Subtracting four from each weight leaves nonnegative excess of total four and squared sum at least 16. Hence one selector has weight eight and the rest four. Scale the exceptional selector to 1. For every label c with Tr(c) = 1, no δ satisfies all seven remaining active equations. Direct enumeration uses Tr(x) = x >> 3 in this polynomial basis. Zero labels can be discarded, and fewer than eight cannot meet the weight sum.
4. If one output dimension is lost, seven gates would require seven selectors of weight four, giving every nonzero three-bit label once by binary character inversion. Scale the selector hyperplane to Tr(t) = 0. For c = 2 the active selectors 4,5,6,7 admit no common δ. Thus eight gates remain necessary. Losing two or three dimensions still requires at least six or four gates by the weight sum.
5. Suppose m ≤ 4 nonlocal products contribute output directions spanning D of dimension d. For m > 0, reducing the polar tensor modulo S forces d ≤ m − 1, since every nonlocal product has nonzero coset. Project output modulo D. The disjoint local components now require at least 9,8,6,4 local gates for rᵢ = dim(Cᵢ ∩ D) equal to 0,1,2,3. Any six Cᵢ are independent, so Σrᵢ ≤ d ≤ 3. All partitions save at most m except a single rᵢ = 3 with m = 4. When m = 0 all eleven full costs apply.
6. In the exception precisely four local products remain for this block. The four nonlocal labels span three dimensions with their unique dependency summing all four to zero. Indeed their nonzero cosets must all coincide. For each selector their active sum belongs to S. Its component here has rank at most twice the active count by the separate row and column projections. Normalize the selector killing D to 1. It activates all four local gates. The other selectors pair as t and t+1, with complementary local activations. One pair activates all four nonlocals, the other six pairs activate two. Thus each member of those six pairs needs exactly two locals. At equality their determinant equations apply, because the remaining alternating matrix of rank at most four splits into two wedges. For a given local label the exceptional pair omits exactly one of eight active tests. Scaling that exception to 1 gives the same impossible seven equations as step 3.

## Why editing eight or fewer original products fails

Here S₀ is the smaller span of the 99 original binary cross matrices xxᵀ. Its rank is 99. In polar form a cross matrix of rank r has rank 2r. The following test allows arbitrary output relabeling of all retained gates. Count a changed homogeneous gate by its polar form, since linear differences are free.

**Low-rank certificate.** A nonzero matrix of rank one in S₀ must be one original singleton. A rank-two matrix in S₀ has coefficient support confined to one block or two singleton terms in distinct blocks. The computational part can be replayed from the three rows of masks in the evidence.

- Write M = B + D₀, where D₀ contains the first six diagonal chunks and B the last 45 terms. For each chunk k the off-diagonal 4 × 20 rectangle is contributed only by B. If its rank is at most two, two independent binary row masks annihilate it. Enumerate the 35 planes by 0 < u < v < (u XOR v) < 16. For each term x let y be x with chunk k cleared. Concatenate y times the parity of u against chunk k and y times the parity of v against chunk k. Solve for all binary combinations of the 45 resulting columns giving zero. Union over planes, then intersect across chunks. The successive counts are 96,544, 2,008, 1,294, 1,216, 1,186 and 1,186.
- Reconstruct all 1,186 matrices B. One has rank zero, 45 have rank one and each uses just one term. All others have rank two and use either one block or two singleton terms. Restrict B to two row chunks and two disjoint column chunks. Each side retains its rank because the at most two contributing late blocks are independent modulo any other four early blocks. Use a full-rank minor there as a pivot in M. On the two unused chunks the Schur complement leaves exactly D₀, of rank at most 2 − rank(B). Vary the unused chunks. If B is zero, add the six diagonal ranks directly. The individual nine-term blocks are identical up to coordinates, completing the classification.

**Replacement argument.** Drop d ≤ 8 terms and allow at most d − 1 fresh products. Use a minimal edit, stripping repeated or restored products. A one-block edit already fails. Restrict the left inputs to kill five other blocks and the right inputs to kill the other five. The selected local multiplication survives in full and would use at most eight gates.

For a multiblock edit let r be the rank of the dropped output labels. Modulo retained products the target slices span r dimensions. If the fresh products have coset rank q modulo S₀ then q ≤ d − 1 − r. No fresh product lies in S₀ by the rank-one certificate. For q = 1 all pairwise differences lie in S₀ and have cross rank at most two. Their supports must collectively cover every dropped position. Take differences from one fixed fresh gate. If one support has at least three terms, it is confined to one block and any difference touching another block contradicts the classification. Otherwise all supports have size at most two with pairwise distance at most two. Two-element supports intersect pairwise, forming a star or triangle, and every singleton meets each pair. At most d − 2 such sets cover at most d − 1 positions. This excludes q ≤ 1.

For 1 through 8 terms inside one block the minimum ranks of the output labels are 1,2,2,3,3,4,4,4. Sum the ranks of up to six occupied blocks. Through d = 7 all multiblock choices have r ≥ d − 2. At d = 8 only 7+1 and 5+3 can give r = 5. There are 35,640 and 5,940 such selections respectively. Each would need seven fresh products of coset rank exactly two.

- The five-dimensional relation space among those seven cosets maps bijectively onto the five-dimensional target slice space modulo retained terms. Therefore every pair of fresh gates in the same coset gives a distinct nonzero selector word on the dropped positions.
- Seven gates in at most three nonzero cosets give at least five such pairs. In the seven-, five- and three-term selections of minimum rank, each nonzero selector word has weight at least two, verified by enumerating the 15 local selectors. In 7+1 only one pair could give the exceptional singleton word. All other pair sums must hit at least two positions inside a single block. By the low-rank certificate their entire support lies in that block and their polar rank is four.
- A sum of two rank-two wedges reaching rank four has image spanning both constituent planes. Both gates in such a pair must therefore be local. But at least five of the seven fresh gates must be nonlocal by the previous section. That allows just one local pair, fewer than the required four. This closes both eight-term cases.

## Next discriminating experiment

Start with nine removed products split **8+1** between two blocks. This split can leave three dimensions of freedom modulo S₀. Classify sums from three distinct cosets using a rank-three rectangle test before attempting a full endpoint search. Also admit a genuinely different 24-bit representation or deeper arithmetic if its reversible cost is competitive. The eight-term argument makes no sufficiency claim for nine. Check any witness against the entire 24-bit tensor, the target XOR and original affine offsets, then both directions, phase and restoration on actual site layouts. Price the complete decoder before considering certification.

The [automated bilinear lower-bound literature](https://arxiv.org/abs/2603.07280) supplies context for rank screens. The exclusions here are specific to this template and one nonlinear layer. They are computational and algebraic research results, without a formal proof assistant certificate.

## Computational appendix

Run this Python 3.13 calculation from the checkout root with assertions enabled. It independently checks the finite enumerations using the recorded template. The source and native replay observations require the separate stage files and snapshots.

```python
from collections import Counter
from functools import reduce
from itertools import combinations
from operator import xor
from pathlib import Path
from hashlib import sha256
import json
D = Path('docs/evidence/score338-20261213')
report = json.loads((D / 'field24-challenge.json').read_text())
a, b, c = report['site_template']

def basis(rows):
    piv = {}
    for x in rows:
        while x:
            if x.bit_length() not in piv:
                piv[x.bit_length()] = x
                break
            x ^= piv[x.bit_length()]
    return piv

def normalize(L):
    piv = {}
    r = []
    for x in L:
        y = 0
        while x and x.bit_length() in piv:
            v, i = piv[x.bit_length()]
            x ^= v
            y ^= i
        if x:
            piv[x.bit_length()] = (x, y ^ 1 << len(piv))
            y = 1 << len(piv) - 1
        r.append(y)
    return r
a, b, c = map(normalize, (a, b, c))
assert a == b
identity = sha256(json.dumps([a, b, c], separators=(',', ':')).encode()).hexdigest()
assert identity == '43399305470aa4162b65c2816acc5445f6736e5abdade9c6dee7874a81162032'

def outer(x, y, n=24):
    return sum((y << i * n for i in range(n) if x >> i & 1))

def rk(rows):
    return len(basis(rows))
six = [sum((rk((v for i in g for v in L[9 * i:9 * i + 9])) == 24 for g in combinations(range(11), 6))) for L in (a, b, c)]
assert six == [462] * 3
forms = [[a[9 * g + i] for i in (0, 1, 3, 4)] for g in range(11)]
U = [row + [v << 24 for v in row] for row in forms]
wedgerank = rk((outer(x, y, 48) ^ outer(y, x, 48) for group in U for x, y in combinations(group, 2)))
assert wedgerank == 308

def mx(g, i):
    return [v >> 4 * i & 15 for v in forms[g]]

def transform(A, v):
    return reduce(xor, [a for i, a in enumerate(A) if v >> i & 1], 0)

def inverse(A):
    return [[transform(A, x) for x in range(16)].index(1 << i) for i in range(4)]

def ratio(v):
    for m in [inverse(mx(7, 0)), mx(7, 1), inverse(mx(6, 1)), mx(6, 0)]:
        v = transform(m, v)
    return v
rr = [ratio(1 << i) for i in range(4)]
assert all((v != ratio(v) and v == ratio(ratio(ratio(ratio(ratio(v))))) for v in range(1, 16)))
xs = [outer(x, x) for x in a]
assert rk(xs) == 99
for i in range(11):
    assert [normalize(L[9 * i:9 * i + 9]) for L in (a, b, c)] == [a[:9], b[:9], c[:9]]

def product(x, y):
    return reduce(xor, [z for l, r, z in zip(a[:9], b[:9], c[:9]) if (l & x).bit_count() & (r & y).bit_count() & 1], 0)
from itertools import combinations
from collections import Counter

def mul(x, y):
    r = 0
    while y:
        if y & 1:
            r ^= x
        x = x << 1 ^ (19 if x & 8 else 0)
        y >>= 1
    return r

def tr(x):
    return x >> 3
inv = {x: next((y for y in range(1, 16) if mul(x, y) == 1)) for x in range(1, 16)}

def viable(label, excl):
    T = [t for t in inv if tr(mul(t, label)) and t not in excl]
    return [d for d in inv if all((tr(mul(d, inv[t])) for t in T))]
print('d0', [viable(c, (1,)) for c in range(8, 16)])
print('d1', [viable(c, range(8, 16)) for c in range(2, 16, 2)])
print('d3', [[viable(c, (h, h + 1)) for c in range(8, 16)] for h in range(2, 16, 2)])

def trace(x):
    a = x
    v = 0
    for _ in range(4):
        v ^= a
        a = mul(a, a)
    return v
assert all((trace(x) == tr(x) for x in range(16)))
lr = [product(i, 1) for i in range(16)]

def star(x, y):
    return product(lr.index(x), lr.index(y))

def fieldmap(g):
    powers = [product(1, 1)]
    for i in range(3):
        powers.append(star(powers[-1], g))
    return [transform(powers, t) for t in range(16)]

def matches(m):
    return len(set(m)) == 16 and all((star(m[x], m[y]) == m[mul(x, y)] for x in range(16) for y in range(16)))
maps = [fieldmap(g) for g in range(16) if matches(fieldmap(g))]
assert len(maps) == 4

def ker(rows):
    piv = {}
    K = []
    for i, v in enumerate(rows):
        m = 1 << i
        while v:
            if v.bit_length() not in piv:
                piv[v.bit_length()] = (v, m)
                break
            x, j = piv[v.bit_length()]
            v ^= x
            m ^= j
        if not v:
            K.append(m)
    return K

def span(rows):
    items = [0]
    for v in rows:
        items.extend([x ^ v for x in items])
    return items
planes = [(u, v) for u in range(1, 16) for v in range(u + 1, 16) if v < u ^ v]
assert len(planes) == 35
sizes = []
for k in range(6):
    good = set()
    for u, v in planes:
        rows = []
        for x in a[54:]:
            high = x >> 4 * k & 15
            low = x & ~(15 << 4 * k)
            rows.append((high & u).bit_count() % 2 * low ^ (high & v).bit_count() % 2 * low << 24)
        good.update(span(ker(rows)))
    if not k:
        active = good.copy()
    active.intersection_update(good)
    sizes.append([len(good), len(active)])
print('intersections', sizes)

def rankmatrix(x):
    return rk((x >> i * 24 & 16777215 for i in range(24)))
hist = Counter()
for m in active:
    v = reduce(xor, [x for i, x in enumerate(xs[54:]) if m >> i & 1], 0)
    blocks = sum((bool(m & 511 << 9 * i) for i in range(5)))
    r = rankmatrix(v)
    assert r <= 2 and (r != 1 or m.bit_count() == 1) and (blocks < 2 or m.bit_count() == 2)
    hist[r, m.bit_count(), blocks] += 1
print(hist)
print('cross', rr, 'field', maps[0])
ranks = [Counter((rk(t) for t in combinations(c[:9], n))) for n in range(1, 10)]
print(ranks)

def parts(n, ma=9):
    if not n:
        yield ()
        return
    for i in range(min(ma, n), 0, -1):
        for tail in parts(n - i, i):
            yield ((i,) + tail)
cases = []
for d in range(2, 10):
    for part in parts(d):
        if len(part) == 1:
            continue
        lower = sum((min(ranks[v - 1]) for v in part[:6]))
        if d - lower >= 3:
            cases.append([d, part, lower])
print('cases', cases)
for n in (3, 5, 7):
    R = min(ranks[n - 1])
    expect = 2
    weights = [min((sum(((v & z).bit_count() % 2 for v in q)) for z in range(1, 16) if any(((v & z).bit_count() % 2 for v in q)))) for q in combinations(c[:9], n) if rk(q) == R]
    assert min(weights) >= expect
    print(n, R, len(weights), Counter(weights))
assert not any((viable(x, (1,)) for x in range(8, 16)))
assert not viable(2, range(8, 16))
assert all((not viable(x, (h, h + 1)) for x in range(8, 16) for h in range(2, 16, 2)))
assert all([tr(mul(2, s)) for s in range(4, 8)])
assert min((sum((v * (v - 1) // 2 for v in part)) for part in parts(7) if len(part) <= 3)) == 5
assert sizes == report['rectangles']
assert [[r, w, g, n] for (r, w, g), n in sorted(hist.items())] == report['rank_histogram']
assert rr == report['cross_ratio'] and maps[0] == report['gf16_map']
assert all((len(set(q)) == len(q) for q in (a, b, c)))
assert min((sum((v * (v - 1) // 2 for v in part)) for part in parts(7) if len(part) <= 3)) == 5
print('Template replay passed')
```
