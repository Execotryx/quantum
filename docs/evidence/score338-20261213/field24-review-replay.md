# Independent checks of the 24-bit follow-up

Created 13-12-2026-22-40-48, Asia/Qyzylorda. [Analysis](../../dqi-field24-review-13-12-2026-22-40-48.md) · [Expected outcomes](field24-review.json)

Run the blocks separately from the worktree root with Python 3.13, assertions enabled. The algebra uses the stored masks. The physical replay requires the original stage files, pairs.json and snapshots.bin under ~/bridge-followup-1212. The last two columns for deficient sites are the mixed and separated ranks. The native replay compares all 900 final wires.

## Finite checks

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
from itertools import combinations_with_replacement
from math import comb
from collections import defaultdict
from functools import lru_cache

def partitions(n, k=9):
    if n == 0:
        yield ()
        return
    if not k:
        return
    for i in range(min(n, k), 0, -1):
        for p in partitions(n - i, i):
            yield ((i,) + p)

def rankmatrix(x):
    return rk((x >> i * 4 & 15 for i in range(4)))
mat = [outer(x, x, 4) for x in a[:9]]
vm = [reduce(xor, [x for i, x in enumerate(mat) if mask >> i & 1], 0) for mask in range(512)]
rmat = list(map(rankmatrix, vm))
assert rmat.count(0) == 1
full = [sum(((v & t).bit_count() % 2 << k for k, v in enumerate(c[:9]))) for t in range(16)]
assert all((rmat[x] == 4 for x in full[1:]))

def maskstats(m):
    lab = {x & m for x in full}
    ranks = {x: 4 for x in lab}
    for u, r in enumerate(rmat):
        if u & m in ranks:
            ranks[u & m] = min(ranks[u & m], r)
    return (len(lab).bit_length() - 1, sum((x.bit_count() == 1 for x in lab)), tuple((Counter(ranks.values())[i] for i in range(1, 5))))
stats = {i: Counter((maskstats(m) for m in range(1, 512) if m.bit_count() == i)) for i in range(1, 10)}
from itertools import product
import json

def mapsix(early):
    late = sorted(set(range(11)) - set(early))
    blocks = list(early) + late
    rows = normalize([x for i in blocks for x in forms[i]])
    return [[tuple((x >> 4 * i & 15 for x in rows[4 * g:4 * g + 4])) for i in range(6)] for g in range(6, 11)]

@lru_cache(None)
def rev(x):
    return tuple(inverse(x))

@lru_cache(None)
def chain(x, y):
    return tuple((transform(x, v) for v in y))

@lru_cache(None)
def good(x):
    cubed = chain(x, chain(x, x))
    return all((transform(cubed, v) != v for v in range(1, 16)))

def rect(P, i, j, g, h):
    return good(chain(chain(P[g][i], rev(P[g][j])), chain(P[h][j], rev(P[h][i]))))
counts = Counter()
for E in combinations(range(11), 6):
    P = mapsix(E)
    assert all((rk(x) == 4 for row in P for x in row))
    tests = {(i, j, g, h): rect(P, i, j, g, h) for i, j in combinations(range(6), 2) for g, h in combinations(range(5), 2)}
    counts[sum(tests.values())] += 1
    for I in combinations(range(6), 4):
        for G in combinations(range(5), 3):
            assert any((tests[i, j, g, h] for i, j in combinations(I, 2) for g, h in combinations(G, 2)))
print('frames', counts)
patterns = []
for k in range(4, 34):
    for part in partitions(k, 3):
        if len(part) > 11:
            continue
        L = sum(part[:6])
        if 2 * L - k > 3:
            continue
        patt = [part.count(i) for i in (3, 2, 1)]
        patterns.append(patt)
        if part == (1,) * 11:
            continue
        assert (k + 3) // 2 == L
        assert any((part[:6].count(r) >= 4 and part[6:].count(r) >= 3 for r in (1, 2, 3)))
print('cross ranks', patterns)

