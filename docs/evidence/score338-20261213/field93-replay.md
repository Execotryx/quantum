# Reproducing the 9+3 and nonlinear depth tests

Created 14-12-2026-02-58-14, Asia/Qyzylorda. [Analysis](../../dqi-93-multilayer-14-12-2026-02-58-14.md) · [Expected data](field93.json)

Run the two blocks independently with assertions enabled at the root of the research worktree. These are portable, standard-library calculations with no cloud or native backend dependencies. The replay here ran on Windows Python 3.14.7. The first block reconstructs all virtual spaces, checks the rebase and tests the 24-bit seed sets. The second block enumerates both short layouts and runs the projection and branch tests. The calculations consume the stored templates, not the full verifier. See the [prior proof replay](field24-review-replay.md) for the cross-ratio certificates.

The shortened rows list span dimension, covered positions, number of tight words and multiplicity. Each virtual group records four selector rows indexed by the first original block. Local replacement masks pack the two 24-bit input forms low then high. The short-layout lists index the two entries in the original pairs array, starting from zero. The through_three count records the size of the family already excluded at depth three. The other lists hold cases left open at arbitrary depth after each new filter.

## 24-bit geometry and order constraints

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

def rankmatrix(x):
    return rk((x >> i * 4 & 15 for i in range(4)))
mat = [outer(x, x, 4) for x in a[:9]]
vm = [reduce(xor, [x for i, x in enumerate(mat) if mask >> i & 1], 0) for mask in range(512)]
rmat = list(map(rankmatrix, vm))
assert rmat.count(0) == 1
full = [sum(((v & t).bit_count() % 2 << k for k, v in enumerate(c[:9]))) for t in range(16)]
assert all((rmat[x] == 4 for x in full[1:]))


def ker(rows):
    piv={}
    for i,x in enumerate(rows):
        e=1<<i
        while x and x.bit_length() in piv:
            y,f=piv[x.bit_length()]
            e ^= f
            x ^= y
        if x:piv[x.bit_length()]=(x,e)
        else:yield e
def span(rows):
    s=[0]
    for x in rows:s.extend([x^y for y in s])
    return s

from itertools import combinations_with_replacement as cwr
def check9():
    stats=Counter()
    for tail in cwr(range(1,16),5):
        labels=(1,2,4,8)+tail
        words=[sum(((t&v).bit_count()%2)<<j for j,v in enumerate(labels)) for t in range(1,16)]
        if min(x.bit_count() for x in words)<4:continue
        tight=[w for w in words if w.bit_count()==4]
        parts=[]
        for x in tight:
            for y in parts.copy():
                if y&x:x|=y;parts.remove(y)
            parts.append(x)
        assert len(parts)==1
        stats[rk(tight),parts[0].bit_count(),len(tight)]+=1
    return sorted([*k,v] for k,v in stats.items())
print('short',check9())
V=sum(forms,[])
G=list(ker(V))
assert len(G)==20
W=[[sum(((v>>i)&1)<<j for j,v in enumerate(G)) for i in range(4*k,4*k+4)] for k in range(11)]
pairs=list(cwr(range(4),2))
R=list(ker([outer(v[i],v[j],20)^(outer(v[j],v[i],20) if i!=j else 0) for v in W for i,j in pairs]))
def invword(x):
    m=[0]*4
    for k,(i,j) in enumerate(pairs):
        if x>>k&1:
            m[i]|=1<<j
            m[j]|=1<<i
    if rk(m)<4:return None
    return sum(v<<4*j for j,v in enumerate(inverse(m)))
invwords=[invword(t) for t in range(1024)]
def compose(f,m):
    return reduce(xor,[outer(f[i],f[j]) for i in range(4) for j in range(4) if m>>4*i+j&1],0)
def spa(m):
    v=sorted(span(list(basis([m>>24*i&16777215 for i in range(24)]).values())))
    assert len(v)==16
    return tuple(v)
allspaces=defaultdict(list)
for w in span(R):
    blocks=[invwords[w>>10*i&1023] for i in range(11)]
    if None in blocks:continue
    assert all(vm.index(b) in full for b in blocks)
    matrix=reduce(xor,[compose(f,b) for f,b in zip(forms,blocks)])
    allspaces[spa(matrix)].append([full.index(vm.index(b)) for b in blocks])
assert len(R)==8 and len(allspaces)==6
assert all(sorted(col)==list(range(1,16)) for group in allspaces.values() for col in zip(*group))
L=[list(basis(v).values()) for v in allspaces]
assert all(rk(sum(group,[]))==24 for group in combinations(forms+L,6))
print('virtual',len(R),len(allspaces),[len(g) for g in allspaces.values()])
oldC=[[c[9*i+j] for j in (0,1,3,4)] for i in range(11)]
assert all(transform(oldC[i],c[j])==c[9*i+j] for i in range(11) for j in range(9))
def mul(x,y):
    r=0
    while y:
        if y&1:r^=x
        x=x<<1^(19 if x&8 else 0)
        y>>=1
    return r
