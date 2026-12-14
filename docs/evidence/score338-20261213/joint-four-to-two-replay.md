# Joint four-to-two reproduction

Created 14-12-2026-04-33-58, Asia/Qyzylorda. [Analysis](../../dqi-joint-four-to-two-14-12-2026-04-33-58.md) · [Recorded results](joint-four-to-two.json)

Run the Rust block in a fresh scratch Cargo binary project with edition 2024 and no dependencies. Use `cargo check` and `cargo run --release`. The run reported here used Rust 1.96.0, a Linux musl build, the E-backed WSL distribution and six threads. The program creates planes.txt in its current directory. Set FOUR_PLANES to the absolute path of that file for the Python replay. Each line holds a 42-bit deletion mask and three 24-bit masks in decimal. Sorting makes the file identity deterministic. The Linux file SHA-256 is `21af78301443da76e5c6e59ff32f6341926f83ebcde084529b354b00c27637a7`.

The Python blocks run separately from the worktree root using the standard library with assertions enabled. The checks use the supplied evidence and the portable Python 3.14.7 runtime. The four forms are stored in control pairs. The first input occupies the high twelve bits in a combined mask. XOR-only examples use a single twelve-bit mask per form. All indices are zero based.

## Enumerate the two-dimensional planes

```rust
use std::{
    collections::{BTreeSet, HashMap},
    time::Instant,
};
type V = Vec<u32>;
type Bank = HashMap<u64, V>;
type Graph = HashMap<u64, BTreeSet<[u32; 3]>>;
fn swap(x: u32) -> u32 {
    (x >> 12) | ((x & 4095) << 12)
}
fn solve(b: &Bank, d: u64, h: u32, res: &mut Graph, stats: &mut [u64; 30]) {
    let mut sys = [0u32; 24];
    let mut rank = 0;
    let mut s = d;
    while s != 0 {
        if let Some(rows) = b.get(&s) {
            for &r in rows {
                if (h & r).count_ones() & 1 != 0 {
                    continue;
                }
                let mut x = (r << 1) | 1;
                while x > 1 {
                    let p = (30 - x.leading_zeros()) as usize;
                    if sys[p] == 0 {
                        sys[p] = x;
                        rank += 1;
                        x = 0;
                        break;
                    }
                    x ^= sys[p];
                }
                if x == 1 {
                    return;
                }
            }
        }
        s = (s - 1) & d;
    }
    stats[rank] += 1;
    assert!(rank >= 10);
    for f in 0..(1 << (24 - rank)) {
        let mut t = f;
        let mut w = 1u32;
        for (k, &x) in sys.iter().enumerate() {
            let bit = if x == 0 {
                let z = t & 1;
                t >>= 1;
                z
            } else {
                (w & x).count_ones() & 1
            };
            w |= bit << (k + 1);
        }
        w >>= 1;
        if w <= (w ^ h) {
            for mut a in [[h, w, h ^ w], [swap(h), swap(w), swap(h ^ w)]] {
                a.sort_unstable();
                res.entry(d).or_default().insert(a);
            }
        }
    }
}
fn scan(tid: usize, n: usize, b: &Bank, table: &[[u64; 42]], base: &[i32; 42]) -> Graph {
    let mut res = Graph::new();
    let mut stats = [0u64; 30];
    let start = Instant::now();
    for x in (tid..4096).step_by(n) {
        for y in 0..=x {
            let h = ((x << 12) | y) as u32;
            let mut v = [(0i32, 0usize); 42];
            for i in 0..42 {
                let score = 3 * (table[x][i] ^ table[y + 4096][i]).count_ones() as i32 - base[i];
                v[i] = (score, i);
            }
            v.sort_unstable_by(|a, b| b.0.cmp(&a.0));
            if v[0].0 + v[1].0 + v[2].0 + v[3].0 < 0 {
                continue;
            }
            for a in 0..39 {
                if v[a].0 + v[a + 1].0 + v[a + 2].0 + v[a + 3].0 < 0 {
                    break;
                }
                for j in a + 1..40 {
                    let u = v[a].0 + v[j].0;
                    if u + v[j + 1].0 + v[j + 2].0 < 0 {
                        break;
                    }
                    for k in j + 1..41 {
                        let t = u + v[k].0;
                        if t + v[k + 1].0 < 0 {
                            break;
                        }
                        for l in k + 1..42 {
                            if t + v[l].0 < 0 {
                                break;
                            }
                            let d = (1u64 << v[a].1)
                                | (1u64 << v[j].1)
                                | (1u64 << v[k].1)
                                | (1u64 << v[l].1);
                            stats[29] += 1;
                            solve(b, d, h, &mut res, &mut stats)
                        }
                    }
                }
            }
        }
        if tid == 0 && x % 512 == 0 {
            println!("x={x} {:?} {stats:?}", start.elapsed());
        }
    }
    println!("done {tid} {:?} {stats:?}", start.elapsed());
    res
}
fn main() {
    let t = [
        1u32, 2, 3, 4, 8, 12, 16, 32, 48, 64, 128, 192, 256, 512, 768, 1024, 2048, 3072, 431, 757,
        858, 1455, 2805, 3930, 1201, 2258, 3171, 506, 607, 933, 1355, 2701, 4038, 2094, 3127, 1049,
        614, 955, 477, 2632, 3980, 1476,
    ];
    let c: Vec<u64> = (0..4096)
        .map(|x| {
            t.iter()
                .enumerate()
                .map(|(i, &a)| u64::from((x & a).count_ones() & 1) << i)
                .sum()
        })
        .collect();
    let mut b = Bank::new();
    for x in 1..4096 {
        assert!(c[x].count_ones() > 4);
        for y in 1..x {
            let d = c[x] & c[y];
            if d.count_ones() <= 4 {
                let z = ((x << 12) | y) as u32;
                b.entry(d).or_default().extend([z, swap(z)]);
            }
        }
    }
    let mut table = vec![[0u64; 42]; 8192];
    let mut base = [0; 42];
    for i in 0..42 {
        let s = &b[&(1 << i)];
        assert!(s.len() <= 64);
        base[i] = 2 * s.len() as i32;
        for x in 0..8192 {
            let p = if x < 4096 { x << 12 } else { x - 4096 };
            table[x][i] = s
                .iter()
                .enumerate()
                .map(|(j, &a)| u64::from((p as u32 & a).count_ones() & 1) << j)
                .sum();
        }
    }
    let mut all = Graph::new();
    let n = 6;
    std::thread::scope(|sc| {
        let (b, table, base) = (&b, &table, &base);
        let tasks: Vec<_> = (0..n)
            .map(|tid| sc.spawn(move || scan(tid, n, b, table, base)))
            .collect();
        for t in tasks {
            for (d, l) in t.join().unwrap() {
                all.entry(d).or_default().extend(l);
            }
        }
    });
    use std::io::Write;
    let mut f = std::io::BufWriter::new(std::fs::File::create("planes.txt").unwrap());
    println!(
        "{} {}",
        all.len(),
        all.values().map(|v| v.len()).sum::<usize>()
    );
    for (d, l) in std::collections::BTreeMap::from_iter(all) {
        for [u, v, w] in l {
            writeln!(f, "{d} {u} {v} {w}").unwrap()
        }
    }
}
```

