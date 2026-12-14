# Replay the five-layer and arbitrary-depth tests

Created 14-12-2026-05-23-18, Asia/Qyzylorda. [Report](../../dqi-five-layer-14-12-2026-05-23-18.md) · [Run records](five-layer.json)

Run the Python block at the repository root with assertions enabled and a native Rust toolchain supporting edition 2024. It prepares a fresh temporary crate and checks both binaries, then runs the controls and compares every output row. The recorded runs used Windows Python 3.14 and Rust 1.96 targeting Linux under Ubuntu-Quantum-E. No third-party packages or verifier assets are required. The PLANE environment switch tests the broader four-coordinate case. The two order traversals must match the same stored lines. Sort by original group index because workers print as they finish.

The group ID is the first zero-based representative in the matching six-row group in joint-four-to-two.json. Use the existing masks and output basis of the 2,187-call layout. The driver rechecks the maps to the other layout. For each private_address_profiles row, read group, omissions, plane, rank of D, then fifteen entries containing address, sample count and a binary basis of target differences. One zero target suffices per axis address. The driver keeps all ordered nonaxis rows. The fixed_terms_cover_counts field uses zero, one, two or three prescribed original plane products in that order.

The exact_five rows have the following twelve counters after the ID.

1. Consistent terminal sets, including the empty root.
2. Relaxed penultimate nodes.
3. Layer pairs reaching the third-layer subset search.
4. Relaxed third-layer nodes.
5. Layer pairs passing that search.
6. Pairs with a shift option for each penultimate gate.
7. Joint assignments of penultimate shifts.
8. Maximum size of the last two layers at that stage.
9. Maximum terminal set size at that stage.
10. Assignments passing the preliminary third-layer span test.
11. Assignments surviving the single-source shifts.
12. Largest surviving source pool.

Counts 8, 9 and 12 are maxima. The final necessary test uses single third-layer sources. Jointly consistent shifts for the penultimate layer and a common direction system are required for each such test. Grant all individually possible third-layer sources together. A surviving pool would be inconclusive. The program asserts that none survive. This is an exclusion procedure.

The arbitrary_depth lines give ID, status, number of intermediate checks reaching a cap, then counts of possible suffix sets starting at size one. A cap keeps that set. A successful or capped stopping cut would print open. Exhaustion of the configured eleven sizes without an empty frontier would print large. Neither occurred. Tests use a deterministic generator and compare 500 instances with explicit ordered circuits and readouts.

## Input validation and driver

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
assert sha256((D/'four-layer.json').read_bytes()).hexdigest()=='c13292ef087600e438f21d4c4267f14d6b0bcc9c4cc99b6014be3e059855a82e'


def write(Q):
    Q.mkdir(exist_ok=True)
    with (Q/'data').open('w') as f:
        print(*t,*out,file=f)
        for g,w,L in jobs:
            check(g,w,L)
            assert sum(n for i,z,n in L)==27
            print(L[0][0],sum(1<<j for j in g),sum(1<<j for j in w),file=f)

def project(g,w):
    # Query only masks contained in the seven removed indices.
    sub=[0]
    for i in g+w:sub+=[m|1<<i for m in sub]
    wanted=set(sub)
    return wanted
wanted=set().union(*(project(g,w) for g,w,L in jobs))
for x,u in enumerate(C[1:],1):
    for y in range(1,x+1):
        m=u&C[y]
        if m.bit_count()>5 and m in wanted:B[m].append((x,y))
def local(g,w,L):
    q=[[] for _ in range(16)]
    for z in (0,1,2,3,4,8,12):q[z].append(0)
    for m in sorted(project(g,w)):
        v=act(out,m)
        for x,y in B.get(m,[]):
            a,b=C[x]>>w[0]&3,C[y]>>w[0]&3
            q[a|(b<<2)].append(v)
            q[b|(a<<2)].append(v)
    D0=basis(out[i] for i in g)
    assert set(q[0])=={0}
    classes=[]
    for z in range(1,16):
        A=q[z]
        h=basis(x^A[0] for x in A)
        assert 0<len(h)<=len(D0) and rk(h+D0)==len(D0)
        classes.append([z,len(A),h])
    return [L[0][0],list(g),list(w),len(D0),classes]
qdata=[local(*job) for job in jobs]

def covers():
    from math import factorial
    masks=[sum((dot(x,i)&dot(x,j))<<x for x in range(16)) for i,j in itertools.combinations(range(1,16),2)]
    assert len(set(masks))==105
    ans=[]
    for m in range(4):
        fixed=0
        for i in range(1,m+1):fixed|=sum((dot(x,i)&dot(x,i<<2))<<x for x in range(16))
        level={fixed:1}
        for left in reversed(range(5-m)):
            new=collections.Counter()
            for c,n in level.items():
                for y in masks:
                    if c|y!=c and (c|y).bit_count()+4*left>=15:new[c|y]+=n
            level=new
        count,r=divmod(level[65534],factorial(5-m))
        assert r==0
        ans.append(count)
    return ans

