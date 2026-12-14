# Replay for the affine plane enumeration

Created 14-12-2026-04-52-38, Asia/Qyzylorda. [Report](../../dqi-asymmetric-affine-14-12-2026-04-52-38.md) · [Run data](asymmetric-affine.json) · [Suffix tests](asymmetric-affine-replay.md)

Use a fresh temporary directory with sufficient space for several hundred MB of intermediates. Each Rust section is an independent edition-2024 binary with no dependencies. The hardcoded t and W are terms in entries 0 and 2 of the archived constraints file. Use Rust 1.96 or a compatible version. Keep assertions enabled in the Python checks. The following driver can be run from the repository root in Python. It prepares a temporary crate, builds and runs the nine sections, then compares the two enumeration paths. The stdout histograms show the intermediate counts. Parallel timing and iteration order are immaterial.

```python
from pathlib import Path
import re, json, subprocess, tempfile
D=Path("docs/evidence/score338-20261213")
doc=(D/"asymmetric-affine-planes.md").read_text()
F=Path(tempfile.mkdtemp())
print(F)
(F/"src"/"bin").mkdir(parents=True)
(F/"Cargo.toml").write_text('[package]\nname="planes-replay"\nversion="0.1.0"\nedition="2024"\n')
names=[]
for name,src in re.findall(r"## (\w+)\n\n```rust\n(.*?)\n```",doc,re.S):
    names.append(name)
    (F/"src"/"bin"/(name+".rs")).write_text(src+"\n")
assert len(names)==9
subprocess.run(["cargo","check","--bins"],cwd=F,check=True)
for name in names:
    subprocess.run(["cargo","run","--release","--bin",name],cwd=F,check=True)
def read(name):
    return [list(map(int,r.split())) for r in (F/name).read_text().splitlines()]
last=read("last.txt")
assert last==json.loads((D/"asymmetric-affine.json").read_text())["single_label"]
assert [r[:6] for r in read("joined.txt")]==[r[:6] for r in last]
```

The single_label rows give the deletion bitset, four ordered masks grouped by product, missed output label, linear readout mask, number of nonaxis common zeros and bitset of possible last gates. In the join histogram, slots 0–5 count all cycles, covering cycles, noncovers with one label, noncovers with multiple labels and the corresponding two global fit counts. Slot 9 counts planes with multiple missed labels. The separate graphs program visits only the rank-zero and rank-one plane union. It reconstructs the readout explicitly.

## Independent Python verification

Run from the repository root. This block directly checks the saved rows without needing the intermediate files. Original products with more than five activations cannot produce a common zero or singleton in this test.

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
prior42=json.loads((D/'joint-four-to-two.json').read_text())
allcases=prior42['asymmetric']
cases=[(i,tuple(g),tuple(z),n) for i,(g,z,n,rank,status,r,tr,ex) in enumerate(allcases) if status!='excluded' and (ex or tr)[-1]!=0]
assert len(cases)==1938 and sum(x[-1] for x in cases)==8721

def pats(zz,r):
    a,b,c,d=zz
    return dot(a,r)*dot(b,r)+2*dot(c,r)*dot(d,r)


records=json.loads((D/"asymmetric-affine.json").read_text())["single_label"]
assert len(records)==len({tuple(row[:5]) for row in records})==1368
@cache
def axseed(z):
    W=[set() for i in range(3)]
    for x in range(4096):
        for r in (x,x<<12):
            k=pats(z,r)
            if k!=3: W[k].add(r)
    return list(map(basis,W))
@cache
def source(g):
    sub=[0]
    for j in range(42):
        if g>>j&1:sub+=[r|1<<j for r in sub]
    return {j:[(r,act(out,m)) for s in sub if (m:=s|((1<<j)&((1<<42)-1))) in B for a,b in B[m] for r in (a<<12|b,b<<12|a)] for j in range(43) if not g>>j&1}
def verify(row):
    g,*zz,label,L,count,valid=row
    z=tuple(zz)
    ax=axseed(z)
    assert not any(dot(v,L) for v in ax[0])
    R=source(g)
    hits=[(x,v) for x,v in R[42] if not pats(z,x)]
    assert rk(ax[0]+[x for x,v in hits])==24 and len(hits)==count>0
    assert all(v==label and dot(x,L) for x,v in hits)
    Q={j:{v^label*dot(x,L) for x,v in S if not pats(z,x)} for j,S in R.items() if j<42}
    for k in (1,2):
        Q[k+41]={v^label*dot(x,L) for x,v in R[42] if pats(z,x)==k}
        for x in range(4096):
            for r in (x,x<<12):
                if pats(z,r)==k:Q[k+41].add(label*dot(r,L))
    assert len(Q)==40 and all(Q.values())
    assert valid==sum(1<<j for j,S in Q.items() if len(S)==1)
    H=[]
    while True:
        N=basis(H+[min(S) for S in Q.values() if rk(H+[v^min(S) for v in S])==len(H)])
        if len(N)==len(H):break
        H=N
    assert len(H)==valid.bit_count()<=1
    return len(H)
assert rk(out)==12
print(collections.Counter(map(verify,records)))
```

## planes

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
    assert!(rank>=6);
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
            if v[0].0 + v[1].0 + v[2].0 < 0 {
                continue;
            }
            for a in 0..40 {
                if v[a].0 + v[a + 1].0 + v[a + 2].0 < 0 {
                    break;
                }
                for j in a + 1..41 {
                    let u = v[a].0 + v[j].0;
                    if u + v[j + 1].0 < 0 {
                        break;
                    }
                    for k in j + 1..42 {
                        let t = u + v[k].0;
                        if t < 0 {
                            break;
                        }
                        {
                            let d = (1u64 << v[a].1) | (1u64 << v[j].1) | (1u64 << v[k].1);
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
            if d.count_ones() <= 3 {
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
    let n = 5;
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
    let mut f = std::io::BufWriter::new(std::fs::File::create("fullplanes.txt").unwrap());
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

## extensions

```rust
use std::{
    collections::{BTreeMap, HashMap},
    time::Instant,
};
type V = Vec<u32>;
type Bank = HashMap<u64, V>;