def gf16(mats):
    def product(x,y):
        return sum(((outer(x,y)&m).bit_count()%2)<<j for j,m in enumerate(mats))
    lr=[product(i,1) for i in range(16)]
    def star(x,y):return product(lr.index(x),lr.index(y))
    def fieldmap(g):
        powers=[product(1,1)]
        for i in range(3):powers.append(star(powers[-1],g))
        return [transform(powers,t) for t in range(16)]
    def matches(m):
        return len(set(m))==16 and all(star(m[x],m[y])==m[mul(x,y)] for x in range(16) for y in range(16))
    assert sum(matches(fieldmap(g)) for g in range(16))==4
checks=0
virtual=[]
for group in allspaces.values():
    rows=[next(s for s in group if s[0]==1<<j) for j in range(4)]
    virtual.append(rows)
    assert sorted(group)==sorted([[transform(col,x) for col in zip(*rows)] for x in range(1,16)])
    mats=[reduce(xor,[compose(f,vm[full[t]]) for f,t in zip(forms,s)]) for s in rows]
    gf16(mats)
    for A in range(11):
        R0=[next(s for s in group if s[A]==1<<j) for j in range(4)]
        C=[list(v) for v in oldC]
        for i in range(11):
            if i==A:continue
            for j in range(4):
                C[i][j]^=transform(oldC[A],sum(((s[i]>>j)&1)<<k for k,s in enumerate(R0)))
        for sel in combinations(C,6):
            assert rk(sum(sel,[]))==24
            checks+=1
print('rebase',checks)

from itertools import product
def section(iset):
    eqs=[u for i in iset for u in forms[i]]
    v=list(ker([sum(((x>>i)&1)<<j for j,x in enumerate(eqs)) for i in range(24)]))
    assert len(v)==4
    return span(v)[1:]
def code(x,A):
    return sum(((x&y).bit_count()&1)<<i for i,y in enumerate(A))
sites=range(11)
sec={I:section(I) for I in combinations(sites,5)}
S=[[] for _ in range(99)]
for j in sites:
    local=a[9*j:9*j+9]
    for I,X in sec.items():
        if j in I:continue
        Y=sec[tuple(sorted(set(sites)-{j}-set(I)))]
        dx={code(x,local):x for x in X}
        dy={code(y,local):y for y in Y}
        for u,x in dx.items():
            for v,y in dy.items():
                h=u&v
                if h.bit_count()==1:S[9*j+h.bit_length()-1].append(x|(y<<24))
print(Counter((len(t),rk([x&0xffffff for x in t]),rk(t),rk([x|(1<<48) for x in t])) for t in S))


def orth(rows,n):
    return list(ker([sum(((v>>i)&1)<<j for j,v in enumerate(rows)) for i in range(n)]))
def equations(t):
    z=t[0]
    return {h for h in span(orth(list(basis([x^z for x in t]).values()),48)) if (z&h).bit_count()%2}
