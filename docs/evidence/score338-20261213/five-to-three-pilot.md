# Pilot for three independent XOR replacements

Created 14-12-2026-05-23-18, Asia/Qyzylorda. [Parent result](../../dqi-five-layer-14-12-2026-05-23-18.md) · [Raw output](five-to-three-pilot.json) · [Plan](../../../openspec/changes/screen-dqi-five-to-three/design.md)

The next family retains 37 original gates. From the 54 distinct unordered products of parities on x XOR y in alternatives.json, choose three distinct products without tying the five omissions to their original pair indices. All 24,804 triples have simultaneous zeros spanning each input axis. Hence any admissible affine output must vanish identically. The mixed products must cover every nonaxis row on which the 37 original seeds vanish.

Enumerate the original supports of weight at most five. Intersect the singleton coverage test before checking all 31 nonempty subsets of each five-omission choice. This yields **88,128 covers across 13,806 omission sets**. The order-three map preserved the entire pool and all orbits have size three. The two layouts have corresponding selection lists by the same checked transformations. This gives 29,376 representatives. A rank profile groups them by the three dimensions of the required singleton output spans when choosing each mixed gate as the last replacement. The full list has twelve profiles. Every mixed gate has its own private axis row, so its ordinary suffix must span those targets. The first representative of each profile is recorded for calibration.

The pilot also grants every compatible output direction at once. Start at the end with zero span. On inputs with only one active seed k, all earlier gates are off. If all target differences lie in the possible later span, adjoining one of the targets grants the direction of k. Repeat to a fixed point, allowing mutually incompatible orders. A missing class makes a stalled test inconclusive. For the 37 ordinary singletons the bank omits weight-six rows, which weakens the test.

- 120 choices stalled below dimension 12 with all singleton classes present, excluding them at any depth. Multiplication spans all 12 output dimensions and the affine part is forced zero.
- 546 stalled with a missing class. The remaining 87,462 reached rank 12. Both outcomes leave the candidate open.
- The full list stays in the plan for replay. No physical circuit or shift assignment follows from coverage.

The first JSON array contains the omission-set count, cover count, histogram (−1 means a missing class at a stall), classification digest and first examples. The second contains the representative count, canonical queue digest and sorted [rank profile, count, first example] records. Indices start at zero. The classification hash uses eight one-byte indices followed by rank plus one, ordered first by omission set then by triple. The queue hash includes just the eight indices of each lexicographic orbit minimum. An independent explicit span enumeration and the binary basis implementation below gave identical outputs.

Run from the repository root in Python with assertions enabled. Compare parsed JSON with the raw output.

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


t,out,P=terms(0)
C=[sum(dot(x,u)<<i for i,u in enumerate(t)) for x in range(4096)]
B=collections.defaultdict(list)
for x,u in enumerate(C[1:],1):
    for y in range(1,x+1):
        v=u&C[y]
        if v.bit_count()<=5:B[v].append((x,y))
def basis(rows):
    p={}
    for x in rows:
        while x and x.bit_length() in p:x^=p[x.bit_length()]
        if x:p[x.bit_length()]=x
    return list(p.values())
assert sha256((D/'joint-four-to-two.json').read_bytes()).hexdigest()=='cea1ca16a43a2d136e7fe3a82f03b1187f843b6a723cf2be91dbd857a8a678cd'
prior42=json.loads((D/'joint-four-to-two.json').read_text())
allcases=prior42['asymmetric']
cases=[(i,tuple(g),tuple(z),n) for i,(g,z,n,rank,status,r,tr,ex) in enumerate(allcases) if status!='excluded' and (ex or tr)[-1]!=0]
assert len(cases)==1938 and sum(x[-1] for x in cases)==8721

def pats(zz,r):
    a,b,c,d=zz
    return dot(a,r)*dot(b,r)+2*dot(c,r)*dot(d,r)

def tri(z):
    u,v=basis(r&4095 for r in z)
    return tuple(sorted(t.index(h) for h in (u,v,u^v)))
groups=collections.defaultdict(list)
for i,g,z,n in cases:groups[g,tri(z)].append((i,z,n))
assert len(groups)==323


@cache
def axrows(z):
    a=[[],[],[],[]]
    for x in range(4096):
        for v in (x,x<<12):a[pats(z,v)].append(v)
    assert rk(a[0])==20 and all(not transpose(z,v) for v in a[0])
    return [basis(v|1<<24 for v in r) for r in a]
def check(g,w,L):
    assert len(L)==6 and w==tuple(range(w[0],w[0]+3)) and set(g).isdisjoint(w)
    sub=[0]
    for j in g:sub+=[r|1<<j for r in sub]
    old={k:[(r,act(out,m)) for s in sub if (m:=s|((1<<k)&((1<<42)-1))) in B for a,b in B[m] for r in (a<<12|b,b<<12|a)] for k in w+(42,43)}
    d=basis(out[j] for j in g)
    ranks=[]
    for i,z,n in L:
        assert rk(z)==4 and all((u>>12) in [t[j] for j in w] for u in z)
        assert all((u&4095) in [t[j] for j in w] for u in z)
        tr=[]
        for k,R0 in old.items():
            q=(1<<k)>>42
            R=[(r|(1<<24),v) for r,v in R0 if pats(z,r)==q]
            if q:R.extend((r,0) for r in axrows(z)[q])
            a=[v for v in basis((transpose(z,r)<<13)|(((r>>24)&1)<<12)|v for r,v in R) if v<4096]
            assert len(a)==rk(a+d)==len(d)
            if q:
                h=[s for s in basis((x<<12)|y for x,y in R) if s<4096]
                assert len(h)==rk(h+d)==len(d),(i,k,h,d)
            tr.append(len(a))
        ranks.append(tr)
    return ranks