## Verify all covers, then test asymmetric candidates

The Python block below checks the Rust output against the original inputs and known products, then tests 2,820 asymmetric representatives. Each representative has a multiplicity of three or six. The span status is excluded if no ordering is possible at that step. Missing indicates there are no singleton rows for at least one seed. Missing and open both advance to the order test. The order arrays list the number of terminal sets retained at each length, or the stopping cap when expansion is interrupted. Zero rules out the candidate. Use the longer run where present.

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
S=[[(x<<12)|y for u,v in B[1<<k] for x,y in [(u,v),(v,u)]] for k in range(42)]
X=[sorted(set(x^y for x,y in B[1<<k])) for k in range(42)]

def cycles(edges):
    adj=collections.defaultdict(set)
    for i,j in edges:adj[i].add(j);adj[j].add(i)
    # orient through smallest vertex
    for i,S in adj.items():
        for k,j in itertools.combinations(sorted(v for v in S if v>i),2):
            for h in adj[k]&adj[j]:
                if h>i:yield (i,h,k,j)

import os
def swap(z):return ((z&4095)<<12)|(z>>12)
def canon(z):
    a,b,c,d=z
    return sum(sorted([tuple(sorted((a,b))),tuple(sorted((c,d)))]),())
def rotate(z):return transpose(maps[0]['H'],z>>12)<<12|transpose(maps[0]['H'],z&4095)
perm=[t.index(transpose(maps[0]['H'],r)) for r in t]
def orbit(g,seeds):
    for _ in range(3):
        yield g,seeds
        yield g,canon(map(swap,seeds))
        g=tuple(sorted(perm[k] for k in g))
        seeds=canon(map(rotate,seeds))
