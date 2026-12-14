# Replay of the remaining 12-bit pairs

Created 14-12-2026-03-07-37, Asia/Qyzylorda. [Investigation](../../dqi-joint-suffix-14-12-2026-03-07-37.md) · [Expected data](joint-suffix.json)

Run this single Python block with assertions enabled from the worktree root, keeping the prior evidence files in place. It uses the standard library. It extends the [previous replay](field93-replay.md) with a check of two basis changes, direct evaluation of shared shifts, the old single-edge control, and three representative ablations. No circuit backend is involved.

The two basis changes are recorded by columns, with bits from low to high. The first is an automorphism of the 2,187-call template. The second maps its inputs and outputs to the 1,308-call template. Each permutation points from the destination's candidate index to the original index. Candidate pairs use the zero-based order of each original list.

For each layout the JSON records eligible first sources and individual destinations, the old test's unresolved flag, and the distinct surviving first-step branches. The flip codes in destination order are 1 for the second factor, 2 for the first, and 3 for both. Each ranks list gives the dimension of the excluded output span T on successive checks until contradiction. The relaxed count and extra flip assignments come from allowing only one destination to fire at once in the first test. The control rows contain the two pair indices, relaxed branch count, number unresolved without later-order evidence, number unresolved after merging destination spans, and whether any branch remains open without a common shift vector.