assert sha256((D/'asymmetric-affine.json').read_bytes()).hexdigest()=='894613bb36756036bbbde01c0f0e16d034d080918f221799f1abc9673525b146'
parent=json.loads((D/'asymmetric-affine.json').read_text())
selected={i for i,d in parent['remaining']}
jobs=[(g,w,L) for (g,w),L in groups.items() if L[0][0] in selected]
assert len(jobs)==71



assert len(P)==len(set((u,w) for i,j,u,v,w,z in P))==54
assert all(u==v and w==z for i,j,u,v,w,z in P)
MX=[sum((dot(u,r)&dot(w,r))<<r for r in range(4096)) for i,j,u,v,w,z in P]
# Given that q(x),q(y) depend on <=6 forms, a basis check on the image suffices
def zrank(q):
    forms=[h for j in q for h in P[j][2::2]]
    loc=basis(transpose(forms,1<<i) for i in range(12))
    span=[0]
    for v in loc:span+=[x^v for x in span]
    return 12-len(loc)+rk(x for x in span if not x&(x>>1)&21)
rows={m:sum(1<<r for r in {x^y for x,y in a}) for m,a in B.items() if m.bit_count()<=5}

@cache
def delta(q):
    return [i for i in range(42) if not rows[1<<i]&~q]
def sublist(g):
    v=[0]
    for k in g:v+=[m|1<<k for m in v]
    return v
def enumerate_covers():
    bins=collections.defaultdict(list)
    for q in itertools.combinations(range(54),3):
        assert zrank(q)==12
        M=MX[q[0]]|MX[q[1]]|MX[q[2]]
        good=delta(M)
        for g in itertools.combinations(good,5):
            sub=sublist(g)
            if any(rows.get(m,0)&~M for m in sub):continue
            bins[g].append(q)
    return bins

def saturation(F):
    H={}
    def red(x):
        while x and x.bit_length() in H:x^=H[x.bit_length()]
        return x
    while True:
        old=len(H)
        for A in F:
            if not A:continue
            z=red(A[0])
            if z and all(not red(x^A[0]) for x in A[1:]):
                H[z.bit_length()]=z
                if len(H)==12:return 12
        if old==len(H):return -1 if any(not A for A in F) else len(H)
def run_dict(bins):
    profile=collections.Counter()
    sample={}
    import hashlib
    dig=hashlib.sha256()
    for g in sorted(bins):
        sub=sublist(g)
        d={s:act(out,s) for s in sub}
        R=[[(rows[v],out[k]^d[s]) for s in sub if (v:=(s|1<<k)) in rows] for k in range(42) if k not in g]
        for q in bins[g]:
            a,b,c=[MX[i] for i in q]
            keep=~(a|b|c)
            F=[[v for m,v in r if m&keep] for r in R]
            for x in (a&~(b|c),b&~(a|c),c&~(a|b)):
                F.append(([0] if x else [])+[d[s] for s in sub if rows.get(s,0)&x])
            assert len(F)==40
            z=saturation(F)
            profile[z]+=1
            dig.update(bytes(g+q+(z+1,)))
            if z not in sample:sample[z]=[g,q]
    return [len(bins),sum(profile.values()),dict(profile),dig.hexdigest(),sample]
perm=[t.index(transpose(maps[0]['H'],r)) for r in t]
keys=[tuple(sorted((u,w))) for i,j,u,v,w,z in P]
def pk(M):return [tuple(sorted(transpose(M,h) for h in pair)) for pair in keys]
pi=[keys.index(k) for k in pk(maps[0]['H'])]
assert sorted(pi)==list(range(54))
t2,o2,P2=terms(3)
keys2=[tuple(sorted(transpose(maps[1]['H'],h) for h in (u,w))) for i,j,u,v,w,z in P2 if u==v and w==z]
assert sorted(keys2)==sorted(keys)
def rotate(g,q):
    return tuple(sorted(perm[i] for i in g)),tuple(sorted(pi[i] for i in q))
bins=enumerate_covers()
pool={(g,q) for g in bins for q in bins[g]}
assert all(rotate(g,q) in pool for g,q in pool)
seen=collections.Counter()
import hashlib
dig=hashlib.sha256()
count=0
examples={}
for g,q in sorted(pool):
    if (g,q)!=min((g,q),rotate(g,q),rotate(*rotate(g,q))):continue
    count+=1
    assert rotate(*rotate(*rotate(g,q)))==(g,q) and rotate(g,q)!=(g,q)
    dig.update(bytes(g+q))
    a,b,c0=[MX[i] for i in q]
    demands=[]
    for M in (a&~(b|c0),b&~(a|c0),c0&~(a|b)):
        assert M
        demands.append(rk(act(out,s) for s in sublist(g) if rows.get(s,0)&M))
    val=tuple(sorted(demands))
    seen[val]+=1
    examples.setdefault(val,[g,q])
print(json.dumps([run_dict(bins),[count,dig.hexdigest(),[[k,seen[k],examples[k]] for k in sorted(seen)]]]))

```