def candidates(file):
    E=collections.defaultdict(list)
    for row in file.read_text().splitlines():
        mask,*three=map(int,row.split())
        assert three[0]^three[1]==three[2] and min(three)>0
        E[mask].extend(itertools.combinations(three,2))
    return {(tuple(m for m in range(42) if d>>m&1),z) for d,e in E.items() for z in cycles(e)}
Z=candidates(Path(os.environ["FOUR_PLANES"]))
nonxor=sorted((g,z) for g,z in Z if any(swap(v)!=v for v in z))
nzreps=[(g,z) for g,z in nonxor if (g,z)==min(orbit(g,z))]

def verify():
    total=0
    old={tuple(sorted([u,v])):(i,j) for i,j,u,_,v,_ in P}
    counts=collections.Counter()
    for g,z in Z:
        assert len(set(z))==4
        mask=sum(1<<k for k in g)
        n=mask
        while n:
            for x,y in B.get(n,[]):
                for r in (x<<12|y,y<<12|x):
                    w,u,v,s=z
                    assert (dot(r,w) and dot(r,u)) or (dot(r,v) and dot(r,s))
                    total+=1
            n=(n-1)&mask
        if all(swap(w)==w for w in z):
            i,j,k,l=[w&4095 for w in z]
            selected=set(old.get((i,j),()))|set(old.get((k,l),()))
            counts['old' if selected==set(g) else 'joint-xor']+=1
        else:counts['asymmetric']+=1
    print(total,counts,len(set(g for g,z in Z)),len(nzreps))
    assert total==2825862 and counts=={'old':972,'joint-xor':1215,'asymmetric':12690}
    assert len(nzreps)==2820 and len({g for g,z in Z})==2184
    print(sha256(json.dumps(sorted(Z),separators=(',',':')).encode()).hexdigest())
    print(collections.Counter(len(set(orbit(g,z))) for g,z in nzreps))
verify()

def pats(zz,r):
    a,b,c,d=zz
    return dot(a,r)*dot(b,r)+2*dot(c,r)*dot(d,r)
def residue(rows):
    return [w for w in basis((x<<12)^v for x,v in rows) if w<4096]
@cache
def axes(z):
    return [basis((1<<24)|q for x in range(4096) for q in (x,x<<12) if pats(z,q)==h) for h in range(3)]
def analyze(g,z):
    sub=[0]
    for k in g:sub+=[r|1<<k for r in sub]
    ax0=axes(z)
    assert rk(ax0[0])==21
    amb=[]
    for k in range(42):
        if k in g:continue
        rs=[((1<<24)|v,act(out,s)^out[k]) for s in sub for x,y in B.get(s|1<<k,[]) for v in [(x<<12)|y,(y<<12)|x] if not pats(z,v)]
        if not rs:return ("missing",0)
        if all(not any(dot(r,u) for u in z) for r,w in rs):
            amb.append(([w^rs[0][1] for r,w in rs],rs[0][1]))
        else:
            amb.append((residue(rs),None))
    for h in (1,2):
        rs=[(v,0) for v in ax0[h]]+[((1<<24)|v,act(out,s)) for s in sub for x,y in B.get(s,[]) for v in [(x<<12)|y,(y<<12)|x] if pats(z,v)==h]
        amb.append((residue(rs),None))
    T=[]
    while True:
        live=[w for d,w in amb if rk(T+d)==len(T)]
        if None in live:return ('open',len(T))
        T1=basis(T+live)
        if len(T1)==len(T):return ('excluded',len(T))
        T=T1