```python
from pathlib import Path
from hashlib import sha256
import json, itertools, collections
from functools import cache
D=Path('docs/evidence/score338-20261213')
names=['field93.json','alternatives.json','../dqi-product-audit-20261212/constraints.json']
digests={f:sha256((D/f).read_bytes()).hexdigest() for f in names}
prior,a,c=[json.loads((D/f).read_text()) for f in names]
assert all(prior['input_sha256'][f]==digests[f] for f in names[1:])
def rk(rows):
    B={}
    for row in rows:
        while row:
            l=row.bit_length()
            if l not in B:
                B[l]=row
                break
            row ^= B[l]
    return len(B)
def survivors(idx):
    return prior['multilayer_12'][str(c[idx]['calls'])]['after_branch']
def terms(idx):
    return c[idx]['terms'],c[idx+2]['terms'],a['layers'][str(c[idx]['calls'])]['pairs']
def dot(x,y): return (x&y).bit_count()&1
def act(M,x):
    y=0
    for i,v in enumerate(M):
        if x>>i&1:y^=v
    return y
def transpose(M,x):
    return sum(dot(u,x)<<i for i,u in enumerate(M))
def check_maps(dst,H,R):
    assert rk(H)==rk(R)==12
    t,out,P=terms(0)
    td,od,Pd=terms(dst)
    pi=[t.index(transpose(H,u)) for u in td]
    assert sorted(pi)==list(range(42))
    assert [act(R,out[m]) for m in pi]==od
    def pair(row,idx,ctrl):
        i,j,u,v,w,z=row
        assert u==v and w==z
        return sorted([idx[i],idx[j]]),sorted([ctrl(u),ctrl(w)])
    reference=[pair(row,list(range(42)),lambda v:v) for row in P]
    perm=[]
    for a0,b0 in survivors(dst):
        hits=[reference.index(pair(Pd[h],pi,lambda v:transpose(H,v))) for h in (a0,b0)]
        perm.append(survivors(0).index(sorted(hits)))
    assert sorted(perm)==list(range(9))
    return dict(H=H,R=R,permutation=perm)
maps=[check_maps(0,[2,3,8,12,32,48,128,192,512,768,2048,3072],[3,1,12,4,48,16,192,64,768,256,3072,1024]),
      check_maps(3,[2396,1960,1233,3170,2656,1456,992,624,112,144,2304,1792],[4,12,1,2,1467,4053,2615,1309,3177,2230,2578,1315])]
print(maps)

def ablate(choices,relaxed,run,grow):
    def probe(b,drop_S=False,merge=False):
        k=b['source']
        U=set(b['dest'])
        V=set().union(*(set(f['dest']) for f in relaxed if f['source']==k))
        return int(run(grow(V if merge else U),set() if drop_S else {k}|U,False,[]))
    lose_order=sum(probe(b,drop_S=True) for b in relaxed)
    lose_precise=sum(probe(b,merge=True) for b in relaxed)
    lose_common=any(run(grow(set(u)), {k}|set(u),False,[])
                    for k,J in choices.items()
                    for l in range(len(J),0,-1)
                    for u in itertools.combinations(sorted(J),l))
    return len(relaxed),lose_order,lose_precise,lose_common

controls=[]
results={}
for idx in [0,3]:
    layout=str(c[idx]["calls"])
    cases=[]
    t = c[idx]["terms"]
    pairs = a["layers"][str(c[idx]["calls"])]["pairs"]
    C = [sum(((x & z).bit_count() % 2) << i for i, z in enumerate(t)) for x in range(4096)]
    Q = [
        sum(
            (((x & u).bit_count() & (x & v).bit_count()) % 2) << i
            for i, (_, _, u, _, v, _) in enumerate(pairs)
        )
        for x in range(4096)
    ]
    bank = collections.defaultdict(list)
    for x, k in enumerate(C[1:], 1):
        for y in range(1, x + 1):
            s = k & C[y]
            if s.bit_count() <= 5:
                bank[s].append((Q[x ^ y], x, y))
    print("supports", len(bank))
    for i,j in survivors(idx):
        p,q=pairs[i],pairs[j]
        d = sum(1 << m for m in set(p[:2] + q[:2]))
        assert d.bit_count()==4
        mix = (1 << i) | (1 << j)
        subset = [0]
        for m in p[:2] + q[:2]:
            subset += [r | (1 << m) for r in subset]
        def success(r):
            return any(not h & mix for h, _, _ in bank.get(r, []))
        assert not any(success(r) for r in subset)
        ok = []
        bad = []
        uns = []
        for k in range(42):
            if d >> k & 1:
                continue
            vals = [r for r in subset if success(r | (1 << k))]
            if len(vals) == 1 and vals[0] == 0:
                ok.append(k)
            elif len(vals) > 1:
                bad.append(k)
            else:
                uns.append(k)
        assert (len(ok),len(bad),len(uns))==(26,12,0)
        out = c[idx + 2]["terms"]
        # Mixed seed singleton residual ranks and combined lower bound
        assert rk(x for x in range(4096) if Q[x] & mix == 0) == 12
        residual = []
        groups = []
        for kind in [1 << i, 1 << j, mix]:
            B = {}
            def add(row, v):
                while row:
                    l = row.bit_length()
                    if l not in B:
                        B[l] = row, v
                        return
                    a0, b0 = B[l]
                    row ^= a0
                    v ^= b0
                if v:
                    residual.append(v)
            for z in range(4096):
                if Q[z] & mix == kind:
                    add((1 << 24) | z, 0)
                    add((1 << 24) | (z << 12), 0)
            start = len(residual)
            for m in p[:2] + q[:2]:
                for h, x, y in bank[1 << m]:
                    if h & mix == kind:
                        add((1 << 24) | (x << 12) | y, out[m])
                        add((1 << 24) | (y << 12) | x, out[m])
            if kind != mix:
                groups.append(residual[start:])
                assert len(residual) > start
        assert rk(residual) == 4
        raw = c[idx + 2]["terms"]
        # Quotient out an arbitrary constant by taking row differences.  The RHS
        # is just the omitted terms after cancelling the active good gates.
        @cache
        def pts(k, others):
            masks = subset[:]
            for m in others:
                masks += [w | (1 << m) for w in masks if w.bit_count() < 4]
            B = {}
            for r in masks:
                for h, x, y in bank.get(r | (1 << k), []):
                    if h & mix:
                        continue
                    v = 0
                    for u in p[:2] + q[:2]:
                        if r >> u & 1:
                            v ^= raw[u]
                    for row in [x << 12 | y, y << 12 | x]:
                        z1 = (1 << 36) | (row << 12) | v
                        while z1:
                            l = z1.bit_length()
                            if l not in B:
                                B[l] = z1
                                break
                            z1 ^= B[l]
            return tuple(sorted([(x >> 12, x & 4095) for x in B.values() if x >> 36 == 0]))
        @cache
        def vec(rows, mask):
            return sum((((x & mask).bit_count()) & 1) << (12 * f) for f, (x, _) in enumerate(rows))
        def joint(k, targets, full):
            # An active outgoing edge can flip either or both controls.
            targets = sorted(targets)
            assert len(targets) <= 8
            branches = []
            for size in range(1, len(targets)+1):
                for dest in itertools.combinations(targets, size):
                    masks = subset[:]
                    for m in dest:
                        masks += [r | (1 << m) for r in masks if r.bit_count() < 4]
                    rows = set()
                    for r in masks:
                        if not full and (r & ~d).bit_count()>1:
                            continue
                        for h,x,y in bank.get(r | (1 << k), []):
                            if h & mix:
                                continue
                            for u,v in [(x,y),(y,x)]:
                                # Two direct control bits per destination.
                                bits = tuple(2*dot(u,t[m])+dot(v,t[m]) for m in dest)
                                rows.add((bits,act(raw,r & d)))
                    assert rows
                    def fits(shifts):
                        label = None
                        for bits,val in rows:
                            for m,z,f in zip(dest,bits,shifts):
                                if (z == 3) != ((z ^ f) == 3):
                                    val ^= raw[m]
                            if label is None:
                                label = val
                            elif val != label:
                                return False
                        return True
                    fits_list = [s for s in itertools.product((1,2,3),repeat=size) if fits(s)]
                    if fits_list:
                        branches.append(dict(source=k,dest=dest,flips=fits_list))
            return branches
        def run(T, S, first, trace):
            def mod(x):
                for h in T:
                    x = min(x, x ^ h)
                return x
            # Hypothesize k is latest in the good suffix to affect a visible gate,
            # or (when k is bad) the last exceptional gate with no such later edge.
            def candidate(k):
                others = [m for m in ok if m != k and out[m]]
                def solve(extra, col0, L):
                    rows = pts(k, tuple(sorted(S | extra)))
                    if any(not x and mod(y) for x, y in rows):
                        return None
                    def mapv(w):
                        v = 0
                        while w:
                            n = (w & -w).bit_length() - 1
                            w &= w - 1
                            v ^= vec(rows, t[n >> 1] << (12 * (n & 1))) * out[n >> 1]
                        return v
                    rhs = sum(mod(y) << (12 * f) for f, (_, y) in enumerate(rows)) ^ mapv(col0)
                    b = {}
                    N = []
                    for col in L:
                        v = mapv(col)
                        while v:
                            l = v.bit_length()
                            if l not in b:
                                b[l] = v, col
                                break
                            a0, w = b[l]
                            v ^= a0
                            col ^= w
                        else:
                            N.append(col)
                    while rhs:
                        l = rhs.bit_length()
                        if l not in b:
                            return None
                        a0, w = b[l]
                        rhs ^= a0
                        col0 ^= w
                    return col0, N
                while True:
                    x = solve(set(), 0, [1 << (2 * m + b) for m in others for b in (0, 1)])
                    if x is None:
                        return None
                    c0, L = x
                    def sup(c0, L):
                        for w in L:
                            c0 |= w
                        return {m for m in others if c0 >> (2 * m) & 3}
                    targets = sup(c0, L)
                    if k in bad:
                        return targets
                    # If k feeds m then m occurs later. Allow m's seed to fire while
                    # retaining every equation of the singleton system.
                    for m in targets - S:
                        y = solve({m}, c0, L)
                        if y is None or m not in sup(*y):
                            others.remove(m)
                            break
                    else:
                        return targets
            while True:
                trace.append(len(T))
                out = list(map(mod, raw))
                if any(not any(map(mod, g)) for g in groups):
                    return True
                if any(candidate(k) != None for k in bad):
                    return True
                choices = {}
                for k in ok:
                    if k in S:
                        continue
                    J = candidate(k)
                    if J:
                        choices[k] = J
                if not choices:
                    return False
                def grow(J):
                    B = list(T)
                    for m in J:
                        y = raw[m]
                        for h in B:
                            y = min(y, y ^ h)
                        if y:
                            B.append(y)
                            B.sort(reverse=True)
                    return tuple(B)
                if first:
                    branches = [b for k,J in choices.items() for b in joint(k,J,True)]
                    relaxed = [b for k,J in choices.items() for b in joint(k,J,False)]
                    assert branches
                    # Control: ignoring which destinations coexist leaves a live branch.
                    old_live = any(run(grow(J), {k,m}, False, [])
                                   for k,J in choices.items() for m in J)
                    assert old_live
                    def keys(L):
                        return {(b['source'], b['dest'], f) for b in L for f in b['flips']}
                    if layout=="2187" and i in (0,12,30):
                        controls.append([i,j,*ablate(choices,relaxed,run,grow)])
                    assert keys(branches) <= keys(relaxed)
                    for branch in branches + relaxed:
                        U = set(branch['dest'])
                        branch['ranks'] = []
                        assert not run(grow(U), {branch['source']} | U, False, branch['ranks'])
                    cases.append(dict(pair=[i,j],candidates={k:sorted(J) for k,J in choices.items()},
                                      old_live=old_live,branches=branches,relaxed=len(relaxed),
                                      extra_flips=sorted(keys(relaxed)-keys(branches))))
                    return False
                T=grow(set().union(*choices.values()))
        assert not run((), set(), True, [])
        print(layout,i,j,len(cases[-1]['branches']),sum(len(b['flips']) for b in cases[-1]['branches']),flush=True)
    assert len(cases)==9
    results[layout]=cases
record=dict(source=prior['source'],input_sha256=digests,basis_changes=maps,layouts=results)
for cases in results.values():
    assert sum(row['relaxed'] for row in cases)==117
    assert sum(len(row['branches']) for row in cases)==111
    assert sum(len(b['flips']) for row in cases for b in row['branches'])==171
record['controls_2187']=controls
assert json.loads(json.dumps(record))==json.loads((D/'joint-suffix.json').read_text())
print('Matched saved evidence for both layouts and all three controls.')
```