rec=json.loads((D/'five-layer.json').read_text())
assert qdata==rec["private_address_profiles"]
assert covers()==rec['fixed_terms_cover_counts']
assert [s[0] for s in qdata]==[int(l.split()[0]) for l in rec['arbitrary_depth']]
assert [s[0] for s in qdata]==[int(l.split()[0]) for l in rec['exact_five']]
assert [sum(r[3]==n for r in qdata) for n in (3,4)]==[14,57]
assert all(len(v[4])==15 for v in qdata)

import re,os,tempfile,subprocess
Q=Path(tempfile.mkdtemp())
write(Q)
print(Q)
(Q/'src'/'bin').mkdir(parents=True)
(Q/'Cargo.toml').write_text('[package]\nname="late71"\nversion="0.1.0"\nedition="2024"\n')
doc=(D/'five-layer-replay.md').read_text()
blocks=re.findall(r"^```rust\n(.*?)\n```",doc,re.S|re.M)
assert len(blocks)==2
for name,s in zip(['five','order'],blocks):
    (Q/'src'/'bin'/(name+'.rs')).write_text(s+'\n')
subprocess.run(['cargo','check','--all-targets'],cwd=Q,check=True)
subprocess.run(['cargo','test','--release','--bin','order','--','--nocapture'],cwd=Q,check=True)
for binary,key,args,plane in [('five','exact_five',['normal','1'],False),('order','arbitrary_depth',['100000000000','4'],False),('order','arbitrary_depth',['100000000000','4'],True)]:
    env=os.environ.copy()
    env.pop('PLANE',None)
    if plane:env['PLANE']='1'
    lines=subprocess.check_output(['cargo','run','--release','--bin',binary,'--',*args],cwd=Q,env=env,text=True).splitlines()
    assert sorted(lines,key=lambda l:int(l.split()[0]))==rec[key]
    print(binary,plane,len(lines))
```

## Five layers

```rust
use std::collections::HashMap;
const LOW: u64 = 4095;
const FULL: u64 = (1 << 42) - 1;
#[derive(Clone, Copy, Default)]
struct Space {
    r: [u16; 12],
    n: usize,
}
impl Space {
    fn add(&mut self, mut v: u16) {
        while v != 0 {
            let j = v.ilog2() as usize;
            if self.r[j] == 0 {
                self.r[j] = v;
                self.n += 1;
                return;
            }
            v ^= self.r[j]
        }
    }
    fn need(&self, d: &[u16]) -> usize {
        let mut x = *self;
        for &u in d {
            x.add(u)
        }
        x.n - self.n
    }
}
#[derive(Clone, Copy)]
struct Eqn {
    b: [u64; 42],
    n: usize,
    span: Space,
}
impl Eqn {
    fn new() -> Self {
        Self {
            b: [0; 42],
            n: 0,
            span: Space::default(),
        }
    }
    fn add(&mut self, mut a: u64) -> bool {
        while a > LOW {
            let j = a.ilog2() as usize - 12;
            if self.b[j] == 0 {
                self.b[j] = a;
                self.n += 1;
                self.span.add((a & LOW) as u16);
                return true;
            }
            a ^= self.b[j]
        }
        a == 0
    }
}
#[derive(Clone, Copy)]
struct Row {
    x: u64,
    y: u64,
    v: u16,
}
type Bank = HashMap<u64, Vec<Row>>;
fn bits(mut a: u64) -> impl Iterator<Item = u64> {
    std::iter::from_fn(move || {
        if a == 0 {
            return None;
        }
        let b = a & a.wrapping_neg();
        a ^= b;
        Some(b)
    })
}
fn subsets(a: u64) -> impl Iterator<Item = u64> {
    std::iter::successors(Some(0u64), move |&s| {
        if s == a {
            None
        } else {
            Some(s.wrapping_sub(a) & a)
        }
    })
}
struct Ext {
    k: u64,
    rows: Vec<Row>,
    diff: Space,
}
struct Run {
    audit: bool,
    bank: Bank,
    ordinary: u64,
    d: Vec<u16>,
    counts: [usize; 12],
    best: Vec<(u64, u64, u64)>,
}