def order_check(g,z,depth,cap):
    sub=[0]
    for k in g:sub+=[r|1<<k for r in sub]
    # Record input coordinate modulo the span of common-zero axes, and output.
    assert rk(z)==4
    allidx=[k for k in range(42) if k not in g]+[42,43]
    @cache
    def contributions(A):
        low=A&((1<<42)-1)
        mix=A>>42
        r=[]
        for m in sub:
            for x,y in B.get(m|low,()):
                v=act(out,m|low)
                for row in (x<<12|y,y<<12|x):
                    if pats(z,row)==mix:r.append((sum(dot(row,u)<<i for i,u in enumerate(z))<<12)|v)
        if not low:
            for row in axes4(z)[mix]:r.append(row<<12)
        return basis([x|65536 for x in r])
    def rank(H):return sum(x<4096 for x in H)
    stats=[]
    dct={0:[]}
    for n in range(1,depth+1):
        new={}
        for A,H in dct.items():
            if len(new)>=cap:return stats+[cap]
            for k in allidx:
                J=A|1<<k
                if J==A or J in new:continue
                W=A
                R=H
                while True:
                    R=basis(R+contributions(W|1<<k))
                    if rank(R)>=n:break
                    if not W:
                        new[J]=basis([r&65535 for r in R])
                        break
                    W=(W-1)&A
        stats.append(len(new))
        if not new:break
        dct=new
    return stats
@cache
def axes4(z):
    return [basis(sum(dot(v,u)<<i for i,u in enumerate(z)) for x in range(4096) for v in (x,x<<12) if pats(z,v)==kind) for kind in range(4)]


def mixed(g,z):
    sub=[0]
    for k in g:sub+=[r|1<<k for r in sub]
    axes0=axes(z)
    lab=[]
    assert rk(axes0[0])==21 and rk(z)==4
    frame={s&4095 for s in z}
    assert frame=={s>>12 for s in z} and len(frame)==3 and rk(frame)==2
    assert all(t.index(v) not in g for v in frame)
    for h in (1,2):
        rs=[(v,0) for v in axes0[h]]+[((1<<24)|v,act(out,s)) for s in sub for x,y in B.get(s,[]) for v in [(x<<12)|y,(y<<12)|x] if pats(z,v)==h]
        lab.append(residue(rs))
    return [len(lab[0]),len(lab[1]),rk(lab[0]+lab[1])]
assert all(w in Z for g,z in nzreps for w in orbit(g,z))

bank=json.loads((D/'joint-four-to-two.json').read_text())
R=bank['asymmetric']
assert len(R)==len(nzreps)
for i,(g,z) in enumerate(nzreps):
    status,r=analyze(g,z)
    tr=[] if status=='excluded' else order_check(g,z,5,48)
    expected=[list(g),list(z),len(set(orbit(g,z))),mixed(g,z),status,r,tr]
    assert R[i][:7]==expected,i
    if R[i][7]:
        assert order_check(g,z,8,128)==R[i][7]
    if i%300==0:print(i,flush=True)