fn swap(x: u32) -> u32 {
    (x >> 12) | ((x & 4095) << 12)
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

    let start = Instant::now();
    let file = std::fs::read_to_string("fullplanes.txt").unwrap();
    let mut all: BTreeMap<u64, Vec<[u32; 2]>> = BTreeMap::new();
    for l in file.lines() {
        let mut it = l.split_whitespace();
        let d = it.next().unwrap().parse().unwrap();
        let h = it.next().unwrap().parse().unwrap();
        let v = it.next().unwrap().parse().unwrap();
        all.entry(d).or_default().push([h, v]);
    }
    println!(
        "loaded {:?} {}",
        start.elapsed(),
        all.values().map(Vec::len).sum::<usize>()
    );
    let ts: Vec<_> = all.into_iter().collect();
    let n = 5;
    let mut out = Vec::new();
    std::thread::scope(|sc| {
        let tasks: Vec<_> = (0..n)
            .map(|tid| {
                sc.spawn({
                    let b = &b;
                    let ts = &ts;
                    move || {
                        let mut out = Vec::new();
                        for (d, ps) in ts.iter().skip(tid).step_by(n) {
                            for k in 0..42 {
                                let x = 1u64 << k;
                                if d & x != 0 {
                                    continue;
                                }
                                let mut sub = *d;
                                let mut rows = Vec::new();
                                loop {
                                    let s = sub | x;
                                    if let Some(rs) = b.get(&s) {
                                        let w = word(s);
                                        for &r in rs {
                                            rows.push((r, w))
                                        }
                                    }
                                    if sub == 0 {
                                        break;
                                    }
                                    sub = (sub - 1) & d;
                                }
                                'planes: for &[h, v] in ps {
                                    let mut label = 0;
                                    let mut allowed = 7;
                                    for &(r, w) in &rows {
                                        if (r & h).count_ones() & 1 != 0
                                            || (r & v).count_ones() & 1 != 0
                                        {
                                            continue;
                                        }
                                        if label != 0 && label != w {
                                            continue 'planes;
                                        }
                                        label = w;
                                        let a = (r & h & 4095).count_ones() & 1;
                                        let c = (r & v & 4095).count_ones() & 1;
                                        allowed &= a | (c << 1) | ((a ^ c) << 2);
                                        if allowed == 0 {
                                            continue 'planes;
                                        }
                                    }
                                    out.push((d | x, h, v, label, allowed));
                                }
                            }
                        }
                        println!("thread {tid} {:?} {}", start.elapsed(), out.len());
                        out
                    }
                })
            })
            .collect();
        for t in tasks {
            out.extend(t.join().unwrap());
        }
    });
    out.sort_unstable();
    out.dedup();
    use std::io::Write;
    let mut f =
        std::io::BufWriter::with_capacity(1 << 20, std::fs::File::create("usable.txt").unwrap());
    for &(d, h, v, label, allowed) in &out {
        writeln!(f, "{d} {h} {v} {label} {allowed}").unwrap()
    }
    println!(
        "total {:?} {} covers {}",
        start.elapsed(),
        out.len(),
        out.iter().filter(|r| r.3 == 0).count()
    );
}
const W: [u32; 42] = [
    1, 2, 3, 4, 8, 12, 16, 32, 48, 64, 128, 192, 256, 512, 768, 1024, 2048, 3072, 3437, 1718, 3035,
    4059, 1389, 2742, 3444, 1688, 3052, 1093, 2186, 3279, 1534, 2647, 4009, 1957, 2554, 3679, 1244,
    2148, 3256, 743, 889, 414,
];
fn word(mut s: u64) -> u32 {
    let mut a = 0;
    while s != 0 {
        a ^= W[s.trailing_zeros() as usize];
        s &= s - 1;
    }
    a
}
```

## extras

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
fn solve(b: &Bank, target: u32, d: u64, h: u32, res: &mut Graph, stats: &mut [u64; 30]) {
    let mut sys = [0u32; 24];
    let mut rank = 0;
    let mut s = d;
    while s != 0 {
        if word(s) != target
            && let Some(rows) = b.get(&s)
        {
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
    assert!(rank >= 6);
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
fn scan(
    ex: &HashMap<u64, Vec<(u64, u32)>>,
    tid: usize,
    n: usize,
    b: &Bank,
    table: &[[u64; 42]],
    base: &[i32; 42],
) -> Graph {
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
            if v[0].0 + v[1].0 + v[2].0 < 0 {
                continue;
            }
            for a in 0..40 {
                if v[a].0 + v[a + 1].0 + v[a + 2].0 < 0 {
                    break;
                }
                for j in a + 1..41 {
                    let u = v[a].0 + v[j].0;
                    if u + v[j + 1].0 < 0 {
                        break;
                    }
                    for k in j + 1..42 {
                        let t = u + v[k].0;
                        if t < 0 {
                            break;
                        }
                        {
                            let d = (1u64 << v[a].1) | (1u64 << v[j].1) | (1u64 << v[k].1);
                            stats[29] += 1;
                            if let Some(es) = ex.get(&d) {
                                for &(dd, w) in es {
                                    stats[28] += 1;
                                    solve(b, w, dd, h, &mut res, &mut stats);
                                }
                            }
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
    let n = 5;
    let mut ex: HashMap<u64, Vec<(u64, u32)>> = HashMap::new();
    for a in 0..39 {
        for j in a + 1..40 {
            for k in j + 1..41 {
                for l in k + 1..42 {
                    let d = (1u64 << a) | (1u64 << j) | (1u64 << k) | (1u64 << l);
                    let mut s = d;
                    let mut masks = HashMap::new();
                    while s != 0 {
                        if b.contains_key(&s) {
                            *masks.entry(word(s)).or_insert(d) &= s;
                        }
                        s = (s - 1) & d;
                    }
                    for (w, inter) in masks {
                        if inter != 0 {
                            continue;
                        }
                        let i = [a, j, k, l].into_iter().find(|&j| W[j] == w).unwrap_or(a);
                        ex.entry(d ^ (1 << i)).or_default().push((d, w));
                    }
                }
            }
        }
    }
    println!(
        "targets {} {}",
        ex.len(),
        ex.values().map(Vec::len).sum::<usize>()
    );
    let ex = &ex;
    std::thread::scope(|sc| {
        let (b, table, base) = (&b, &table, &base);
        let tasks: Vec<_> = (0..n)
            .map(|tid| sc.spawn(move || scan(ex, tid, n, b, table, base)))
            .collect();
        for t in tasks {
            for (d, l) in t.join().unwrap() {
                all.entry(d).or_default().extend(l);
            }
        }
    });
    use std::io::Write;
    let mut f = std::io::BufWriter::new(std::fs::File::create("extra.txt").unwrap());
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

const W: [u32; 42] = [
    1, 2, 3, 4, 8, 12, 16, 32, 48, 64, 128, 192, 256, 512, 768, 1024, 2048, 3072, 3437, 1718, 3035,
    4059, 1389, 2742, 3444, 1688, 3052, 1093, 2186, 3279, 1534, 2647, 4009, 1957, 2554, 3679, 1244,
    2148, 3256, 743, 889, 414,
];
fn word(mut s: u64) -> u32 {
    let mut a = 0;
    while s != 0 {
        a ^= W[s.trailing_zeros() as usize];
        s &= s - 1;
    }
    a
}
```