E=list(map(equations,S))
pairs={(i,j):sorted(E[i]&E[j]) for i,j in combinations(range(99),2)}
print(Counter(map(len,pairs.values())))
print(Counter((i//9==j//9,len(v)) for (i,j),v in pairs.items()))



def localseeds(u,v):
    return code(u,a[:9])&code(v,a[:9])
xy=[x|(y<<24) for x in range(1,16) for y in range(1,16)]
def fires(s,z):
    return ((s&z).bit_count()&1)==1
good={}
for (i,j),eq in pairs.items():
    if j>=9 or len(eq)<2:continue
    test=[s for s in xy if not (localseeds(s&15,s>>24)&~((1<<i)|(1<<j)))]
    good[i,j]=[m for m in eq if all(fires(s,m) for s in test)]
print(Counter(map(len,good.values())),list(good.items())[:3])


def residual(samples):
    piv={}
    errors=[]
    for row,value in samples:
        row|=1<<48
        while row and row.bit_length() in piv:
            s,v=piv[row.bit_length()]
            row^=s;value^=v
        if row:piv[row.bit_length()]=row,value
        else:errors.append(value)
    return rk(errors)
ids=(0,1,3,4)
def embed(g,x):
    return transform(forms[g],x&15)|(transform(forms[g],x>>24)<<24)
def mulfield(x,y):
    return transform(c[:9],localseeds(x,y))
assert all(len(v)==2 and all(x&0xffffff==x>>24 for x in v) for v in good.values())
survive={}
for (i,j),eq in pairs.items():
    if len(eq)<2:continue
    g=i//9
    assert g==j//9
    u,v=good[i%9,j%9]
    loc=[embed(g,x) for x in [u,v]]
    assert set(loc)<=set(eq)
    assert {embed(g,x) for x in pairs[i%9,j%9]}==set(eq)
    survive[i,j]=loc
def measure(i,j,eq):
    bits=(1<<i)|(1<<j)
    obs=defaultdict(list)
    for x,y in product(range(16),repeat=2):
        s=x|(y<<24)
        h=localseeds(x,y)
        m=all(fires(s,z) for z in eq)
        z=(h&~bits)|(int(m)<<9)
        if z.bit_count()<=1:obs[z].append((s,mulfield(x,y)))
    assert {v for s,v in obs[0]}=={0}
    assert rk([s for s,v in obs[0]])==8
    return residual(obs[512]),sum(len(set(v for s,v in rows))>1 for rows in obs.values())
print('singleton mixed',Counter(measure(i,j,eq) for (i,j),eq in good.items()))
tri=[(i,j,k) for i,j,k in combinations(range(9),3) if (i,j) in good and (i,k) in good and (j,k) in good]
same=[t for t in tri if len({tuple(good[p]) for p in combinations(t,2)})==1]
print('triangles per block',len(tri),len(same))



def diffbasis(t):
    return list(basis([x^t[0] for x in t]).values())
def directed(k,rows,allow):
    data=diffbasis(rows)
    def vec(v):
        return sum(((r&v).bit_count()%2)<<(24*i) for i,r in enumerate(data))
    lab=[(i,z) for i in allow if i!=k for z in [a[i],a[i]<<24]]
    rows0=[vec(z)*c[i] for i,z in lab]
    ker0=list(ker(rows0))
    return (len(data),len(ker0),tuple(sorted({i//9 for j,(i,z) in enumerate(lab) if any(w>>j&1 for w in ker0)})))
def single(k,eq):
    return [z for z in S[k] if not all(fires(z,m) for m in eq)]

def suffix(k):
    lab=[(i,z) for i in range(9) if i!=k for z in [a[i],a[i]<<24]]
    def checkpts(weights):
        return [s for s in xy if localseeds(s&15,s>>24) in weights]
    rows=checkpts([1<<k])
    links=[]
    for m in range(9):
        if m==k:continue
        r=rows+checkpts([1<<k|1<<m])
        def vec(v):
            return sum((((s^r[0])&v).bit_count()%2)<<(4*i) for i,s in enumerate(r))
        kv=list(ker([vec(z)*c[i] for i,z in lab]))
        if any(b>>j&1 for b in kv for j,(i,z) in enumerate(lab) if i==m):links.append((m,len(r)))
    return links
print([suffix(i) for i in range(9)])
def build(g):
    for I,X in sec.items():
        if g in I:continue
        Y=sec[tuple(sorted(set(sites)-{g}-set(I)))]
        yield ({code(x,forms[g]):x for x in [0]+X},{code(y,forms[g]):y for y in [0]+Y})
def solve(rows,allow):
    base,v0=rows[0]
    B=list(basis([(s^base)|((v^v0)<<48) for s,v in rows[1:]]).values())
    def vec(f):
        return sum(((s&f).bit_count()%2)<<(24*r) for r,s in enumerate(B))
    co=[vec(f)*c[i] for i in allow for f in (a[i],a[i]<<24)]
    rhs=sum((s>>48)<<(24*r) for r,s in enumerate(B))
    return rk(co)==rk(co+[rhs])
def options(i,j,eq):
    bits=(1<<i)|(1<<j)
    obs=defaultdict(list)
    for x,y in product(range(16),repeat=2):
        s=x|(y<<24)
        h=localseeds(x,y)
        m=all(fires(s,z) for z in eq)
        z=(h&~bits)|(int(m)<<9)
        if z.bit_count()==1:obs[z.bit_length()-1].append((x,y,mulfield(x,y)))
    return obs
def check(g,interval):
    part=list(build(g))
    local=[c[9*g+i] for i in ids]
    cnt=Counter()
    for (i,j),eq in good.items():
        ob=options(i,j,eq)
        ok,=[n for n,vals in ob.items() if len({t for x,y,t in vals})==1]
        k=9*g+ok
        allow=[k]+[m for m in range(99) if m//9!=g]
        mixed=survive[9*g+i,9*g+j]
        cnt[directed(k,single(k,mixed),allow)]+=1
        for z,obs in ob.items():
            if z==ok: continue
            rows=[(X[x]|(Y[y]<<24),transform(local,v)) for X,Y in part[:interval] for x,y,v in obs]
            cnt['fits' if solve(rows,allow) else 'blocked']+=1
    return cnt

assert all(not suffix(i) for i in range(9))
for k in range(99):
    d,n,blocks=directed(k,S[k],list(range(99)))
    assert d==43 and blocks==(k//9,)
def reaches(data,eq):
    piv={}
    base=None
    for s in data:
        if fires(s,eq[0]) and fires(s,eq[1]):continue
        if base is None:base=s
        v=s^base
        while v and v.bit_length() in piv:v^=piv[v.bit_length()]
        if v:
            piv[v.bit_length()]=v
            if len(piv)==43:return True
    return False
stats24=[]
for g in sites:
    test24=check(g,12)
    assert test24==Counter({'blocked':126,(41,0,()):18}),test24
    parts=list(build(g))
    coverage=0
    for (i,j),eq in survive.items():
        if i//9==g:continue
        for k in range(9):assert reaches(S[9*g+k],eq)
        for s in xy:
            x=s&15
            y=s>>24
            if localseeds(x,y).bit_count()!=2:continue
            assert any(not all(fires(X[x]|(Y[y]<<24),f) for f in eq) for X,Y in parts)
            coverage+=1
    stats24.append(coverage)
print('verified external doubles',stats24)

assert all(len(t)==1008 and rk(t)==44 and rk([s&0xffffff for s in t])==rk([s>>24 for s in t])==24 for t in S)
assert not same and len(tri)==6 and len(survive)==198
assert all(len(z)==2 and measure(i,j,z)==(2,7) for (i,j),z in good.items())
assert all(coverage==12960 for coverage in stats24)
assert len(set(c))==99
names=['field24-challenge.json','field24-review.json','field24-83.json','alternatives.json','budget.json','../dqi-product-audit-20261212/constraints.json']
info={'input_sha256':{n:sha256((D/n).read_bytes()).hexdigest() for n in names},
      'source':'18022bacaf30d57aa5cb805cd36be23fbba6c1a8',
      'one_layer':dict(raw_93=11*10*comb(9,3),rank_two=11*10*sum(rk(l)==2 for l in combinations(c[:9],3)),shortened=check9(),virtual_groups=virtual,six_space=comb(17,6),output_checks=checks),
      'multilayer_24':dict(isolating_inputs=sum(map(len,S)),initial_intersections=dict(Counter(map(len,pairs.values()))),surviving_local_forms=[[i,j,*v] for (i,j),v in good.items()],incompatible_triangles=len(tri)*11,external_double_checks=stats24,blocked_last_exceptional=len(survive)*7,unresolved=0)}
print(json.dumps(info))
expected=json.loads((D/'field93.json').read_text())
assert json.loads(json.dumps(info))=={k:expected[k] for k in info}
```

## 12-bit suffix and edge constraints

```python
from functools import cache
import json, itertools, collections
a = json.load(open("docs/evidence/score338-20261213/alternatives.json"))
c = json.load(open("docs/evidence/dqi-product-audit-20261212/constraints.json"))

def rk(rows):
    B = {}
    for row in rows:
        while row:
            l = row.bit_length()
            if l not in B:
                B[l] = row
                break
            row ^= B[l]
    return len(B)

results={}
for idx in [0, 3]:
    pending=[]
    after_branch=[]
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
    stats = collections.Counter()
    for (i, p), (j, q) in itertools.combinations(enumerate(pairs), 2):
        d = sum(1 << m for m in set(p[:2] + q[:2]))
        if d.bit_count() != 4:
            continue
        mix = (1 << i) | (1 << j)
        subset = [0]
        for m in p[:2] + q[:2]:
            subset += [r | (1 << m) for r in subset]
        def success(r):
            return any(not h & mix for h, _, _ in bank.get(r, []))
        if any(success(r) for r in subset):
            continue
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
        stats[len(ok), len(bad), len(uns)] += 1
        if sum(stats.values()) == 1:
            print(p, q, ok, bad, uns)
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
            stats["mixed" if kind != mix else "both", rk(residual[start:])] += 1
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
        def run(T, S, depth):
            global total
            total += 1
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
                # Branch once on a source and one of its actual destinations. Both
                # must occur later than any next source with a visible destination.
                if depth:
                    return any(run(grow(J), S | {k, m}, depth - 1) for k, J in choices.items() for m in J)
                T = grow(set().union(*choices.values()))
        total = 0
        passed = run((), set(), 0)
        stats["closure_unresolved"] += int(passed)
        if passed:
            pending.append([i,j])
            passed = run((), set(), 1)
            if passed:after_branch.append([i,j])
            print("branch", idx, i, j, passed, total, flush=True)
        stats["unresolved"] += int(passed)
    print(stats)
    assert stats[26, 12, 0] == 972
    assert stats["closure_unresolved"] == 27
    assert stats["unresolved"] == 9
    results[str(c[idx]["calls"])]=dict(through_three=972, after_closure=pending, after_branch=after_branch)
print(json.dumps(results))
assert results == json.load(open("docs/evidence/score338-20261213/field93.json"))["multilayer_12"]
```