print('Matched asymmetric evidence')
```

## Independent XOR-only screen and suffix replay

This block independently constructs the cover graph on the 4,095 nonzero XOR forms. It runs the earlier closure and adds exact first-branch checks where needed. The variables p and q simply split the four omitted indices for iteration. Their grouping imposes no restriction on the new seeds. The two-bit seed value Q indicates which new products fire, and d is the four-term mask. The final record lists the projected ranks and each tested branch.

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
S=[[(x<<12)|y for u,v in B[1<<k] for x,y in [(u,v),(v,u)]] for k in range(42)]
X=[sorted(set(x^y for x,y in B[1<<k])) for k in range(42)]

def parities(u,ts):
    return sum(dot(u,v)<<i for i,v in enumerate(ts))
F=range(1,4096)
M=[[(1<<len(z))-1 ^ parities(u,z) for u in range(4096)] for z in X]
def edges():
    H=collections.Counter()
    graph=collections.defaultdict(list)
    for i in F:
        masks=[0]*i
        for j,col in enumerate(M):
            h=col[i]
            bit=1<<j
            for k in range(1,i):
                if not h&col[k]:masks[k]|=bit
        for k in range(1,i):
            mask=masks[k]
            n=mask.bit_count()
            H[n]+=1
            if n<4:continue
            bits=[j for j in range(42) if mask>>j&1]
            for group in itertools.combinations(bits,4):
                graph[group].append((i,k))
    return H,graph
hist,G=edges()
print(hist,len(G),sum(map(len,G.values())),max(map(len,G.values())),flush=True)

def cycles(edges):
    adj=collections.defaultdict(set)
    for i,j in edges:adj[i].add(j);adj[j].add(i)
    # orient through smallest vertex
    for i,S in adj.items():
        for k,j in itertools.combinations(sorted(v for v in S if v>i),2):
            for h in adj[k]&adj[j]:
                if h>i:yield (i,h,k,j)
def screen(G):
    old={tuple(sorted([u,v])):(i,j) for i,j,u,_,v,_ in P}
    cnt=collections.Counter()
    results={}
    for g,edges0 in G.items():
        mlist=[sum(1<<k for k in group) for l in (2,3,4) for group in itertools.combinations(g,l)]
        rows=set(x^y for m in mlist for x,y in B.get(m,[]))
        edges=[(i,j) for i,j in edges0 if all(dot(i,r) or dot(j,r) for r in rows)]
        cnt['edges']+=len(edges)
        cnt['nonempty']+=bool(edges)
        if len(edges)<4:continue
        for i,h,k,j in cycles(edges):
            labels=set(old.get((i,h),()))|set(old.get((k,j),()))
            n=int((i,h) in old)+int((k,j) in old)
            cnt['cycles']+=1
            cnt['old' if labels==set(g) else n]+=1
            results.setdefault(g,[]).append((i,h,k,j))
    print(cnt,len(results),max(map(len,results.values())),flush=True)
    return results
res=screen(G)

def canonical(u,v,w,z):
    return sum(sorted([tuple(sorted((u,v))),tuple(sorted((w,z)))]),())
def convert(g,m,H):
    perm=[t.index(transpose(H,u)) for u in t]
    return tuple(sorted(perm[k] for k in g)),canonical(*(transpose(H,v) for v in m))
old={tuple(sorted([u,v])):(i,j) for i,j,u,_,v,_ in P}
assert len(old)==54
new={(g,m) for g,ms in res.items() for m in ms if set(old.get(m[:2],()))|set(old.get(m[2:],()))!=set(g)}
assert len(new)==1215
H=maps[0]['H']
reps=[]
for g,m in sorted(new):
    y=convert(g,m,H)
    z=convert(*y,H)
    assert y in new and z in new and convert(*z,H)==(g,m)
    if min((g,m),y,z)==(g,m):reps.append((g,m))
assert len(reps)==405
print('reps',len(reps),flush=True)

def pat(z,h):
    a,b,c,d=h
    return dot(a,z)*dot(b,z)+2*dot(c,z)*dot(d,z)

idx=0
records=[]
for case,(g,h) in enumerate(reps):
    p,q=g[:2],g[2:]
    d=sum(1<<k for k in g)
    mix=3
    Q=[pat(z,h) for z in range(4096)]
    subset = [0]
    for m in p[:2] + q[:2]:
        subset += [r | (1 << m) for r in subset]
    def success(r):
        return any(not h & mix for h, _, _ in [(Q[x^y],x,y) for x,y in B.get(r,[])])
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
    assert not uns
    out = c[idx + 2]["terms"]
    # Mixed seed singleton residual ranks and combined lower bound
    assert rk(x for x in range(4096) if Q[x] & mix == 0) == 12
    residual=[];groups=[]
    for kind in (1,2,3):
        span=[]
        for z in range(4096):
            if Q[z]==kind:
                span.extend([(1<<36)|(z<<12),(1<<36)|(z<<24)])
        for m in subset:
            for x,y in B.get(m,[]):
                if Q[x^y]==kind:
                    for u,v in [(x,y),(y,x)]:
                        span.append((1<<36)|(u<<24)|(v<<12)|act(out,m))
        vals=[x for x in basis(span) if x<4096]
        if kind!=3:groups.append(vals)
        residual.append(len(vals))
    raw = c[idx + 2]["terms"]
    # Quotient out an arbitrary constant by taking row differences.  The RHS
    # is just the omitted terms after cancelling the active good gates.
    bank0=B
    @cache
    def pts(k, others):
        masks = subset[:]
        for m in others:
            masks += [w | (1 << m) for w in masks if w.bit_count() < 4]
        B = {}
        for r in masks:
            for h, x, y in [(Q[x^y],x,y) for x,y in bank0.get(r | (1<<k),[])]:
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
        assert len(targets) <= 11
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
                    for x,y in bank0.get(r | (1 << k), []):
                        h=Q[x^y]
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
            out=list(map(mod,raw))
            if any(not any(map(mod,m)) for m in groups):return True
            if any(candidate(k)!=None for k in bad):return True
            choices={k:J for k in ok if k not in S and (J:=candidate(k))}
            if not choices:return False
            def grow(J):
                R=list(T)
                for m in J:
                    v=raw[m]
                    for x in R:v=min(v,v^x)
                    if v:R.append(v);R.sort(reverse=True)
                return tuple(R)
            if first:
                for k,J in choices.items():
                    for b in joint(k,J,True):
                        U=set(b['dest'])
                        tr=[]
                        live=run(grow(U),U|{k},False,tr)
                        branches.append([k,sorted(U),len(b['flips']),tr,live])
                        if live:return True
                return False
            T=grow(set().union(*choices.values()))
    tr=[]
    branches=[]
    live=run((),set(),False,tr)
    if live:live=run((),set(),True,[])
    records.append([g,h,residual,tr,branches,live])
    if live or case%45==44:print(case,g,h,residual,tr,len(branches),live,flush=True)
print('failures',sum(r[-1] for r in records))
assert json.loads(json.dumps(records))==json.loads((D/'joint-four-to-two.json').read_text())['xor']
```