## graphs

```rust
use std::{
    collections::{BTreeMap, HashMap},
    time::Instant,
};
type V = Vec<u32>;
type Bank = HashMap<u64, V>;

fn swap(x: u32) -> u32 {
    (x >> 12) | ((x & 4095) << 12)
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

    let start = Instant::now();
    let mut all: BTreeMap<u64, Vec<[u32; 2]>> = BTreeMap::new();
    for name in ["usable.txt", "extra.txt"] {
        for l in std::fs::read_to_string(name).unwrap().lines() {
            let mut it = l.split_whitespace();
            let d = it.next().unwrap().parse().unwrap();
            let h = it.next().unwrap().parse().unwrap();
            let v = it.next().unwrap().parse().unwrap();
            assert!(h > 0 && h < v && v < (h ^ v));
            all.entry(d).or_default().push([h, v]);
        }
    }
    println!("sets {} loaded {:?}", all.len(), start.elapsed());
    let mut total = 0;
    let mut hist = [0u64; 10];
    let mut top = 0;
    let mut nonzero = 0;
    let mut live = Vec::new();
    for (d, mut planes) in all {
        planes.sort_unstable();
        planes.dedup();
        let mut rows = Vec::new();
        let mut s = d;
        while s != 0 {
            if let Some(rs) = b.get(&s) {
                for &r in rs {
                    rows.push((r, word(s)))
                }
            }
            s = (s - 1) & d;
        }
        let mut adj: HashMap<u32, Vec<(u32, usize)>> = HashMap::new();
        let mut data = Vec::new();
        'plane: for [h, v] in planes {
            let mut label = 0;
            let mut allowed = 7;
            for &(r, w) in &rows {
                if dot(h, r) | dot(v, r) > 0 {
                    continue;
                }
                if label != 0 && label != w {
                    continue 'plane;
                }
                label = w;
                let a = dot(h, r & 4095);
                let c = dot(v, r & 4095);
                allowed &= a | (c << 1) | ((a ^ c) << 2);
                if allowed == 0 {
                    continue 'plane;
                }
            }
            let mut options = Vec::new();
            for x in 0..4 {
                for y in 0..4 {
                    let s = x ^ y;
                    if s != 0 && (allowed >> (s - 1)) & 1 == 0 || s == 0 && label != 0 {
                        continue;
                    }
                    let p = [0, h, v, h ^ v];
                    let lambda = (p[x] & !4095) | (p[y] & 4095);
                    if lambda != 0 && !options.contains(&lambda) {
                        options.push(lambda);
                    }
                }
            }
            let id = data.len();
            data.push((label, options));
            for (i, j) in [(h, v), (h, h ^ v), (v, h ^ v)] {
                adj.entry(i).or_default().push((j, id));
                adj.entry(j).or_default().push((i, id));
            }
            total += 1;
            if label != 0 {
                nonzero += 1;
            }
        }
        top = top.max(data.len());
        for (&i, adj_i) in &adj {
            let less = |k| (adj[&k].len(), k) < (adj_i.len(), i);
            let mut paths: HashMap<u32, Vec<(u32, usize, usize)>> = HashMap::new();
            for &(k, p) in adj_i {
                if !less(k) {
                    continue;
                }
                for &(h, q) in &adj[&k] {
                    if h == i || !less(h) {
                        continue;
                    }
                    let prev = paths.entry(h).or_default();
                    for &(j, u, w) in prev.iter() {
                        hist[0] += 1;
                        let ids = [p, q, u, w];
                        let label = ids.iter().map(|&idx| data[idx].0).max().unwrap();
                        if label == 0 {
                            hist[1] += 1;
                            continue;
                        }
                        if ids
                            .iter()
                            .any(|&idx| data[idx].0 != 0 && data[idx].0 != label)
                        {
                            continue;
                        }
                        hist[2] += 1;
                        let mut opts: Vec<u32> = data[p]
                            .1
                            .iter()
                            .copied()
                            .filter(|l| ids.iter().all(|&idx| data[idx].1.contains(l)))
                            .collect();
                        if opts.is_empty() {
                            continue;
                        }
                        hist[3 + opts.len().ilog2() as usize] += 1;
                        assert!(opts.len().is_power_of_two());
                        let mut forms = [i.min(h), i.max(h), k.min(j), k.max(j)];
                        if forms[2] < forms[0] {
                            forms.rotate_left(2);
                        }
                        opts.sort_unstable();
                        live.push((d, forms, label, opts));
                    }
                    prev.push((k, p, q));
                }
            }
        }
    }
    println!(
        "time {:?} planes {total} nonzero {nonzero} largest {top} hist {hist:?}",
        start.elapsed()
    );
    live.sort_unstable();
    use std::io::Write;
    let mut f =
        std::io::BufWriter::with_capacity(1 << 20, std::fs::File::create("cycles.txt").unwrap());
    for (d, [a, b, c, e], label, opts) in live {
        write!(f, "{d} {a} {b} {c} {e} {label}").unwrap();
        for l in opts {
            write!(f, " {l}").unwrap()
        }
        writeln!(f).unwrap();
    }
}
fn dot(x: u32, y: u32) -> u32 {
    (x & y).count_ones() & 1
}
const W: [u32; 42] = [
    1, 2, 3, 4, 8, 12, 16, 32, 48, 64, 128, 192, 256, 512, 768, 1024, 2048, 3072, 3437, 1718, 3035,
    4059, 1389, 2742, 3444, 1688, 3052, 1093, 2186, 3279, 1534, 2647, 4009, 1957, 2554, 3679, 1244,
    2148, 3256, 743, 889, 414,
];
fn word(mut s: u64) -> u32 {
    let mut a = 0;
    while s != 0 {
        a ^= W[s.trailing_zeros() as usize];
        s &= s - 1;
    }
    a
}
```