#[derive(Clone, Copy)]
struct Facts {
    rows: Eqn,
    err: Space,
}
impl Facts {
    fn new() -> Self {
        Self {
            rows: Eqn::new(),
            err: Space::default(),
        }
    }
    fn add(&mut self, mut a: u64) {
        while a > LOW {
            let i = a.ilog2() as usize - 12;
            if self.rows.b[i] == 0 {
                self.rows.add(a);
                return;
            }
            a ^= self.rows.b[i]
        }
        self.err.add(a as u16)
    }
}
#[derive(Clone, Copy)]
struct Grant {
    v: Space,
    free: usize,
}
impl Grant {
    fn absorb(&mut self, v: &Space) -> bool {
        let d = self.v.n;
        for &a in &v.r {
            self.v.add(a)
        }
        if self.v.n - d > self.free {
            return false;
        }
        self.free -= self.v.n - d;
        true
    }
    fn extend(&self, z: u64, f: &Facts) -> Option<Self> {
        let mut b = *self;
        if !b.absorb(&f.err) {
            return None;
        }
        for &a in &f.rows.span.r {
            b.v.add(a)
        }
        b.free += z.count_ones() as usize - f.rows.n;
        Some(b)
    }
    fn enough(&self, d: &[u16]) -> bool {
        self.v.need(d) <= self.free
    }
}
impl Run {
    fn terminal(&mut self, t: u64, mut candidates: u64, e: Eqn) {
        self.counts[0] += 1;
        if t != 0 {
            assert!(e.span.need(&self.d) > t.count_ones() as usize - e.n);
            self.layer(t, 0, self.ordinary ^ t, e, Facts::new());
            if !self.best.is_empty() {
                return;
            }
        }
        while candidates != 0 {
            let k = if self.audit {
                1u64 << candidates.ilog2()
            } else {
                candidates & candidates.wrapping_neg()
            };
            candidates ^= k;
            let mut g = e;
            let mut ok = true;
            for m in subsets(t) {
                if let Some(r) = self.bank.get(&(k | m)) {
                    if !r.iter().all(|row| g.add(((k | m) << 12) | row.v as u64)) {
                        ok = false;
                        break;
                    }
                }
            }
            if ok {
                self.terminal(t | k, candidates, g)
            }
        }
    }

    fn include(&self, t: u64, active: u64, e: &mut Eqn, h: &mut Facts) -> bool {
        let mut piv = [(0u128, 0u64); 85];

        for m in subsets(t) {
            if let Some(rs) = self.bank.get(&(active | m)) {
                for r in rs {
                    h.add((active << 12) | r.v as u64);

                    let mut u = (m << 12) | r.v as u64;
                    let mut z = 1u128 << 84 | ((r.x & t) as u128) << 42 | (r.y & t) as u128;
                    while z != 0 {
                        let i = z.ilog2() as usize;
                        if piv[i].0 == 0 {
                            piv[i] = (z, u);
                            u = 0;
                            break;
                        }
                        z ^= piv[i].0;
                        u ^= piv[i].1;
                    }
                    if !e.add(u) {
                        return false;
                    }
                }
            }
        }
        true
    }
    fn layer(&mut self, t: u64, p: u64, mut avail: u64, e: Eqn, h: Facts) {
        let grant = Grant {
            v: e.span,
            free: t.count_ones() as usize - e.n,
        };
        let Some(s) = grant.extend(p, &h) else { return };
        self.counts[1] += 1;
        if p != 0 {
            assert!(!s.enough(&self.d));
            self.third(t, p, s, grant);
            if !self.best.is_empty() {
                self.best.clear();
                self.counts[4] += 1;
                self.p_assign(t, p, vec![], e);
            }
            if !self.best.is_empty() {
                return;
            }
        }
        while avail != 0 {
            let k = avail & avail.wrapping_neg();
            avail ^= k;
            let mut g = e;
            let mut j = h;
            if !self.include(t, k, &mut g, &mut j) {
                continue;
            }
            if !bits(p).all(|b| self.include(t, k | b, &mut g, &mut j)) {
                continue;
            }
            self.layer(t, p | k, avail, g, j);
            if !self.best.is_empty() {
                return;
            }
        }
    }