## Nonzero affine example

The final block enumerates both layouts directly. A record gives the template index, omitted terms, four factors, readout mask and label, common-zero count, off-axis pairs and singleton residual counts in retained order followed by the two new products. Inputs with more than one active retained product cannot contribute to a singleton or a common zero.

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

cases=[(0,[15,19,23,38],[(449,110),(449,449),(2048,2048),(431,431)],449,3256),
       (3,[30,40,22,9],[(156,3512),(156,156),(1126,1126),(3364,3364)],156,64)]
def check(idx,g,forms,mask,label):
    t,out,P=terms(idx)
    C=[sum(dot(x,u)<<i for i,u in enumerate(t)) for x in range(4096)]
    D0=sum(1<<i for i in g)
    def signs(x,k):return sum(dot(x,f[k])<<i for i,f in enumerate(forms))
    X=[signs(x,0) for x in range(4096)]
    Y=[signs(x,1) for x in range(4096)]
    values={i:set() for i in range(44) if i not in g}
    zeros=[];witness=[]
    for x,u in enumerate(C):
        L=label*dot(mask,x)
        for y,v in enumerate(C):
            r=u&v
            retained=r&~D0
            if retained.bit_count()>1:continue
            h=X[x]^Y[y]
            support=retained|((h&3==3)<<42)|((h&12==12)<<43)
            if support.bit_count()>1:continue
            val=act(out,r)^L
            if support:values[support.bit_length()-1].add(val)
            else:
                assert val==0
                zeros.append(x<<12|y)
                if x and y:witness.append([x,y])
    assert rk(zeros)==24 and min(map(len,values.values()))>=2
    return [idx,g,forms,mask,label,len(zeros),witness,list(map(len,values.values()))]
result=[check(*e) for e in cases]
assert json.loads(json.dumps(result))==json.loads((D/'joint-four-to-two.json').read_text())['affine_examples']
```