def short_words(cols, sz):
    return [sum((1 << j for j in S)) for S in combinations(range(len(cols)), sz) if not reduce(xor, [cols[j] for j in S], 0)]
fano = Counter()
for cols in combinations_with_replacement(range(1, 8), 9):
    if sum((cols.count(c) for c in set(cols) if cols.count(c) == 1)) < 5:
        continue
    words = short_words(cols, 2) + short_words(cols, 3)
    assert rk(words) == 6
    assert all((rk((w for i, w in enumerate(words) if mask >> i & 1)) + rk((w for i, w in enumerate(words) if not mask >> i & 1)) > 6 for mask in range(1, 1 << len(words) - 1)))
    fano[len(set(cols))] += 1
print('syndromes', fano)
H = short_words(list(range(1, 8)), 3)
assert len(H) == 7 and rk(H) == 4
hits = []
for i in range(9):
    R = [t for t in range(1, 16) if rmat[full[t] ^ 1 << i] == 3]
    assert len(R) == 8
    hits.append(max((sum(((t & v).bit_count() % 2 for t in R)) for v in range(1, 16))))
assert max(hits) < 7
print('punctures', hits)
from itertools import product

def splits(n):
    result = Counter()
    possible = defaultdict(set)
    for p in partitions(n):
        if len(p) == 1:
            continue
        for terms in product(*[sorted(set(((t[0], t[1]) for t in stats[i]))) for i in p]):
            rank = sum((t[0] for t in terms))
            singles = sum((t[1] for t in terms))
            if len(p) >= 7:
                R = max(sum(sorted([t[0] for t in terms], reverse=True)[:6]), max((t[0] for t in terms)) + (6 if len(p) >= 8 else 5))
                if all((x == 1 for x in p)):
                    R = max(R, min((s for s in range(6, len(p) + 1) if (2 ** (len(p) - s) - 1) * 7 * 2 <= len(p) * 2 ** (len(p) - s))))
                assert R >= n - 2, (p, R)
                result['rank'] += 1
                continue
            if rank >= n - 2:
                result['rank'] += 1
                continue
            if sum((t[0] < m for t, m in zip(terms, p))) <= 1:
                result['shorten'] += 1
                continue
            if rank == n - 3:
                assert singles <= 2, (p, terms)
                possible['pairs'].add(p)
            else:
                assert n == 10 and rank == 6 and (p in [(7, 3), (5, 5)]) and (singles == 0)
                possible['lines'].add(p)
    return {k: sorted(v) for k, v in possible.items()}
print(splits(9), splits(10))
result = dict(splits={n: splits(n) for n in [9, 10]}, cross_counts=dict(counts), profiles=patterns, fano=dict(fano), hamming=hits, local_counts={i: sorted({(s[0], s[1]) for s in st}) for i, st in stats.items()})
assert json.loads(json.dumps(result)) == json.loads((D / 'field24-review.json').read_text())['algebra']
```

## Physical replay

```python
from collections import Counter, defaultdict
from pathlib import Path
import json, itertools, hashlib
root = Path.home() / 'bridge-followup-1212'
ev = Path('docs/evidence/score338-20261213')
prior = json.loads((ev / 'field24-challenge.json').read_text())
layers = json.loads((root / 'pairs.json').read_text())['layers']
sites = [(f, l, h) for f, l, h, n, m in json.loads(Path('docs/evidence/dqi-product-audit-20261212/sites.json').read_text()) if m == ['0x194461d']]
one = (1 << 1536) - 1

def basis(seq):
    piv = {}
    for v in seq:
        while v:
            if v.bit_length() not in piv:
                piv[v.bit_length()] = v
                break
            v ^= piv[v.bit_length()]
    return list(piv.values())

def rk(seq):
    return len(basis(seq))
S = open(root / 'snapshots.bin', 'rb')
assert hashlib.file_digest(S, 'sha256').hexdigest() == prior['native_review']['snapshot']

def snapshot(i):
    S.seek(i * 900 * 192)
    return [int.from_bytes(S.read(192), 'little') for _ in range(900)]