## last

```rust
use std::collections::HashMap;
type V = Vec<u32>;
type Bank = HashMap<u64, V>;

fn swap(x: u32) -> u32 {
    (x >> 12) | ((x & 4095) << 12)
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
            if d.count_ones() <= 5 {
                let z = ((x << 12) | y) as u32;
                b.entry(d).or_default().extend([z, swap(z)]);
            }
        }
    }

    let mut hist = [0usize; 41];
    let mut data = Vec::new();
    let file = std::fs::read_to_string("cycles.txt").unwrap();
    for line in file.lines() {
        let v: Vec<u64> = line
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        assert!(v.len() == 7);
        let d = v[0];
        let [a, b0, c, e, label, mask] =
            <[u32; 6]>::try_from(v[1..].iter().map(|x| *x as u32).collect::<Vec<_>>()).unwrap();
        let mut sets = [const { Vec::new() }; 44];
        let mut out = [0u32; 44];
        let mut conflict = 0u64;
        let mut zero = [0u32; 24];
        let mut nz = 0;
        let mut ct = [0u32; 44];
        let mut test = |r: u32, s: u64| {
            let z = (s & !d)
                | (((dot(a, r) * dot(b0, r)) as u64) << 42)
                | (((dot(c, r) * dot(e, r)) as u64) << 43);
            if z.count_ones() > 1 {
                return;
            }
            let w = word(s) ^ (label * dot(mask, r));
            if z == 0 {
                assert_eq!(w, 0);
                if s != 0 {
                    nz += 1;
                }
                let mut p = r;
                while p != 0 {
                    let i = p.trailing_zeros() as usize;
                    if zero[i] == 0 {
                        zero[i] = p;
                        break;
                    }
                    p ^= zero[i];
                }
            } else {
                let k = z.trailing_zeros() as usize;
                if ct[k] > 0 && out[k] != w {
                    conflict |= z;
                }
                sets[k].push(w);
                ct[k] += 1;
                out[k] = w;
            }
        };
        for x in 0..4096 {
            test(x, 0);
            test(x << 12, 0)
        }
        let mut s = d;
        loop {
            for i in 0..=42 {
                if i < 42 && d >> i & 1 == 1 {
                    continue;
                }
                let m = s | if i == 42 { 0 } else { 1 << i };
                if let Some(rs) = b.get(&m) {
                    for &r in rs {
                        test(r, m);
                    }
                }
            }
            if s == 0 {
                break;
            }
            s = (s - 1) & d;
        }
        assert!(zero.iter().all(|x| *x != 0));
        assert!(nz > 0);
        let mut span = vec![0u32];
        let mut trace = Vec::new();
        loop {
            let n = span.len();
            for (i, rs) in sets.iter().enumerate() {
                if d >> i & 1 == 1 {
                    continue;
                }
                assert!(!rs.is_empty());
                if !span.contains(&rs[0]) && rs.iter().all(|&r| span.contains(&(r ^ rs[0]))) {
                    let m = span.len();
                    for j in 0..m {
                        span.push(span[j] ^ rs[0]);
                    }
                }
            }
            if n == span.len() {
                break;
            }
            trace.push(span.len());
        }
        if !trace.is_empty() {
            println!("{line} {trace:?}");
        }
        let k = 40 - conflict.count_ones() as usize;
        hist[k] += 1;
        if k > 0 && data.len() < 5 {
            println!("example {line} nz {nz} conflict {conflict}");
        }
        data.push((line, nz, (1u64 << 44) - 1 - d - conflict));
    }
    println!("{hist:?}");
    use std::io::Write;
    let mut f = std::io::BufWriter::new(std::fs::File::create("last.txt").unwrap());
    for (line, nz, valid) in data {
        writeln!(f, "{line} {nz} {valid}").unwrap();
    }
}
fn dot(x: u32, y: u32) -> u32 {
    (x & y).count_ones() & 1
}
const W: [u32; 42] = [
    1, 2, 3, 4, 8, 12, 16, 32, 48, 64, 128, 192, 256, 512, 768, 1024, 2048, 3072, 3437, 1718, 3035,
    4059, 1389, 2742, 3444, 1688, 3052, 1093, 2186, 3279, 1534, 2647, 4009, 1957, 2554, 3679, 1244,
    2148, 3256, 743, 889, 414,
];
fn word(mut s: u64) -> u32 {
    let mut a = 0;
    while s != 0 {
        a ^= W[s.trailing_zeros() as usize];
        s &= s - 1;
    }
    a
}
```

