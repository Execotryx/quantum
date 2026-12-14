# Four-layer multiplication replay

Created 14-12-2026-05-05-20, Asia/Qyzylorda. [Investigation](../../dqi-four-layer-14-12-2026-05-05-20.md) · [Recorded runs](four-layer.json) · [Parent](asymmetric-affine.json)

Run the first block from the repository root using Python with assertions enabled, Cargo and a native edition-2024 Rust toolchain. The computation uses no packages. The recorded runs used Python 3.14 and Rust 1.96 with a Linux executable under Ubuntu-Quantum-E. The replay creates a temporary directory, prints its location, checks the inputs and witnesses and compares both complete runs. Each run also tests an unshifted product, planted shifts and a contradictory pair. The earlier [depth argument](asymmetric-affine-replay.md) supplies the special-gate restriction. The driver independently rechecks the relevant singleton ranks, axis kernels and layout maps.

The parent record is addressed by its original zero-based row index in joint-four-to-two.json. Each witnesses row contains the group ID, terminal indices, penultimate indices, offending penultimate index, nonzero target XOR and ordered inputs to XOR. Each participating input either has no active penultimate seed or fires the offending seed alone. Their terminal products cancel. The constant and both control columns of every terminal cancel within the shifted class. This contradicts a common readout.

The primary and audit arrays contain lines in the same group order, each with its ID, 12 counters and a result. None means the search exhausted that group. A returned mask pair would be inconclusive. The counters in order are

1. Terminal nodes including the empty root.
2. Penultimate candidates after the difference-span test.
3. Candidates after the optional affine test.
4. Terminal sets entering shift enumeration.
5. Largest terminal set entering shift enumeration.
6. Largest candidate pool there.
7. Sum of those pool sizes.
8. Single-gate shift assignments compatible with the terminal equations.
9. Recursive penultimate nodes including empty roots.
10. Shift trials during shared assignment.
11. Trials consistent with the accumulated equations before new pair rows.
12. Largest selected penultimate set reached.

Use maxima for 5, 6 and 12. Sum other counters. The audit reverses terminal candidate order and tie breaks for equal shift counts, and omits the single-gate affine test. Empty classes remain free in both traversals. Support weight refers to the retained ordinary gates. The bounds on terminal set size are runtime assertions and do not prune any state.

## Input checks, short witnesses and driver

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
selected={i for i,d in parent['remaining'] if d==4}
jobs=[(g,w,L) for (g,w),L in groups.items() if L[0][0] in selected]
assert len(jobs)==46

def witness(g,w,L,T,P):
    sub=[0]
    for k in g:sub+=[s|(1<<k) for s in sub]
    terminals=sum(1<<k for k in T)
    def rows(j):
        for m in [0]+[1<<k for k in T]:
            for s in sub:
                u=s|m|j
                for a,b in B.get(u,[]):
                    if (C[a]|C[b]) & (7<<w[0]):continue
                    for x,y in ((a,b),(b,a)):
                        yield x,y
    def signature(x,y,j):
        a,b=C[x],C[y]
        val=act(out,a&b)
        raw=(a&b)&terminals
        affine=(1<<84)|((a&terminals)<<42)|(b&terminals) if (a&b)&j else 0
        return (affine<<54)|(raw<<12)|val
    for k in P:
        j=1<<k
        H={}
        for x,y in itertools.chain(rows(0),rows(j)):
            v=signature(x,y,j)
            pairs={(x,y)}
            while v>4095 and v.bit_length() in H:
                u,other=H[v.bit_length()]
                v^=u
                pairs^=other
            if v>4095:H[v.bit_length()]=(v,pairs)
            elif v:
                assert any(C[x]&C[y]&j for x,y in pairs)
                return [L[0][0],T,P,k,v,sorted(pairs)]
    raise ValueError(L[0][0])
proof=[]
for g,w,L in jobs:
    check(g,w,L)
    rec=next(r for r in parent['depth'] if r[2][0]==L[0][0])
    assert list(g)==rec[0] and list(w)==rec[1] and [i for i,z,n in L]==rec[2] and rec[3]==27
    proof.append(witness(g,w,L,*rec[-1][-1]))

from tempfile import mkdtemp
import re, subprocess
record=json.loads((D/'four-layer.json').read_text())
assert json.loads(json.dumps(proof))==record['witnesses']
Q=Path(mkdtemp())
print(Q)
(Q/'src').mkdir()
with (Q/'data').open('w') as f:
    print(*t,*out,file=f)
    for g,w,L in jobs:
        print(L[0][0],sum(1<<j for j in g),sum(1<<j for j in w),file=f)