vectors = {}
collect = {}
deficient = []
wires = 0
for f in range(6):
    with open(root / ('stage-%02d.kmx' % (3 + 2 * f)), 'rb') as src:
        line = 0
        for z, (fid, start, end, *_) in enumerate(layers):
            if fid != f:
                continue
            group = [t for t in sites if t[0] == f and t[1] >= start and (t[2] <= end)]
            if not group:
                continue
            assert line < start
            for _ in itertools.islice(src, start - line - 1):
                pass
            q = snapshot(2 * z)
            before = q.copy()
            log = {}
            for pos, s in enumerate(itertools.islice(src, end - start + 1), start):
                op, *qs = s.split()
                w = [int(t[1:]) for t in qs]
                if op == b'X':
                    q[w[0]] ^= one
                elif op == b'CX':
                    q[w[1]] ^= q[w[0]]
                elif op == b'SWAP':
                    u, v = w
                    q[u], q[v] = (q[v], q[u])
                else:
                    assert op == b'CCX'
                    x, y = (q[w[0]], q[w[1]])
                    log[pos] = (x, y, x & y)
                    q[w[2]] ^= x & y
            assert q == snapshot(2 * z + 1)
            line = end
            wires += 1
            for t in group:
                X, Y, P = map(list, zip(*(val for k, val in log.items() if t[1] <= k <= t[2])))
                assert len(P) == 99 and rk(before + [one] + P) == rk(before + [one]) + 99
                vectors[t] = set(P)
                collect[t] = P
                A = basis([one] + X)[1:]
                B = basis([one] + Y)[1:]
                T = [one] + A + B
                assert len(A) == len(B) == 24 and rk(T) == 49
                full = rk(T + [u & v for u, v in itertools.combinations(A + B, 2)])
                if full != 1177:
                    sep = rk(T + [u & v for u in A for v in B])
                    deficient.append([z, f, t[1], full, sep])
    print(f, len(vectors), flush=True)
assert len(vectors) == 428 and wires == 420
owners = defaultdict(list)
for t, vs in vectors.items():
    for v in vs:
        owners[v].append(t)
pairs = Counter((tuple(sorted(ids)) for ids in owners.values() if len(ids) > 1))
assert len(pairs) == 34 and all((n == 99 and len(p) == 2 for p, n in pairs.items()))
assert all((u[0] < 3 <= v[0] for u, v in pairs))
reps = [v for v, ids in owners.items() if len(ids) > 1]
assert len(reps) == 3366
print('deficient', deficient)
print('repeat rank', rk(reps + [one]) - 1)
cuts = []
for ix in (819, 820):
    base = [one] + snapshot(ix)
    span = rk(base)
    whole = rk(base + reps)
    solo = sorted((rk(base + list(vectors[l])) - span for l, r in pairs))
    cuts.append(dict(snapshot=ix, wires_affine=span - 1, combined_affine=whole - 1, increment=whole - span, per_pair=solo))
print(cuts, flush=True)
rec = dict(deficient=deficient, pairs=sorted(pairs), repeat_rank=rk(reps + [one]) - 1, cuts=cuts)
from operator import xor
from functools import reduce
C = prior['site_template'][2]

def results(t):
    return [reduce(xor, (x for x, v in zip(collect[t], C) if v >> i & 1), 0) for i in range(24)]
stats = []
for ix in [819, 820]:
    base = [one] + snapshot(ix)
    total = rk(base)
    projected = [results(v) for u, v in pairs]
    joint = rk(base + sum(projected, []))
    extra = [rk(base + row) - total for row in projected]
    stats.append(dict(ix=ix, combined=joint - 1, additional=joint - total, individual=extra))
print(stats)
matches = sum((rk(results(u) + results(v)) == 24 for u, v in pairs))
print('matched', matches)
results_file = json.loads((ev / 'field24-review.json').read_text())
assert json.loads(json.dumps(rec)) == results_file['physical']
assert dict(statistics=stats, matched=matches) == results_file['outputs']
```