    fn p_assign(&mut self, t: u64, p: u64, mut opts: Vec<(u64, Vec<(u64, u64)>)>, e: Eqn) {
        for k in bits(p) {
            let mut choices = vec![];
            let rows: Vec<_> = subsets(t)
                .filter_map(|m| self.bank.get(&(m | k)))
                .flatten()
                .collect();
            for x in subsets(t) {
                for y in subsets(t) {
                    if x | y == 0 {
                        continue;
                    }
                    let mut g = e;
                    if rows
                        .iter()
                        .all(|r| g.add(((k | ((r.x ^ x) & (r.y ^ y) & t)) << 12) | r.v as u64))
                    {
                        choices.push((x, y))
                    }
                }
            }
            if choices.is_empty() {
                return;
            }
            opts.push((k, choices))
        }
        opts.sort_by_key(|r| r.1.len());
        self.counts[5] += 1;
        let mut ext = vec![];
        for k in bits(self.ordinary ^ (p | t)) {
            let rows: Vec<Row> = subsets(p | t)
                .filter_map(|m| self.bank.get(&(m | k)))
                .flatten()
                .copied()
                .collect();
            let mut diff = Space::default();
            for r in &rows {
                diff.add(r.v ^ rows[0].v)
            }
            ext.push(Ext { k, rows, diff });
        }
        self.p_dfs(t, 0, &opts, e, &mut vec![], &ext);
    }
    fn p_dfs(
        &mut self,
        t: u64,
        p: u64,
        opts: &[(u64, Vec<(u64, u64)>)],
        e: Eqn,
        assign: &mut Vec<(u64, u64, u64)>,
        ext: &[Ext],
    ) {
        if opts.is_empty() {
            self.counts[6] += 1;
            self.counts[7] = self.counts[7].max((t | p).count_ones() as usize);
            self.counts[8] = self.counts[8].max(t.count_ones() as usize);
            self.rtest(t, p, assign, e, ext);
            return;
        }
        let k = opts[0].0;
        let mut rows = vec![];
        for sub in subsets(p) {
            let (a, b) = adjust(assign, sub);
            for m in subsets(t) {
                if let Some(rs) = self.bank.get(&(m | k | sub)) {
                    for row in rs {
                        rows.push((row.x ^ a, row.y ^ b, ((k | sub) << 12) | row.v as u64))
                    }
                }
            }
        }
        'shift: for &(x, y) in &opts[0].1 {
            let mut g = e;
            for &(a, b, v) in &rows {
                if !g.add(v | (((a ^ x) & (b ^ y) & t) << 12)) {
                    continue 'shift;
                }
            }
            assign.push((k, x, y));
            self.p_dfs(t, p | k, &opts[1..], g, assign, ext);
            assign.pop();
        }
    }

    fn rtest(&mut self, t: u64, p: u64, a: &[(u64, u64, u64)], e: Eqn, ext: &[Ext]) {
        let tail = t | p;
        let n = tail.count_ones() as usize;
        let mut cand = Vec::new();
        let mut top = Grant {
            v: e.span,
            free: n - e.n,
        };
        let mut shifts = vec![];
        for x in ext {
            let mut v = e.span;
            for &u in &x.diff.r {
                v.add(u)
            }
            if v.n > e.span.n + n - e.n {
                continue;
            }
            if let Some(w) = x.rows.first() {
                top.v.add(w.v)
            } else {
                top.free += 1
            }
            cand.push(x)
        }
        if !top.enough(&self.d) {
            return;
        }
        self.counts[9] += 1;
        let mut top = Grant {
            v: e.span,
            free: n - e.n,
        };
        for z in cand {
            let k = z.k;
            let mut opts = vec![];
            for u in subsets(tail) {
                for v in subsets(tail) {
                    if (u | v) & p == 0 {
                        continue;
                    }
                    let mut g = e;
                    if z.rows.iter().all(|r| {
                        let x = r.x ^ u;
                        let y = r.y ^ v;
                        let s = x & y & p;
                        let (l, h) = adjust(a, s);
                        g.add(((k | s | ((x ^ l) & (y ^ h) & t)) << 12) | r.v as u64)
                    }) {
                        opts.push((u, v))
                    }
                }
            }
            if opts.is_empty() {
                continue;
            }
            if let Some(w) = z.rows.first() {
                top.v.add(w.v)
            } else {
                top.free += 1
            }
            shifts.push((z, opts))
        }
        if !top.enough(&self.d) {
            return;
        }
        self.counts[10] += 1;
        self.counts[11] = self.counts[11].max(shifts.len());
    }
    fn residual(&self, t: u64, p: u64, act: u64, grant: Grant) -> Option<Space> {
        // Free affine dependence on all P controls, raw P values and constant.
        let mut b = [0u128; 128];
        let mut err = Space::default();
        let mut top = grant.v;
        for m in subsets(t | p) {
            if let Some(rs) = self.bank.get(&(m | act)) {
                for r in rs {
                    // compress the P coordinates, at most 35
                    let mut z = 1u128;
                    for q in bits(p) {
                        z = (z << 3)
                            | (((r.x & q != 0) as u128) << 2)
                            | (((r.y & q != 0) as u128) << 1)
                            | ((m & q != 0) as u128);
                    }
                    z = (z << 12) | r.v as u128;
                    while z > 4095 {
                        let i = z.ilog2() as usize;
                        if b[i] == 0 {
                            b[i] = z;
                            z = 0;
                            break;
                        }
                        z ^= b[i]
                    }
                    err.add(z as u16);
                    top.add(z as u16);
                    if top.n > grant.v.n + grant.free {
                        return None;
                    }
                }
            }
        }
        Some(err)
    }
    fn third(&mut self, t: u64, p: u64, s: Grant, grant: Grant) {
        let mut pool = vec![];
        let mut top = s;
        'k: for k in bits(self.ordinary ^ (t | p)) {
            let mut first = None;
            let mut extra = s;
            for m in subsets(t | p) {
                if let Some(rs) = self.bank.get(&(m | k)) {
                    for r in rs {
                        let v = r.v ^ *first.get_or_insert(r.v);
                        extra.v.add(v);
                        if extra.v.n > s.v.n + s.free {
                            continue 'k;
                        }
                    }
                }
            }
            if self.residual(t, p, k, grant).is_none() {
                continue;
            }
            if let Some(v) = first {
                top.v.add(v)
            } else {
                top.free += 1
            }
            pool.push((k, first))
        }
        if !top.enough(&self.d) {
            return;
        }
        self.counts[2] += 1;
        let _ = grant;
        self.rdfs(t, p, 0, &pool, s, Facts::new(), grant);
    }
    fn rdfs(
        &mut self,
        t: u64,
        p: u64,
        r: u64,
        pool: &[(u64, Option<u16>)],
        s: Grant,
        h: Facts,
        grant: Grant,
    ) {
        let Some(mut top) = s.extend(r, &h) else {
            return;
        };
        self.counts[3] += 1;
        if top.enough(&self.d) {
            self.best.push((t, p, r));
            return;
        }
        for &(_, y) in pool {
            if let Some(v) = y {
                top.v.add(v)
            } else {
                top.free += 1
            }
        }
        if !top.enough(&self.d) {
            return;
        }
        'add: for (i, &(k, _)) in pool.iter().enumerate() {
            let mut j = h;
            let mut g = grant;
            for act in std::iter::once(k).chain(bits(r).map(|b| b | k)) {
                let Some(extra) = self.residual(t, p, act, g) else {
                    continue 'add;
                };
                if !g.absorb(&extra) {
                    continue 'add;
                }
                for m in subsets(t | p) {
                    if let Some(rs) = self.bank.get(&(m | act)) {
                        for x in rs {
                            j.add((act << 12) | x.v as u64)
                        }
                    }
                }
            }
            self.rdfs(t, p, r | k, &pool[i + 1..], s, j, g);
            if !self.best.is_empty() {
                return;
            }
        }
    }
}
fn adjust(a: &[(u64, u64, u64)], m: u64) -> (u64, u64) {
    a.iter()
        .filter(|&&(k, _, _)| m & k != 0)
        .fold((0, 0), |(x, y), &(_, u, v)| (x ^ u, y ^ v))
}
fn solve(key: u64, g: u64, w: u64, codes: &[u64], out: &[u16]) {
    let ordinary = FULL ^ (g | w);
    let inputs: Vec<_> = codes.iter().copied().filter(|x| x & w == 0).collect();
    assert_eq!(inputs.len(), 1024);
    let d = bits(g).map(|k| out[k.trailing_zeros() as usize]).collect();
    let mut r = Run {
        audit: std::env::args().nth(1).as_deref() == Some("audit"),
        bank: Bank::new(),
        ordinary,
        d,
        counts: [0; 12],
        best: Vec::new(),
    };
    for &x in &inputs {
        for &y in &inputs {
            let m = x & y & ordinary;
            if m == 0 {
                assert_eq!(x & y, 0);
                continue;
            }
            if m.count_ones() > 7 {
                continue;
            }
            let v = bits(x & y).fold(0u16, |v, k| v ^ out[k.trailing_zeros() as usize]);
            r.bank.entry(m).or_default().push(Row { x, y, v });
        }
    }
    r.terminal(0, ordinary, Eqn::new());
    assert_eq!(r.counts[10], 0);
    assert!(r.best.is_empty());
    println!("{} {:?}", key, r.counts);
}
fn main() {
    let data = std::fs::read_to_string("data").unwrap();
    let mut d = data.split_whitespace().map(|x| x.parse::<u64>().unwrap());
    let t: Vec<_> = d.by_ref().take(42).collect();
    let out: Vec<_> = d.by_ref().take(42).map(|x| x as u16).collect();
    let codes: Vec<_> = (0u64..4096)
        .map(|x| {
            t.iter()
                .enumerate()
                .map(|(i, &a)| (((x & a).count_ones() & 1) as u64) << i)
                .sum::<u64>()
        })
        .collect();

    let jobs: Vec<_> = d.collect();
    for j in jobs.chunks(3).step_by(
        std::env::args()
            .nth(2)
            .unwrap_or("1".into())
            .parse()
            .unwrap(),
    ) {
        solve(j[0], j[1], j[2], &codes, &out)
    }
}
```

## Arbitrary depth and controls

```rust
use std::collections::{HashMap, HashSet};
fn bits(mut s: u64) -> impl Iterator<Item = u64> {
    std::iter::from_fn(move || {
        if s == 0 {
            None
        } else {
            let b = s & s.wrapping_neg();
            s ^= b;
            Some(b)
        }
    })
}
fn subsets(s: u64) -> impl Iterator<Item = u64> {
    let mut u = 0;
    std::iter::from_fn(move || {
        if u == s {
            None
        } else {
            u = u.wrapping_sub(s) & s;
            Some(u)
        }
    })
}
type B = Vec<u128>;
fn red(mut v: u128, h: &B) -> u128 {
    for &b in h {
        v = v.min(v ^ b)
    }
    v
}
fn add(h: &mut B, v: u128) -> bool {
    let r = red(v, h);
    if r == 0 {
        return false;
    }
    for b in h.iter_mut() {
        *b = (*b).min(*b ^ r)
    }
    h.insert(h.partition_point(|&b| b > r), r);
    true
}
fn spread(v: &B) -> B {
    let mut l = vec![0];
    for x in v {
        let m = l.len();
        for i in 0..m {
            l.push(l[i] ^ x)
        }
    }
    l
}
struct Ctx<'a> {
    c: Vec<(u64, u128, u128)>,
    allowed: &'a HashSet<u64>,
    cap: usize,
    budget: usize,
    seen: HashSet<(u64, B)>,
}
impl Ctx<'_> {
    fn dfs(&mut self, s: u64, v: &B, w: &B) -> bool {
        if self.cap == 0 {
            return true;
        }
        if s == 0 {
            return w.len() == v.len();
        }
        if w.len() > v.len() + s.count_ones() as usize {
            return false;
        }
        if w.len() == v.len() && self.budget >= v.len() + s.count_ones() as usize {
            return true;
        }
        if !self.seen.insert((s, v.clone())) {
            return false;
        }
        let q = spread(v);
        for i in (0..self.c.len()).rev() {
            let (k, x, y) = self.c[i];
            if k & s == 0 || !self.allowed.contains(&(s ^ k)) {
                continue;
            }
            let mut done = Vec::<u128>::new();
            for &a in &q {
                for &b in &q {
                    if self.cap == 0 {
                        return true;
                    }
                    self.cap -= 1;
                    let z = (x ^ a) & (y ^ b);
                    let h = red(z, w);
                    if h != 0 && w.len() == self.budget {
                        continue;
                    }
                    let t = red(z, v);
                    if done.contains(&t) {
                        continue;
                    }
                    done.push(t);
                    let mut ww = w.clone();
                    if h != 0 {
                        add(&mut ww, h);
                    }
                    let mut vv = v.clone();
                    if t != 0 {
                        add(&mut vv, t);
                    }
                    if self.dfs(s ^ k, &vv, &ww) {
                        return true;
                    }
                }
            }
        }
        false
    }
}
type R = (u64, u64, u128);
fn check(s: u64, allow: &HashSet<u64>, rows: &[R], d: &B, cap: usize, stop: bool) -> (bool, bool) {
    let n = s.count_ones() as usize;
    let mut w = B::new();
    let mut t = B::new();
    for &(x, y, u) in rows {
        add(&mut t, u);
        add(&mut w, (((x & y & s) as u128) << 12) | u);
        if t.len() > n {
            return (false, false);
        }
    }
    let r = t.len();
    if stop {
        for &v in d {
            add(&mut t, v);
        }
    }
    if t.len() > n {
        return (false, false);
    }
    let nf = t.len() - r;
    if w.len() + nf <= n && w.iter().all(|&z| z >= 4096) {
        return (true, false);
    }
    let mut c = Vec::new();
    let mut yv = [0u128; 12];
    let mut selected = Vec::new();
    let mut seen = HashSet::new();
    for i in 0..2 {
        for &(x, y, u) in rows.iter().rev() {
            if selected.len() >= 128 {
                break;
            }
            let tag = if i == 0 {
                (x & y & s, 0, u)
            } else {
                (x & s, y & s, u)
            };
            if seen.insert(tag) {
                selected.push((x, y, u));
            }
        }
    }
    for (i, &(_, _, u)) in selected.iter().enumerate() {
        for b in bits(u as u64) {
            yv[b.trailing_zeros() as usize] |= 1 << i
        }
    }
    let mut h = B::new();
    for z in yv {
        add(&mut h, z);
    }
    let mut ht = h.clone();

    for k in bits(s) {
        let (mut x, mut y) = (0u128, 0u128);
        for (i, &(a, b, _)) in selected.iter().enumerate() {
            x |= (((a & k) != 0) as u128) << i;
            y |= (((b & k) != 0) as u128) << i;
        }
        c.push((k, x, y));
        add(&mut ht, x & y);
    }

    let mut h2 = Vec::new();
    for &(_, x, y) in &c {
        add(&mut h2, x & y);
    }
    if h2.len() == ht.len() && ht.len() + nf <= n {
        return (true, false);
    }
    let mut ctx = Ctx {
        c,
        allowed: allow,
        budget: n - nf,
        cap,
        seen: HashSet::new(),
    };
    (ctx.dfs(s, &vec![], &h), ctx.cap == 0)
}
fn run(key: u64, g: u64, w: u64, codes: &[u64], out: &[u64], cap: usize) {
    let mut raw = HashMap::<u64, Vec<R>>::new();
    let mut d = B::new();
    for k in bits(g) {
        add(&mut d, out[k.trailing_zeros() as usize] as u128);
    }
    let mut demands = vec![d.clone()];
    let mut more = HashMap::<(usize, u64), B>::new();
    if std::env::var_os("PLANE").is_some() {
        let mut first = [None; 16];
        let mut per = vec![B::new(); 16];
        let i = w.trailing_zeros();
        for &x in codes {
            for &y in codes {
                let m = x & y;
                if m & !(g | w) != 0 {
                    continue;
                }
                let q = (((x >> i) & 3) | (((y >> i) & 3) << 2)) as usize;
                let u = bits(m).fold(0u128, |s, b| s ^ out[b.trailing_zeros() as usize] as u128);
                let v = *first[q].get_or_insert(u);
                add(&mut per[q], u ^ v);
            }
        }
        for h in &per[1..] {
            assert!(!h.is_empty() && h.iter().all(|&x| red(x, &d) == 0));
        }
        if per.iter().skip(1).any(|h| h.len() < d.len()) {
            for &x in codes {
                for &y in codes {
                    let q = (((x >> i) & 3) | (((y >> i) & 3) << 2)) as usize;
                    if q == 0 || per[q].len() == d.len() {
                        continue;
                    }
                    let m = x & y;
                    let a = m & !(g | w);
                    if a.count_ones() > 3 {
                        continue;
                    }
                    let u =
                        bits(m).fold(0u128, |s, b| s ^ out[b.trailing_zeros() as usize] as u128);
                    add(more.entry((q, a)).or_default(), u ^ first[q].unwrap());
                }
            }
        }
        demands.extend(per.into_iter().skip(1));
    }
    let k: Vec<_> = codes.iter().copied().filter(|x| x & w == 0).collect();
    for &x in &k {
        for &y in &k {
            let m = x & y;
            let s = m & !g;
            if s == 0 || s.count_ones() > 7 {
                continue;
            }
            let u = bits(m).fold(0, |t, b| t ^ out[b.trailing_zeros() as usize]);
            raw.entry(s).or_default().push((x, y, u as u128));
        }
    }
    let top = (1 << 42) - 1 - g - w;
    let mut a = HashSet::from([0u64]);
    let mut stats = Vec::new();
    let mut caps = 0;
    for n in 1..=11 {
        let mut todo = HashSet::new();
        for &s in a.iter().filter(|s| s.count_ones() == n - 1) {
            for j in bits(top ^ s) {
                todo.insert(s | j);
            }
        }
        let mut ok = 0;
        let mut rows = Vec::new();
        for s in todo {
            rows.clear();
            for m in subsets(s) {
                if let Some(r) = raw.get(&m) {
                    rows.extend_from_slice(r);
                }
            }
            let (possible, timeout) = check(s, &a, &rows, &d, cap, false);
            if !possible {
                continue;
            }
            if timeout {
                caps += 1
            }
            ok += 1;
            let mut done = vec![];
            for (q, h) in demands.iter().enumerate() {
                if n < h.len() as u32 {
                    continue;
                }
                let mut d = h.clone();
                if h.len() < demands[0].len() {
                    for m in subsets(s) {
                        if let Some(ex) = more.get(&(q, m)) {
                            for &v in ex {
                                add(&mut d, v);
                            }
                        }
                    }
                }
                if done.contains(&d) {
                    continue;
                }
                done.push(d.clone());
                let (good, to) = check(s, &a, &rows, &d, cap * 10, true);
                if good {
                    println!("{key} open {n} {s} {to} {caps} {stats:?} {q} {d:?}");
                    return;
                }
            }
            a.insert(s);
        }
        stats.push(ok);
        if ok == 0 {
            println!("{key} closed {caps} {stats:?}");
            return;
        }
    }
    println!("{key} large {caps} {stats:?}");
}
fn main() {
    let t = std::fs::read_to_string("data").unwrap();
    let mut a = t.split_whitespace().map(|s| s.parse::<u64>().unwrap());
    let terms: Vec<_> = a.by_ref().take(42).collect();
    let out: Vec<_> = a.by_ref().take(42).collect();
    let codes: Vec<_> = (0..4096)
        .map(|x| {
            terms.iter().enumerate().fold(0u64, |c, (i, &t)| {
                c | ((((t & x).count_ones() & 1) as u64) << i)
            })
        })
        .collect();
    let jobs: Vec<_> = a.collect();
    let args = std::env::args()
        .skip(1)
        .map(|s| s.parse::<u64>().unwrap())
        .collect::<Vec<_>>();
    let cap = args[0] as usize;
    let threads = args[1] as usize;
    std::thread::scope(|scope| {
        for i in 0..threads {
            let args = &args;
            let jobs = &jobs;
            let codes = &codes;
            let out = &out;
            scope.spawn(move || {
                for j in jobs.chunks(3).skip(i).step_by(threads) {
                    if args.len() == 2 || args[2..].contains(&j[0]) {
                        run(j[0], j[1], j[2], codes, out, cap)
                    }
                }
            });
        }
    });
}
#[cfg(test)]
mod tests {
    use super::*;
    fn plant(x: u64, y: u64) -> u128 {
        let a = x & y & 1;
        let b = ((x >> 1) ^ a) & (y >> 1) & 1;
        let c = ((x >> 2) ^ b) & ((y >> 2) ^ a) & 1;
        (a + 2 * b + 4 * c) as u128
    }
    #[test]
    fn shifted_and_direct() {
        let allow = (0..8).collect();
        let mut p = vec![];
        let mut direct = vec![];
        for x in 1..8 {
            for y in 1..8 {
                if x & y != 0 {
                    p.push((x, y, plant(x, y)));
                    direct.push((x, y, (x & y) as u128));
                }
            }
        }
        let d = vec![1, 2, 4];
        assert_eq!(check(7, &allow, &p, &d, usize::MAX, true), (true, false));
        assert_eq!(
            check(7, &allow, &direct, &d, usize::MAX, true),
            (true, false)
        );
        assert_ne!(plant(1, 1), plant(1, 3));
        p.push((1, 1, 3));
        assert_eq!(check(7, &allow, &p, &d, usize::MAX, true), (false, false));
        assert_eq!(check(7, &allow, &p, &d, 1, true), (true, true));
        let q = vec![(7, 7, 1)];
        assert_eq!(
            check(7, &allow, &q, &vec![2, 4], usize::MAX, true),
            (true, false)
        );
        assert_eq!(
            check(7, &allow, &q, &vec![2, 4, 8], usize::MAX, true),
            (false, false)
        );
    }
    fn brute(rows: &[R], d: &B) -> bool {
        for [i, j, k] in [
            [0u32, 1, 2],
            [0, 2, 1],
            [1, 0, 2],
            [1, 2, 0],
            [2, 0, 1],
            [2, 1, 0],
        ] {
            for sh in 0..64u64 {
                let obs: Vec<_> = rows
                    .iter()
                    .map(|&(x, y, t)| {
                        let a = (x & y) >> i & 1;
                        let b = ((x >> j) ^ (sh & a)) & ((y >> j) ^ (sh >> 1 & a)) & 1;
                        let c = ((x >> k) ^ (sh >> 2 & a) ^ (sh >> 4 & b))
                            & ((y >> k) ^ (sh >> 3 & a) ^ (sh >> 5 & b))
                            & 1;
                        ((a + 2 * b + 4 * c) as usize, t)
                    })
                    .collect();
                for labels in 0..512u128 {
                    let a = labels & 7;
                    let b = labels >> 3 & 7;
                    let c = labels >> 6;
                    let outputs = [0, a, b, a ^ b, c, a ^ c, b ^ c, a ^ b ^ c];
                    if obs.iter().all(|&(s, t)| outputs[s] == t)
                        && d.iter().all(|x| outputs.contains(x))
                    {
                        return true;
                    }
                }
            }
        }
        false
    }
    #[test]
    fn independent_bruteforce() {
        let allow = (0..8).collect();
        let mut seed = 132894721u64;
        let mut next = || {
            seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
            seed >> 61
        };
        let mut pass = 0;
        for i in 0..500 {
            let mut rows = vec![];
            for _ in 0..(3 + i % 6) {
                let mut x = next();
                let mut y = next();
                while x & y == 0 {
                    x = next();
                    y = next();
                }
                let v = match i % 5 {
                    0 => plant(x, y),
                    1 => plant(x, y) & 3,
                    2 => (x & y) as u128,
                    _ => next() as u128,
                };
                rows.push((x, y, v));
            }
            let d = vec![next() as u128, next() as u128];
            let expected = brute(&rows, &d);
            let got = check(7, &allow, &rows, &d, usize::MAX, true);
            assert_eq!((expected, false), got, "rows={rows:?},d={d:?}");
            if expected {
                pass += 1
            }
        }
        println!(
            "Random exact checks 500, passes {pass}, fails {}",
            500 - pass
        );
    }
}
```
