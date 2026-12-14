# Replay the eleven-product and repeated-pair challenges

Created 14-12-2026-02-14-30, Asia/Qyzylorda. [Findings](../../dqi-83-reuse-14-12-2026-02-14-30.md) · [Expected data](field24-83.json)

Run each block separately from the worktree root at 18022bac with this evidence directory present. Use Python 3.13 with assertions enabled. The first block needs only the standard library and evidence. The other two require the original stage files, pairs.json and snapshots.bin under ~/bridge-followup-1212. Use the existing frozen environment with the worktree, src and tools on PYTHONPATH. The last block instruments the pinned trace function in memory. A different source version may have different insertion points.

The results use zero-based pair IDs from [the prior replay](field24-review.json). In the trace, variant 0 is the control, variants 1 through 34 substitute the corresponding pair and variant 35 substitutes all. Each mask contains eight successive groups of eight fixture bits, least significant first. Differences give raw and contracted mismatches. Changed and phase compare with the unmodified trace, wrong compares terminal values with the incoming state, and bad records a reset on a nonzero wire. Prices list scores for zero through three errors. Margin rows list available dimensions, maximum gross credit and credit after paying one AND per dimension.

## Algebra, short relations and score ceilings

```python
from itertools import combinations_with_replacement,combinations
from collections import Counter,defaultdict
def basis(rows):
    piv={}
    for x in rows:
        while x:
            if x.bit_length() not in piv:
                piv[x.bit_length()]=x
                break
            x^=piv[x.bit_length()]
    return list(piv.values())
def rank(rows):return len(basis(rows))
def span(rows):
    v=[0]
    for w in basis(rows):v+=[x^w for x in v]
    return frozenset(v)
def union(rows):
    r=0
    for x in rows:r|=x
    return r
def words(cols):
    ys=defaultdict(list)
    two=[]
    three=[]
    for k,c in enumerate(cols):
        for i in ys[c]:two.append((1<<k)|(1<<i))
        for j in range(k):
            for i in ys[c^cols[j]]:
                if i<j:three.append((1<<i)|(1<<j)|(1<<k))
        ys[c].append(k)
    return two,three

from pathlib import Path
import math
import json
D=Path('docs/evidence/score338-20261213')
prior=json.loads((D/'field24-challenge.json').read_text())
C=prior['site_template'][2]
counts=[sum(rank(s)==2 for s in combinations(C[i:i+9],3)) for i in range(0,99,9)]
assert counts==[6]*11
n23=11*9*10*counts[0]
def trial():
    out={}
    for n in (9,10):
        counts=Counter()
        hist=Counter()
        k=n-6
        for tail in combinations_with_replacement(range(1,1<<k),6):
            cols=tuple(1<<i for i in range(k))+tail
            two,three=words(cols)
            counts['total']+=1
            if len(two)+len(three)<=5:
                hist[(len(two),len(three))]+=1
            if union(two).bit_count()>n-8:continue
            counts['enough_A']+=1
            if len(three)>4:continue
            counts['survive']+=1
        out[n]=dict(counts=counts,short=[[x,y,z] for (x,y),z in hist.items()])
    return out
allcodes=trial()
print(allcodes)
assert all(not a['counts']['survive'] for a in allcodes.values())
assert max(len(words(cols)[1]) for cols in combinations(range(1,16),5))==2
profile=[0]*25
for rs in combinations_with_replacement(range(5),11):
    k=sum(rs[-6:])
    profile[k]=max(profile[k],sum([0,1,3,5,9][r] for r in rs))
def dp(k,cap):
    a=[0]*(k+1)
    for _ in range(6):
        a=[max(a[m-i]+profile[i] for i in range(min(m,cap)+1)) for m in range(k+1)]
    return a[k]
def ceil_net(k):
    # For a fixed largest rank m, every other site has rank at most k-m by pairwise independence.
    # Bound all windows after truncating the single maximum to zero.
    vals=[]
    for m in range(min(24,k)+1):
        rest=min(m,k-m)
        gross=profile[m]+(34*dp(k,rest))//6
        vals.append(min(gross,34*dp(k,m)//6,profile[m]+33*profile[rest]))
    return max(vals)
b=json.loads((D/'budget.json').read_text())
def scores(width,n):
    def one(r,e):
        C=r['verified']['costs']
        return (math.prod(b['base'].values())/(width**2*(b['source_mean']-n)*b['penalties'][e]*C['invsqrt']*C['dfthcsos']))**(1/3)
    return [min(one(r,e) for r in b['roles'].values()) for e in range(4)]
budget=[(k,ceil_net(k),ceil_net(k)-k) for k in range(33)]
print(budget)
prices=[(q,n,scores(q,n)) for q,n in [(900,0),(900,6990),(900,6990+792),(900,792),(900,6990+3366-635),(900,3495+3366-635),(905,6990+3366),(905,3366)]]
print(prices)
algebra=dict(rank_two_choices=n23,counts=allcodes,profile=profile,margins=budget,prices=prices)

from itertools import product,combinations_with_replacement
from collections import Counter
def classify():
    groups=Counter()
    checks=[]
    for cols in combinations_with_replacement(range(1,8),9):
        u=sum(cols.count(c)==1 for c in set(cols))
        if u<4:continue
        t,q=words(cols)
        # Connected components of binary column matroid via fundamental circuits
        piv={};cl=[1<<i for i in range(len(t)+len(q))]
        for i,x in enumerate(t+q):
            y=1<<i
            while x and x.bit_length() in piv:
                v,w=piv[x.bit_length()]
                x^=v;y^=w
            if x:piv[x.bit_length()]=x,y
            else:
                z=union(m for m in cl if m&y)
                cl=[m for m in cl if not m&y]+[z]
        mx=max(rank([w for i,w in enumerate(t+q) if m>>i&1]) for m in cl)
        assert mx>=5
        groups[len(set(cols)),mx]+=1
    return groups
matroid=classify()
print('connectivity',matroid)
out_profile={}
for n in range(1,10):
    profiles=set()
    for labels in combinations(C[:9],n):
        if not labels: continue
        words0={sum(((v&t).bit_count()%2)<<k for k,v in enumerate(labels)) for t in range(16)}
        profiles.add((rank(labels),sum(v.bit_count()==1 for v in words0)))
    out_profile[n]=sorted(profiles)
def parts(n,m=9):
    if n==0:yield ();return
    for i in range(min(n,m),0,-1):
        for p in parts(n-i,i):yield (i,)+p
families=defaultdict(set)
for part in parts(11):
    if len(part)<2:continue
    for prof in product(*(out_profile[i] for i in part)):
        r=sum(x for x,y in prof)
        e=sum(y for x,y in prof)
        if len(part)>=7:
            if r>8:
                h=r-8
                if sum(2**h-2**max(h-x,0) for x,y in prof)<7*(2**h-1):continue
            assert len(part)==7 and r==9 and part in [(5,1,1,1,1,1,1),(3,3,1,1,1,1,1)]
            families['cross'].add(part);continue
        if r>=9 or sum(k>x for k,(x,y) in zip(part,prof))<=1:continue
        if r==6:assert part==(8,3)
        elif r==7:assert e<=1 and max(x-y for x,y in prof)<=4
        else:assert r==8 and e<=3 and sum(x-y>=2 for x,y in prof)>=2
        families[str(r)].add(part)
print(families)
algebra.update(other_families={k:sorted(v) for k,v in families.items()},connectivity=[[a,b,v] for (a,b),v in sorted(matroid.items())],local_profiles=out_profile)
assert all(rank(C[i:i+9])==4 for i in range(0,99,9))
def profiles(block):
    full={sum(((v>>j)&1)<<i for i,v in enumerate(block)) for j in range(24)}
    return sorted(span(full))
assert all(profiles(C[i:i+9])==profiles(C[:9]) for i in range(0,99,9))
assert len(profiles(C[:9]))==16
assert rank([v&15 for v in C[:9]])==4
assert json.loads(json.dumps(algebra))==json.loads((D/'field24-83.json').read_text())['algebra']
```