## ranktwo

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
fn solve(
    table: &[[u64; 42]],
    base: &[i32; 42],
    b: &Bank,
    d: u64,
    h: u32,
    res: &mut Graph,
    stats: &mut [u64; 30],
) {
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
    if rank == 0 {
        return;
    }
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
            extend(h, w, d, table, base, b, res, stats);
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
            if v[0].0 + v[1].0 < 0 {
                continue;
            }
            for a in 0..41 {
                if v[a].0 + v[a + 1].0 < 0 {
                    break;
                }
                for j in a + 1..42 {
                    let u = v[a].0 + v[j].0;
                    if u < 0 {
                        break;
                    }
                    let d = (1u64 << v[a].1) | (1u64 << v[j].1);
                    stats[29] += 1;
                    solve(table, base, b, d, h, &mut res, &mut stats);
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
    let n = 5;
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
    let mut f = std::io::BufWriter::new(std::fs::File::create("ranktwo.txt").unwrap());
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
const W: [u32; 42] = [
    1, 2, 3, 4, 8, 12, 16, 32, 48, 64, 128, 192, 256, 512, 768, 1024, 2048, 3072, 3437, 1718, 3035,
    4059, 1389, 2742, 3444, 1688, 3052, 1093, 2186, 3279, 1534, 2647, 4009, 1957, 2554, 3679, 1244,
    2148, 3256, 743, 889, 414,
];
fn word(mut s: u64) -> u32 {
    let mut a = 0;
    while s != 0 {
        a ^= W[s.trailing_zeros() as usize];
        s &= s - 1;
    }
    a
}
fn dot(h: u32, r: u32) -> u32 {
    (h & r).count_ones() & 1
}
fn extend(
    h: u32,
    w: u32,
    d: u64,
    table: &[[u64; 42]],
    base: &[i32; 42],
    b: &Bank,
    res: &mut Graph,
    stats: &mut [u64; 30],
) {
    if (h & 4095) == 0
        || (h >> 12) == 0
        || (w & 4095) == 0
        || (w >> 12) == 0
        || (h ^ w) & 4095 == 0
        || (h ^ w) >> 12 == 0
    {
        return;
    }
    stats[28] += 1;
    let a = &table[(h >> 12) as usize];
    let c = &table[(4096 + (h & 4095)) as usize];
    let e = &table[(w >> 12) as usize];
    let f = &table[(4096 + (w & 4095)) as usize];
    let mut ids = [0u64; 42];
    let mut n = 0;
    for i in 0..42 {
        if d >> i & 1 != 0 {
            continue;
        }
        let miss = (!(a[i] ^ c[i] | e[i] ^ f[i])) & (u64::MAX >> (64 - base[i] / 2));
        if miss == 0
            || ((a[i] & miss == 0 || a[i] & miss == miss)
                && (e[i] & miss == 0 || e[i] & miss == miss)
                && ((a[i] | e[i]) & miss == miss))
        {
            ids[n] = 1u64 << i;
            n += 1;
        }
    }
    if n < 2 {
        return;
    }
    let mut good = 0;
    let mut vec = [[0u32; 4]; 42];
    for ix in 0..n {
        let mut labels = [0u32; 4];
        if valid(d, ids[ix], h, w, b, &mut labels) {
            ids[good] = ids[ix];
            vec[good] = labels;
            good += 1;
        }
    }
    for i in 0..good {
        for j in 0..i {
            let mut labels = vec[i];
            if !(1..4).all(|k| vec[j][k] == 0 || record(k, vec[j][k], &mut labels)) {
                continue;
            }
            if !valid(d, ids[i] | ids[j], h, w, b, &mut labels) {
                continue;
            }
            if labels[1] == 0 || labels[2] == 0 {
                continue;
            }
            for mut a in [[h, w, h ^ w], [swap(h), swap(w), swap(h ^ w)]] {
                a.sort_unstable();
                res.entry(d | ids[i] | ids[j]).or_default().insert(a);
            }
        }
    }
}
fn record(k: usize, y: u32, labels: &mut [u32; 4]) -> bool {
    if k == 0 {
        return false;
    }
    if labels[k] != 0 {
        return labels[k] == y;
    }
    labels[k] = y;
    for t in 1..4 {
        if t != k && labels[t] != 0 {
            if labels[t] == y {
                return false;
            }
            labels[t ^ k] = labels[t] ^ y;
        }
    }
    true
}
fn valid(d: u64, offset: u64, h: u32, w: u32, b: &Bank, labels: &mut [u32; 4]) -> bool {
    let mut m = d;
    loop {
        let s = m | offset;
        if let Some(rows) = b.get(&s) {
            let y = word(s);
            for &r in rows {
                if dot(h, r) | dot(w, r) != 0 {
                    continue;
                }
                let k = dot(h, r & 4095) + 2 * dot(w, r & 4095);
                if !record(k as usize, y, labels) {
                    return false;
                }
            }
        }
        if m == 0 {
            return true;
        }
        m = (m - 1) & d;
    }
}
```

## rankzero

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
fn solve(
    table: &[[u64; 42]],
    base: &[i32; 42],
    b: &Bank,
    d: u64,
    h: u32,
    res: &mut Graph,
    stats: &mut [u64; 30],
) {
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
    if rank != 0 {
        return;
    }
    assert_eq!(swap(h), h);
    for w in 1..(1 << 24) {
        if w <= (w ^ h) && w <= swap(w) && w <= swap(w ^ h) {
            extend(h, w, d, table, base, b, res, stats);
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
            if v[0].0 + v[1].0 < 0 {
                continue;
            }
            for a in 0..41 {
                if v[a].0 + v[a + 1].0 < 0 {
                    break;
                }
                for j in a + 1..42 {
                    let u = v[a].0 + v[j].0;
                    if u < 0 {
                        break;
                    }
                    let d = (1u64 << v[a].1) | (1u64 << v[j].1);
                    stats[29] += 1;
                    solve(table, base, b, d, h, &mut res, &mut stats);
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
    let n = 7;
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
    let mut f = std::io::BufWriter::new(std::fs::File::create("rankzero.txt").unwrap());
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
const W: [u32; 42] = [
    1, 2, 3, 4, 8, 12, 16, 32, 48, 64, 128, 192, 256, 512, 768, 1024, 2048, 3072, 3437, 1718, 3035,
    4059, 1389, 2742, 3444, 1688, 3052, 1093, 2186, 3279, 1534, 2647, 4009, 1957, 2554, 3679, 1244,
    2148, 3256, 743, 889, 414,
];
fn word(mut s: u64) -> u32 {
    let mut a = 0;
    while s != 0 {
        a ^= W[s.trailing_zeros() as usize];
        s &= s - 1;
    }
    a
}
fn dot(h: u32, r: u32) -> u32 {
    (h & r).count_ones() & 1
}
fn extend(
    h: u32,
    w: u32,
    d: u64,
    table: &[[u64; 42]],
    base: &[i32; 42],
    b: &Bank,
    res: &mut Graph,
    stats: &mut [u64; 30],
) {
    if (h & 4095) == 0
        || (h >> 12) == 0
        || (w & 4095) == 0
        || (w >> 12) == 0
        || (h ^ w) & 4095 == 0
        || (h ^ w) >> 12 == 0
    {
        return;
    }
    stats[28] += 1;
    let a = &table[(h >> 12) as usize];
    let c = &table[(4096 + (h & 4095)) as usize];
    let e = &table[(w >> 12) as usize];
    let f = &table[(4096 + (w & 4095)) as usize];
    let mut ids = [0u64; 42];
    let mut n = 0;
    for i in 0..42 {
        if d >> i & 1 != 0 {
            continue;
        }
        let miss = (!(a[i] ^ c[i] | e[i] ^ f[i])) & (u64::MAX >> (64 - base[i] / 2));
        if miss == 0
            || ((a[i] & miss == 0 || a[i] & miss == miss)
                && (e[i] & miss == 0 || e[i] & miss == miss)
                && ((a[i] | e[i]) & miss == miss))
        {
            ids[n] = 1u64 << i;
            n += 1;
        }
    }
    if n < 2 {
        return;
    }
    let mut good = 0;
    let mut vec = [[0u32; 4]; 42];
    for ix in 0..n {
        let mut labels = [0u32; 4];
        if valid(d, ids[ix], h, w, b, &mut labels) {
            ids[good] = ids[ix];
            vec[good] = labels;
            good += 1;
        }
    }
    for i in 0..good {
        for j in 0..i {
            let mut labels = vec[i];
            if !(1..4).all(|k| vec[j][k] == 0 || record(k, vec[j][k], &mut labels)) {
                continue;
            }
            if !valid(d, ids[i] | ids[j], h, w, b, &mut labels) {
                continue;
            }
            if labels[1] == 0 || labels[2] == 0 {
                continue;
            }
            for mut a in [[h, w, h ^ w], [swap(h), swap(w), swap(h ^ w)]] {
                a.sort_unstable();
                res.entry(d | ids[i] | ids[j]).or_default().insert(a);
            }
        }
    }
}
fn record(k: usize, y: u32, labels: &mut [u32; 4]) -> bool {
    if k == 0 {
        return false;
    }
    if labels[k] != 0 {
        return labels[k] == y;
    }
    labels[k] = y;
    for t in 1..4 {
        if t != k && labels[t] != 0 {
            if labels[t] == y {
                return false;
            }
            labels[t ^ k] = labels[t] ^ y;
        }
    }
    true
}
fn valid(d: u64, offset: u64, h: u32, w: u32, b: &Bank, labels: &mut [u32; 4]) -> bool {
    let mut m = d;
    loop {
        let s = m | offset;
        if let Some(rows) = b.get(&s) {
            let y = word(s);
            for &r in rows {
                if dot(h, r) | dot(w, r) != 0 {
                    continue;
                }
                let k = dot(h, r & 4095) + 2 * dot(w, r & 4095);
                if !record(k as usize, y, labels) {
                    return false;
                }
            }
        }
        if m == 0 {
            return true;
        }
        m = (m - 1) & d;
    }
}
```

## dependent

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
    let mut cases = Vec::new();
    for i in 0..39 {
        for j in i + 1..40 {
            for k in j + 1..41 {
                for l in k + 1..42 {
                    let d = (1u64 << i) | (1u64 << j) | (1u64 << k) | (1u64 << l);
                    let mut s = d;
                    let mut outputs = Vec::new();
                    while s != 0 {
                        outputs.push(word(s));
                        s = (s - 1) & d;
                    }
                    outputs.sort_unstable();
                    outputs.dedup();
                    if outputs.len() == 15 {
                        continue;
                    }
                    assert_eq!(outputs.len(), 8);
                    for &a in &outputs[1..] {
                        for &c in &outputs[1..] {
                            if !(a < c && c < (a ^ c)) {
                                continue;
                            }
                            let mut rs = Vec::new();
                            let mut s = d;
                            while s != 0 {
                                if ![a, c, a ^ c].contains(&word(s))
                                    && let Some(rows) = b.get(&s)
                                {
                                    rs.extend_from_slice(rows);
                                }
                                s = (s - 1) & d;
                            }
                            cases.push((d, rs));
                        }
                    }
                }
            }
        }
    }
    println!(
        "{} cases min rows {}",
        cases.len(),
        cases.iter().map(|r| r.1.len()).min().unwrap()
    );
    let n = 6;
    let mut all = Graph::new();
    std::thread::scope(|sc| {
        let mut tasks = Vec::new();
        for tid in 0..n {
            let b = &b;
            let cases = &cases;
            tasks.push(sc.spawn(move || {
                let mut res = Graph::new();
                let mut stats = [0usize; 30];
                let start = Instant::now();
                for (idx, (d, rs)) in cases.iter().enumerate().skip(tid).step_by(n) {
                    if tid == 0 && idx % 600 == 0 {
                        println!("idx {idx} {:?} {stats:?}", start.elapsed());
                    }
                    let mut tab = [0u64; 4096];
                    let nr = rs.len().min(64);
                    for x in 1..4096 {
                        let r = x & (x - 1);
                        let p = ((x ^ r) << 12) as u32;
                        tab[x] = tab[r]
                            ^ rs[..nr]
                                .iter()
                                .enumerate()
                                .map(|(j, &z)| u64::from(dot(z, p)) << j)
                                .sum::<u64>();
                    }
                    let mut alt = tab;
                    for y in &mut alt {
                        *y = ((*y & 0x5555555555555555) << 1) | ((*y & 0xaaaaaaaaaaaaaaaa) >> 1);
                    }
                    for x in 1..4096 {
                        for y in 1..=x {
                            let q = tab[x] ^ alt[y];
                            if 3 * q.count_ones() < 2 * nr as u32 {
                                continue;
                            }
                            let h = ((x << 12) | y) as u32;
                            stats[29] += 1;
                            solve(false, h, rs, *d, b, &mut res, &mut stats);
                        }
                    }
                }
                println!("done {tid} {:?} {stats:?}", start.elapsed());
                res
            }));
        }
        for t in tasks {
            for (d, l) in t.join().unwrap() {
                all.entry(d).or_default().extend(l);
            }
        }
    });
    use std::io::Write;
    let mut f = std::io::BufWriter::new(std::fs::File::create("dependent.txt").unwrap());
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
const W: [u32; 42] = [
    1, 2, 3, 4, 8, 12, 16, 32, 48, 64, 128, 192, 256, 512, 768, 1024, 2048, 3072, 3437, 1718, 3035,
    4059, 1389, 2742, 3444, 1688, 3052, 1093, 2186, 3279, 1534, 2647, 4009, 1957, 2554, 3679, 1244,
    2148, 3256, 743, 889, 414,
];
fn word(mut s: u64) -> u32 {
    let mut a = 0;
    while s != 0 {
        a ^= W[s.trailing_zeros() as usize];
        s &= s - 1;
    }
    a
}
fn dot(h: u32, r: u32) -> u32 {
    (h & r).count_ones() & 1
}
fn solve(
    refined: bool,
    h: u32,
    rs: &[u32],
    d: u64,
    b: &Bank,
    res: &mut Graph,
    stats: &mut [usize; 30],
) {
    let mut sys = [0u32; 24];
    let mut rank = 0;
    for &r in rs {
        if dot(h, r) != 0 {
            continue;
        }
        let mut x = r << 1 | 1;
        while x > 1 {
            let k = (30 - x.leading_zeros()) as usize;
            if sys[k] == 0 {
                sys[k] = x;
                rank += 1;
                x = 0;
                break;
            }
            x ^= sys[k];
        }
        if x == 1 {
            return;
        }
    }
    stats[rank] += 1;
    if rank < 14 && !refined {
        let mut words = Vec::new();
        let mut m = d;
        while m != 0 {
            words.push(word(m));
            m = (m - 1) & d;
        }
        words.sort_unstable();
        words.dedup();
        for &v in &words[1..] {
            let mut req = rs.to_vec();
            let mut m = d;
            while m != 0 {
                if let Some(rows) = b.get(&m) {
                    let p = u32::from(word(m) != v);
                    for &r in rows {
                        if dot(h, r & 4095) != p {
                            req.push(r)
                        }
                    }
                }
                m = (m - 1) & d;
            }
            solve(true, h, &req, d, b, res, stats);
        }
        return;
    }
    assert!(rank >= 4, "{rank} d={d} h={h}");
    for f in 0..(1 << (24 - rank)) {
        let mut t = f;
        let mut w = 1;
        for (k, &x) in sys.iter().enumerate() {
            let p = if x == 0 {
                let z = t & 1;
                t >>= 1;
                z
            } else {
                dot(x, w)
            };
            w |= p << (k + 1);
        }
        w >>= 1;
        if w > (w ^ h) {
            continue;
        }
        let mut labels = [0; 4];
        if valid(d, 0, h, w, b, &mut labels) && labels[1] != 0 && labels[2] != 0 {
            for mut a in [[h, w, h ^ w], [swap(h), swap(w), swap(h ^ w)]] {
                a.sort_unstable();
                res.entry(d).or_default().insert(a);
            }
        }
    }
}
fn record(k: usize, y: u32, labels: &mut [u32; 4]) -> bool {
    if k == 0 {
        return false;
    }
    if labels[k] != 0 {
        return labels[k] == y;
    }
    labels[k] = y;
    for t in 1..4 {
        if t != k && labels[t] != 0 {
            if labels[t] == y {
                return false;
            }
            labels[t ^ k] = labels[t] ^ y;
        }
    }
    true
}
fn valid(d: u64, offset: u64, h: u32, w: u32, b: &Bank, labels: &mut [u32; 4]) -> bool {
    let mut m = d;
    loop {
        let s = m | offset;
        if let Some(rows) = b.get(&s) {
            let y = word(s);
            for &r in rows {
                if dot(h, r) | dot(w, r) != 0 {
                    continue;
                }
                let k = dot(h, r & 4095) + 2 * dot(w, r & 4095);
                if !record(k as usize, y, labels) {
                    return false;
                }
            }
        }
        if m == 0 {
            return true;
        }
        m = (m - 1) & d;
    }
}
```

## joined

```rust
use std::{
    collections::{BTreeMap, HashMap},
    time::Instant,
};
type V = Vec<u32>;
type Bank = HashMap<u64, V>;

fn swap(x: u32) -> u32 {
    (x >> 12) | ((x & 4095) << 12)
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

    let start = Instant::now();
    let mut all: BTreeMap<u64, Vec<[u32; 2]>> = BTreeMap::new();
    for name in [
        "usable.txt",
        "extra.txt",
        "ranktwo.txt",
        "rankzero.txt",
        "dependent.txt",
    ] {
        for l in std::fs::read_to_string(name).unwrap().lines() {
            let mut it = l.split_whitespace();
            let d = it.next().unwrap().parse().unwrap();
            let h = it.next().unwrap().parse().unwrap();
            let v = it.next().unwrap().parse().unwrap();
            assert!(h > 0 && h < v && v < (h ^ v));
            all.entry(d).or_default().push([h, v]);
        }
    }
    println!("sets {} loaded {:?}", all.len(), start.elapsed());
    let mut total = 0;
    let mut hist = [0u64; 10];
    let mut top = 0;
    let mut nonzero = 0;
    let mut live = Vec::new();
    for (d, mut planes) in all {
        planes.sort_unstable();
        planes.dedup();
        let mut rows = Vec::new();
        let mut s = d;
        while s != 0 {
            if let Some(rs) = b.get(&s) {
                for &r in rs {
                    rows.push((r, word(s)))
                }
            }
            s = (s - 1) & d;
        }
        let mut adj: HashMap<u32, Vec<(u32, usize)>> = HashMap::new();
        let mut data = Vec::new();
        'plane: for [h, v] in planes {
            let mut eq = [0u32; 4];
            let mut label = 0;
            for &(r, w) in &rows {
                if dot(h, r) | dot(v, r) != 0 {
                    continue;
                }
                let k = (dot(h, r & 4095) + 2 * dot(v, r & 4095)) as usize;
                if k == 0 || (eq[k] != 0 && eq[k] != w) {
                    continue 'plane;
                }
                eq[k] = w;
                if label == 0 {
                    label = w
                } else if label != w {
                    label = 4096;
                }
            }
            if eq[1] != 0 && eq[2] != 0 && eq[3] != 0 && eq[1] ^ eq[2] != eq[3] {
                continue 'plane;
            }
            if label == 4096 {
                hist[9] += 1
            }
            let id = data.len();
            data.push(label);
            for (i, j) in [(h, v), (h, h ^ v), (v, h ^ v)] {
                adj.entry(i).or_default().push((j, id));
                adj.entry(j).or_default().push((i, id));
            }
            total += 1;
            if label != 0 {
                nonzero += 1;
            }
        }
        top = top.max(data.len());
        for (&i, adj_i) in &adj {
            let less = |k| (adj[&k].len(), k) < (adj_i.len(), i);
            let mut paths: HashMap<u32, Vec<(u32, usize, usize)>> = HashMap::new();
            for &(k, p) in adj_i {
                if !less(k) {
                    continue;
                }
                for &(h, q) in &adj[&k] {
                    if h == i || !less(h) {
                        continue;
                    }
                    let prev = paths.entry(h).or_default();
                    for &(j, u, w) in prev.iter() {
                        hist[0] += 1;
                        let ids = [p, q, u, w];
                        let label = ids.iter().map(|&idx| data[idx]).max().unwrap();
                        if label == 0 {
                            hist[1] += 1;
                            continue;
                        }
                        let multi = label == 4096
                            || ids.iter().any(|&idx| data[idx] != 0 && data[idx] != label);
                        hist[2 + multi as usize] += 1;
                        let mut eq = [0u64; 24];
                        let mut add = |r: u32, w: u32| {
                            if dot(i, r) * dot(h, r) | dot(k, r) * dot(j, r) != 0 {
                                return true;
                            }
                            let mut row = ((r as u64) << 12) | w as u64;
                            while row > 4095 {
                                let p = (51 - row.leading_zeros()) as usize;
                                if eq[p] == 0 {
                                    eq[p] = row;
                                    return true;
                                }
                                row ^= eq[p];
                            }
                            row == 0
                        };
                        if !rows.iter().all(|&(r, w)| add(r, w))
                            || !(1..4096).all(|x| add(x, 0) && add(x << 12, 0))
                        {
                            continue;
                        }
                        hist[4 + multi as usize] += 1;
                        let opts = eq.to_vec();
                        let mut forms = [i.min(h), i.max(h), k.min(j), k.max(j)];
                        if forms[2] < forms[0] {
                            forms.rotate_left(2);
                        }

                        live.push((d, forms, label, opts));
                    }
                    prev.push((k, p, q));
                }
            }
        }
    }
    println!(
        "time {:?} planes {total} nonzero {nonzero} largest {top} hist {hist:?}",
        start.elapsed()
    );
    live.sort_unstable();
    use std::io::Write;
    let mut f =
        std::io::BufWriter::with_capacity(1 << 20, std::fs::File::create("joined.txt").unwrap());
    for (d, [a, b, c, e], label, opts) in live {
        write!(f, "{d} {a} {b} {c} {e} {label}").unwrap();
        for l in opts {
            write!(f, " {l}").unwrap()
        }
        writeln!(f).unwrap();
    }
}
fn dot(x: u32, y: u32) -> u32 {
    (x & y).count_ones() & 1
}
const W: [u32; 42] = [
    1, 2, 3, 4, 8, 12, 16, 32, 48, 64, 128, 192, 256, 512, 768, 1024, 2048, 3072, 3437, 1718, 3035,
    4059, 1389, 2742, 3444, 1688, 3052, 1093, 2186, 3279, 1534, 2647, 4009, 1957, 2554, 3679, 1244,
    2148, 3256, 743, 889, 414,
];
fn word(mut s: u64) -> u32 {
    let mut a = 0;
    while s != 0 {
        a ^= W[s.trailing_zeros() as usize];
        s &= s - 1;
    }
    a
}
```