(Q/'Cargo.toml').write_text('[package]\nname="depth46"\nversion="0.1.0"\nedition="2024"\n')
doc=(D/'four-layer-replay.md').read_text()
(Q/'src'/'main.rs').write_text(re.search(r"^```rust\n(.*?)\n```",doc,re.M|re.S).group(1)+'\n')
subprocess.run(['cargo','check'],check=True,cwd=Q)
for mode,opts in [('primary',[]),('audit',['audit'])]:
    data=subprocess.check_output(['cargo','run','--release','--',*opts],cwd=Q,text=True)
    assert data.strip().splitlines()==record[mode]
    assert all(line.endswith(' None') for line in record[mode])
    print(mode,len(record[mode]))
```

## Shared shift test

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
struct Run {
    audit: bool,
    bank: Bank,
    ordinary: u64,
    d: Vec<u16>,
    counts: [usize; 12],
    best: Vec<(u64, u64)>,
}
struct Ext {
    k: u64,
    a: Vec<Row>,
}
impl Run {
    fn terminal(&mut self, t: u64, mut candidates: u64, e: Eqn) {
        self.counts[0] += 1;
        if t != 0 {
            assert!(e.span.need(&self.d) > t.count_ones() as usize - e.n);
            self.pre(t, e)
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
    fn try_p(
        &mut self,
        t: u64,
        opts: &[(&Ext, Vec<(u64, u64)>)],
        start: usize,
        p: u64,
        tally: usize,
        eq: Eqn,
        assigned: &mut Vec<(u64, u64, u64)>,
    ) {
        self.counts[8] += 1;
        let slack = t.count_ones() as usize + tally - eq.n;
        if eq.span.need(&self.d) <= slack {
            self.best.push((t, p));
            return;
        }
        let mut possible = eq.span;
        let mut free = slack;
        for (z, _) in &opts[start..] {
            if z.a.is_empty() {
                free += 1
            } else {
                possible.add(z.a[0].v)
            }
        }
        if possible.need(&self.d) > free {
            return;
        }
        for i in start..opts.len() {
            let (z, shifts) = &opts[i];
            let k = z.k;
            let mut checks = vec![];
            for &(b, bx, by) in assigned.iter() {
                for m in subsets(t) {
                    if let Some(rs) = self.bank.get(&(m | k | b)) {
                        for row in rs {
                            checks.push((row.x ^ bx, row.y ^ by, row.v, k | b));
                        }
                    }
                }
            }
            for &(x, y) in shifts {
                self.counts[9] += 1;
                let mut g = eq;
                if !z
                    .a
                    .iter()
                    .all(|r| g.add(((k | ((r.x ^ x) & (r.y ^ y) & t)) << 12) | r.v as u64))
                {
                    continue;
                }
                self.counts[10] += 1;
                if !checks
                    .iter()
                    .all(|&(a, b, v, m)| g.add(((m | ((a ^ x) & (b ^ y) & t)) << 12) | v as u64))
                {
                    continue;
                }
                self.counts[11] = self.counts[11].max(tally + 1);
                assigned.push((k, x, y));
                self.try_p(t, opts, i + 1, p | k, tally + 1, g, assigned);
                assigned.pop();
                if !self.best.is_empty() {
                    return;
                }
            }
        }
    }
    fn pre(&mut self, t: u64, e: Eqn) {
        let mut avail = Vec::new();
        let nt = t.count_ones() as usize;
        'k: for k in bits(self.ordinary ^ t) {
            let mut a = Vec::new();
            let mut vs = e.span;
            let mut f = None;
            for m in subsets(t) {
                if let Some(r) = self.bank.get(&(m | k)) {
                    for &row in r {
                        vs.add(row.v ^ *f.get_or_insert(row.v));
                        if vs.n - e.span.n > nt - e.n {
                            continue 'k;
                        }
                        a.push(row)
                    }
                }
            }
            self.counts[1] += 1;
            if !self.audit {
                // Eliminate the extra linear columns independently for this p.
                let mut piv = [(0u128, 0u64); 84];
                let mut g = e;
                for row in &a {
                    let mut v = ((k | (row.x & row.y & t)) << 12) | row.v as u64;
                    let mut x = ((row.x & t) as u128) << 42 | (row.y & t) as u128;
                    while x != 0 {
                        let j = x.ilog2() as usize;
                        if piv[j].0 == 0 {
                            piv[j] = (x, v);
                            v = 0;
                            break;
                        }
                        x ^= piv[j].0;
                        v ^= piv[j].1;
                    }
                    if !g.add(v) {
                        continue 'k;
                    }
                }
            }
            self.counts[2] += 1;
            avail.push(Ext { k, a })
        }
        let mut v = e.span;
        let mut free = nt - e.n;
        for p in &avail {
            if p.a.is_empty() {
                free += 1
            } else {
                v.add(p.a[0].v)
            }
        }
        if v.need(&self.d) > free {
            return;
        }
        self.counts[3] += 1;
        self.counts[4] = self.counts[4].max(nt);
        self.counts[5] = self.counts[5].max(avail.len());
        self.counts[6] += avail.len();
        assert!(nt <= 12);
        let mut options = Vec::new();
        for p in &avail {
            let mut possible = Vec::new();
            for x in subsets(t) {
                for y in subsets(t) {
                    let mut g = e;
                    if p.a
                        .iter()
                        .all(|r| g.add(((p.k | ((r.x ^ x) & (r.y ^ y) & t)) << 12) | r.v as u64))
                    {
                        possible.push((x, y));
                    }
                }
            }
            self.counts[7] += possible.len();
            if !possible.is_empty() {
                options.push((p, possible))
            }
        }
        if self.audit {
            options.reverse()
        }
        options.sort_by_key(|p| p.1.len());
        self.try_p(t, &options, 0, 0, 0, e, &mut Vec::new());
    }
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
            if m.count_ones() > 12 {
                continue;
            }
            let v = bits(x & y).fold(0u16, |v, k| v ^ out[k.trailing_zeros() as usize]);
            r.bank.entry(m).or_default().push(Row { x, y, v });
        }
    }
    r.terminal(0, ordinary, Eqn::new());
    println!("{} {:?} {:?}", key, r.counts, r.best.first());
}
// Use the 42-product template and hold the other 38 signals at zero.
// Two terminal gates and two penultimate gates have independent labels.
fn controls(codes: &[u64], out: &[u16]) {
    let t = 3u64;
    let p = 24u64;
    let mut r = Run {
        audit: std::env::args().nth(1).as_deref() == Some("audit"),
        bank: Bank::new(),
        ordinary: t | p,
        d: vec![1, 2, 4, 8],
        counts: [0; 12],
        best: Vec::new(),
    };
    for &x in codes {
        for &y in codes {
            let m = x & y;
            if m == 0 || m & !(t | p) != 0 {
                continue;
            }
            let v = bits(m).fold(0u16, |a, k| a ^ out[k.trailing_zeros() as usize]);
            r.bank.entry(m).or_default().push(Row { x, y, v });
        }
    }
    for b in bits(t | p) {
        assert!(r.bank.contains_key(&b))
    }
    assert!(r.bank.keys().any(|&m| m & p == p));
    for mode in 0..3 {
        if mode == 1 {
            for (&m, set) in r.bank.iter_mut() {
                for z in set {
                    let a = (m & p) >> 3;
                    let b = ((a & 1) << 1) | (a >> 1);
                    z.v ^= ((z.x & z.y & t) ^ ((z.x ^ a) & (z.y ^ b) & t)) as u16;
                }
            }
        }
        if mode == 2 {
            // Identical controls, inconsistent target on a pair row.
            let (&m, set) = r
                .bank
                .iter_mut()
                .filter(|(k, _)| **k & p == p)
                .min_by_key(|(k, _)| **k)
                .unwrap();
            let mut z = set[0];
            z.v ^= 1;
            set.push(z);
            assert_eq!(z.x & z.y, m);
        }
        let mut g = Eqn::new();
        for s in subsets(t) {
            if let Some(rs) = r.bank.get(&s) {
                for z in rs {
                    assert!(g.add((s << 12) | z.v as u64))
                }
            }
        }
        r.best.clear();
        r.pre(t, g);
        assert_eq!(
            r.best.first().copied(),
            if mode == 2 { None } else { Some((t, p)) }
        );
        eprintln!("control {mode}: {:?}", r.best.first());
    }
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
    controls(&codes, &out);
    let jobs: Vec<_> = d.collect();
    for j in jobs.chunks(3) {
        solve(j[0], j[1], j[2], &codes, &out)
    }
}
```