## Shared cuts, native replay and rank tests

```python
from tempfile import TemporaryDirectory
_session=TemporaryDirectory()
from pathlib import Path
scratch=Path(_session.name)
from collections import Counter,defaultdict
from pathlib import Path
import json,itertools,hashlib
root=Path.home()/'bridge-followup-1212'
ev=Path('docs/evidence/score338-20261213')
prior=json.loads((ev/'field24-challenge.json').read_text())
layers=json.loads((root/'pairs.json').read_text())['layers']
sites=[(f,l,h) for f,l,h,n,m in json.loads(Path('docs/evidence/dqi-product-audit-20261212/sites.json').read_text()) if m==['0x194461d']]
one=(1<<1536)-1
def basis(seq):
    piv={}
    for v in seq:
        while v:
            if v.bit_length() not in piv:
                piv[v.bit_length()]=v
                break
            v^=piv[v.bit_length()]
    return list(piv.values())
def rk(seq):return len(basis(seq))
S=open(root/'snapshots.bin','rb')
assert hashlib.file_digest(S,'sha256').hexdigest()==prior['native_review']['snapshot']
def snapshot(i):
    S.seek(i*900*192)
    return [int.from_bytes(S.read(192),'little') for _ in range(900)]
ref=json.loads((ev/'field24-review.json').read_text())
pairs=ref['physical']['pairs']
by={s:[i for i,(f,l,h,*_) in enumerate(layers) if f==s[0] and l<=s[1] and h>=s[2]][0] for p in pairs for s in map(tuple,p)}
pairlayers=[(by[tuple(a)],by[tuple(b)]) for a,b in pairs]
print(pairlayers,flush=True)
lo=max(a for a,b in pairlayers)*2+1
hi=min(b for a,b in pairlayers)*2
print('common',lo,hi,flush=True)
ranks={i:rk([one]+snapshot(i))-1 for i in range(lo,hi+1)}
print('common ranks',sorted([(r,i) for i,r in ranks.items() if lo<=i<=hi],reverse=True)[:20])
best=[]
(scratch/'dqi-dec14-cuts.json').write_text(json.dumps(dict(layers=pairlayers,common=[lo,hi],peaks=best,ranks=ranks)))

sites=[tuple(t) for pair in pairs for t in pair]

collect={}
deficient=[]
wires=0
for f in range(6):
    with open(root/('stage-%02d.kmx'%(3+2*f)),'rb') as src:
        line=0
        for z,(fid,start,end,*_) in enumerate(layers):
            if fid!=f:continue
            group=[t for t in sites if t[0]==f and t[1]>=start and t[2]<=end]
            if not group:continue
            assert line<start
            for _ in itertools.islice(src,start-line-1):pass
            q=snapshot(2*z)
            before=q.copy()
            log={}
            for pos,s in enumerate(itertools.islice(src,end-start+1),start):
                op,*qs=s.split()
                w=[int(t[1:]) for t in qs]
                if op==b'X':q[w[0]]^=one
                elif op==b'CX':q[w[1]]^=q[w[0]]
                elif op==b'SWAP':
                    u,v=w;q[u],q[v]=q[v],q[u]
                else:
                    assert op==b'CCX'
                    x,y=q[w[0]],q[w[1]]
                    log[pos]=(x,y,x&y)
                    q[w[2]]^=x&y
            assert q==snapshot(2*z+1)
            line=end
            wires+=1
            for t in group:
                X,Y,P=map(list,zip(*(val for k,val in log.items() if t[1]<=k<=t[2])))
                assert len(P)==99 and rk(before+[one]+P)==rk(before+[one])+99
                assert len(set(P))==99
                collect[t]=(X,Y,P)

assert len(collect)==68
for l,r in pairs:assert set(collect[tuple(l)][2])==set(collect[tuple(r)][2])
(scratch/'dqi-dec14-repeats.json').write_text(json.dumps([collect[tuple(t)] for t in sites]))
print('68 compiled')

from operator import xor
from functools import reduce
from itertools import combinations
raw=json.loads((scratch/'dqi-dec14-repeats.json').read_text())
assert all(a==b for a,b in zip(raw[::2],raw[1::2]))
cut=json.loads((scratch/'dqi-dec14-cuts.json').read_text())
lo,hi=cut['common']
peaks=[int(i) for i,v in cut['ranks'].items() if lo<=int(i)<=hi and v==900]
C=prior['site_template'][2]
def banks(P):
    return [reduce(xor,(x for x,v in zip(P,C) if v>>i&1),0) for i in range(24)]
def residualizer(rows):
    p={x.bit_length()-1:x for x in basis(rows)}
    res=[]
    for i in range(1536):
        x=p.get(i,0)
        val=1<<i if not x else 0
        x^=(bool(x)<<i)
        while x:
            j=x.bit_length()-1
            val^=res[j]
            x^=1<<j
        res.append(val)
    tables=[]
    for i in range(0,len(res),8):
        t=[0]
        for col in res[i:i+8]:t=t+[x^col for x in t]
        tables.append(t)
    def red(x):
        return reduce(xor,(t[b] for t,b in zip(tables,x.to_bytes(192,'little'))))
    assert not any(map(red,rows))
    return red
peak_rows=[]
for ix in peaks:
    rows=snapshot(ix)
    proj=residualizer([one]+rows)
    P=[[proj(a) for a in terms] for x,y,terms in raw[1::2]]
    Z=[banks(t) for t in P]
    X=[[proj(a) for a in x] for x,y,terms in raw[1::2]]
    Y=[[proj(a) for a in y] for x,y,terms in raw[1::2]]
    summary=dict(ix=ix,raw_ranks=Counter(map(rk,P)),bank_ranks=Counter(map(rk,Z)),all_banks=rk(itertools.chain.from_iterable(Z)),inputs=Counter(rk(x+y) for x,y in zip(X,Y)))
    if ix==825:
        tgt=set(itertools.chain.from_iterable(P+Z))
        hits=[(i,j) for i,j in combinations(range(len(rows)),2) if proj(rows[i]&rows[j]) in tgt]
        summary['direct']=hits[:10]
        summary['hit_count']=len(hits)
        print('hits',summary['hit_count'])
    peak_rows.append(summary)
    print(ix,summary['raw_ranks'],summary['bank_ranks'],summary['all_banks'],summary['inputs'])
(scratch/'dqi-dec14-peaks.json').write_text(json.dumps(peak_rows))
ix=825
rows=snapshot(ix)
proj=residualizer([one]+rows)
P=[[proj(a) for a in terms] for x,y,terms in raw[1::2]]
Z=[banks(t) for t in P]
def groupsizes(G):
    return [rk(itertools.chain.from_iterable(G[i:i+6])) for i in range(0,34,6)]
print('ranks6',groupsizes(P))
for i,(x,y,t) in enumerate(raw[1::2]):
    a=rk(map(proj,x));b=rk(map(proj,y));c=rk(map(proj,x+y))
    if c!=48:print('exception',i,a,b,c,json.loads((ev/'field24-review.json').read_text())['physical']['pairs'][i])
print([rk(itertools.chain.from_iterable(Z[:i])) for i in range(21,35)])
print('pairs',Counter(rk(a+b) for a,b in combinations(P,2)))


ranks6=[rk(itertools.chain.from_iterable((P+P)[i:i+6])) for i in range(34)]

result=json.loads((ev/'field24-83.json').read_text())
assert result['layers']==cut['layers'] and result['common']==[lo,hi]
assert result['ranks']=={str(i):ranks[i] for i in range(lo,hi+1)}
assert result['peaks']==json.loads(json.dumps(peak_rows))
assert result['cycle_ranks']==ranks6==[594]*34
assert all(rk(a+b)==198 for a,b in combinations(P,2))
assert rk(itertools.chain.from_iterable(Z[16:24]))==192
S.close()
_session.cleanup()
```

## Substitution on archived fixtures

```python
from collections import Counter
import inspect,hashlib,random,json
from pathlib import Path
import dqi_restoration as ref
from qcompile.io import read_json
D=Path('docs/evidence/score338-20261213')
pairs=read_json(D/'field24-review.json')['physical']['pairs']
C=read_json(D/'field24-challenge.json')['site_template'][2]
hits={(3+2*f,l):(idx,side) for idx,pair in enumerate(pairs) for side,(f,l,h) in enumerate(pair)}
entry=Path('docs/evidence/dqi-restoration-20261212/entry.json')
assert max(read_json(entry)['q'])<256
rows=8*8
mask=(1<<rows)-1
repeat=sum(1<<(rows*i) for i in range(36))
rng=random.Random(14122026)
capture={}
source=inspect.getsource(ref.trace)
source=source.replace('pairs = MatchedCalls() if lane is None else None','''q=[x*sum(1<<(8*h) for h in range(8))*repeat for x in q]
    key=None
    reset_bad=0
    guard_all=(1<<(rows*36))-1
    observed={}''').replace('stack = [-1]','stack = [guard_all]').replace('mark = 0','mark = (rng.getrandbits(rows-8)<<8)*repeat & guard')
source=source.replace('raise ValueError(f"Nonzero reset at {stage}:{line}")','reset_bad |= q[args[0]] & guard')
start=source.index('                    if pairs and op')
end=source.index('                    for wire in args[:-1]',start)
source=source[:start]+'''                    if op==b"CCX":
                        if (stage,line) in hits:
                            key=hits[stage,line];observed[key]=[]
                        if key is not None:
                            assert guard==guard_all
                            i,side=key
                            val=q[args[0]]&q[args[1]]
                            pos=len(observed[key])
                            observed[key].append(val&mask)
                            if side:
                                switch=(mask<<((i+1)*rows)) | (mask<<(35*rows))
                                val^=(val^(observed[i,0][pos]*repeat))&switch
                            q[args[2]]^=val
                            if pos==98:key=None
                            continue
''' +source[end:]
source=source[:source.index('    if pairs:')]+'    return q,before,phase,observed,reset_bad\n'
namespace={**vars(ref),**globals()}
exec(source,namespace)
q,before,phase,observed,bad=namespace["trace"](Path.home()/'bridge-followup-1212',entry,None,None)
assert len(observed)==68 and all(len(v)==99 for v in observed.values()) and not bad&mask
from functools import reduce
from operator import or_,xor
def delta(i):
 d=[x^y for x,y in zip(observed[i,0],observed[i,1])]
 return reduce(or_,d),reduce(or_,(reduce(xor,(v for v,c in zip(d,C) if c>>j&1)) for j in range(24)))
diffs=[delta(i) for i in range(34)]
def bank(x,i):return (x>>(rows*i))&mask
summary=[]
for i in range(36):
 changed=reduce(or_,(bank(x,i)^bank(x,0) for x in q))
 wrong=reduce(or_,(bank(x,i)^bank(y,i) for x,y in zip(q,before)))
 summary.append(dict(variant=i,changed=changed,wrong=wrong,phase=bank(phase,i)^bank(phase,0),bad=bank(bad,i)))
positions=[[j for j,(x,y) in enumerate(zip(observed[i,0],observed[i,1])) if x!=y] for i in range(34)]
print('difference counts',list(map(len,positions)),sum(map(len,positions)))
print('summary',summary[0], summary[-1],Counter((bool(r['changed']),bool(r['phase']),bool(r['bad'])) for r in summary[1:35]))
assert json.loads((D/'field24-83.json').read_text())['trace']==json.loads(json.dumps(dict(changed_positions=positions,differences=diffs,results=summary,assembly=ref.ASSEMBLY,entry=hashlib.sha256(entry.read_bytes()).hexdigest())))
```
