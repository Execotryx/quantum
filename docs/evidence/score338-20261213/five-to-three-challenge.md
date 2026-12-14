# Replaying the five-to-three challenge

Created 14-12-2026-05-49-28 in Asia/Qyzylorda. [Investigation](../../dqi-five-to-three-14-12-2026-05-49-28.md) · [Decision ledger](five-to-three-challenge.tsv) · [Parent pilot](five-to-three-pilot.md)

Use the first block at the checkout root with Python 3.13, assertions enabled, and a native Linux Rust toolchain supporting edition 2024. It reads the pinned pilot source, verifies the original inputs, rebuilds the queue, compiles the second block, and checks the ledger in both orders. No package downloads or salts are needed. The recorded runs used Python 3.13 under Ubuntu-Quantum-E and Rust 1.96 targeting x86_64-unknown-linux-musl with rust-lld. The work directory is printed for inspection. A full scan uses four local workers. This is a separate necessary-condition experiment. It does not perform the registered campaign, synthesis or certification.

## Ledger conventions

Each row identifies one orbit in lexicographic order, with zero-based indices and weight three per layout. The three codes in ranks follow the replacement indices in ascending order. Read a code as ten times the affine residual rank plus the private demand rank. For example 1 means ranks zero and one. The pilot column preserves −1 for an unobserved class at a stall. The current missing column always records a bit mask of unobserved ordinary gates, even if the pilot reached rank 12.

The active mask records sources outside the initial terminal set whose equations still work in the relaxation. Bits 42–44 denote replacements. The destinations mask is the union granted to ordinary sources in that set. Dimensions lists the resulting span ranks by iteration. A full span or an admitted outside source keeps the result open. A fixed point below 12 with no outside source excludes an orbit if every ordinary gate was observed. With a missing class it establishes only the needs-input condition in the report.

Middle and terminal are the three-layer rejection flags for an unobserved gate in the first two layers or the final layer. Without a missing class the flags repeat the same test. A value of 1 means rejected, 0 is inconclusive and −1 means the test skipped multiple unobserved gates. Work counters can differ on reversal and are omitted from the ledger. Decisions, ranks and masks must match.

## Reproduction driver

```python
import tempfile,subprocess
from pathlib import Path
root=Path(tempfile.mkdtemp(prefix="five-three-"))
print("Replay directory",root)
import json,hashlib
D=Path('docs/evidence/score338-20261213')
plan=json.loads(Path('openspec/changes/screen-dqi-five-to-three/inputs.json').read_text())
for k,d in plan['sha256'].items(): assert hashlib.sha256(Path(k).read_bytes()).hexdigest()==d,k
pilot=(D/'five-to-three-pilot.md').read_text()
body=pilot.split('```python\n')[1].split('\n```')[0]
exec(body[:body.rindex('print(json.dumps')])
assert json.loads(json.dumps([run_dict(bins),[count,dig.hexdigest(),[[k,seen[k],examples[k]] for k in sorted(seen)]]]))==json.loads((D/'five-to-three-pilot.json').read_text())
queue=sorted((g,q) for g,q in pool if (g,q)==min((g,q),rotate(g,q),rotate(*rotate(g,q))))
assert hashlib.sha256(b''.join(bytes(g+q) for g,q in queue)).hexdigest()==plan['queue_sha256']
cal=[queue.index((tuple(v['omit']),tuple(v['triple']))) for v in plan['calibration']]
print('pilot reproduced',len(queue),cal)
with open(root/'data','w') as f:
 print(*t,*out,file=f)
 for i,j,u,v,w,z in P:print(u,w,file=f)
 print(*cal,file=f)
 for g,q in queue:print(*g,*q,file=f)

with open(root/'prior','w') as f:
 for i,(g,q) in enumerate(queue):
    sub=sublist(g)
    d={s:act(out,s) for s in sub}
    a,b,c0=[MX[j] for j in q]
    keep=~(a|b|c0)
    F=[[out[k]^d[s] for s in sub if rows.get(s|1<<k,0)&keep] for k in range(42) if k not in g]
    for x in (a&~(b|c0),b&~(a|c0),c0&~(a|b)):
        assert x
        F.append([0]+[d[s] for s in sub if rows.get(s,0)&x])
    print(i,saturation(F),file=f)
@cache
def label(s): return act(out,s)
@cache
def Zspan(K): return basis(x<<12 for x in range(4096) if K>>x&1)
def red(H,z):
    for u in sorted(H,reverse=True): z=min(z,z^u)
    return z
def test(g,q,k,j,h):
    K=MX[k]&~(MX[j]|MX[h]); E=~(MX[k]|MX[j]|MX[h]); sub=sublist(g)
    G=basis(Zspan(K)+[(x<<12)|label(s) for s in sub for x,y in B.get(s,[]) if K>>(x^y)&1])
    W=[u for u in G if u<4096]
    r=len(W)
    demand=rk(label(m) for m in sub if K&rows.get(m,0))
    assert demand>=1 and r<=demand
    if r==demand:return 10*r+demand
    assert len(G)-r==12 and r+1==demand
    M=[red(G,1<<i) for i in range(12,24)]
    R=[]
    for i in range(42):
        if i in g:continue
        U=set()
        for s in sub:
            m=s|1<<i
            if m not in rows:continue
            if E&rows[m]:U.add(red(W,label(m)))
            if K&rows[m]:U.update(red(W,label(m))^act(M,x) for x,y in B[m] if K>>(x^y)&1)
            if len(U)>1:break
        if not U:
            for v in range(12):R.append(sum((1<<v)<<(12*b) for b in range(12) if t[i]>>b&1))
        if len(U)==1:
            l=U.pop(); R.append(sum(l<<(12*b) for b in range(12) if t[i]>>b&1))
    d=sum(x<<(12*i) for i,x in enumerate(M))
    assert rk(R+[d])>rk(R)
    return 10*r+demand
with open(root/'rank2','w') as f:
 for i,(g,q) in enumerate(queue):
    print(i,*(test(g,q,k,j,h) for k,j,h in itertools.permutations(q) if j<h),file=f)

def read(name):
    lines=(root/name).read_text().splitlines()
    a=sorted(list(map(int,l.translate(str.maketrans('[],','   ')).split())) for l in lines)
    assert [v[0] for v in a]==list(range(len(queue)))
    return a
def ledger():
    forward=read("r1")
    reverse=read("r2")
    ranks=read("rank2")
    pilot=read("prior")
    result=['id\tomit\ttriple\tpilot\tranks\tmissing\tactive\tdestinations\tdimensions\tany_depth\tmiddle\tterminal\tdepth3']
    stats=collections.Counter()
    for i,(g,q) in enumerate(queue):
        rec=forward[i]
        assert rec[:7]+rec[8:]==reverse[i][:7]+reverse[i][8:],i
        idx,t,m,active,reach,mid,sink,_,*dim=rec
        closed=active==0 and dim[-1]<12
        full=closed and m==0
        assert pilot[i][1] in (-1,12) or full
        anydepth='excluded' if full else 'needs-input' if closed else 'open'
        depth='excluded' if mid==sink==1 else 'untested' if mid<0 else 'open'
        assert not full or depth=='excluded'
        stats[(anydepth,depth,m.bit_count())]+=1
        result.append('\t'.join(map(str,[i,','.join(map(str,g)),','.join(map(str,q)),pilot[i][1],','.join(map(str,ranks[i][1:])),m,active,reach,','.join(map(str,dim)),anydepth,mid,sink,depth])))
    print(stats)
    return ('\n'.join(result)+'\n').encode()

src=(D/'five-to-three-challenge.md').read_text().split('```rust\n')[1].split('\n```')[0]
(root/'src').mkdir()
(root/'src/main.rs').write_text(src)
(root/'Cargo.toml').write_text('[package]\nname="audit37"\nversion="0.1.0"\nedition="2024"\n')
def call(*args,**kw):
    subprocess.run(args,check=True,cwd=root,**kw)
call('cargo','check','--all-targets')
call('cargo','build','--release')
binary=str(root/'target/release/audit37')
call(binary,'0','0')
for rev in (0,1):
    with open(root/f'r{rev+1}','w') as f:
        call(binary,str(len(queue)),str(rev),stdout=f)
outbytes=ledger()
assert outbytes==(D/'five-to-three-challenge.tsv').read_text().encode()
print('Replayed',len(queue),'rows',hashlib.sha256(outbytes).hexdigest())
```

## Binary-field checks and traversal

```rust
use std::collections::HashMap;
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
type R = (u64, u64, u128);
struct Bank {
    codes: Vec<u64>,
    mask: Vec<u64>,
    raw: HashMap<u64, Vec<(usize, usize, u64)>>,
}

struct Sys {
    p: [u128; 96],
}
impl Sys {
    fn eq(&mut self, mut v: u128) -> bool {
        while v > 1 {
            let j = 127 - v.leading_zeros() as usize;
            if self.p[j] == 0 {
                self.p[j] = v;
                return true;
            }
            v ^= self.p[j]
        }
        v == 0
    }
    fn possible(&self, size: usize) -> u128 {
        let mut a = 0;
        let mut vars = [0u128; 96];
        vars[0] = 1;
        for j in 1..=size {
            let mut v = self.p[j];
            if v == 0 {
                vars[j] = 1 << j
            } else {
                v ^= 1 << j;
                while v != 0 {
                    let h = v.trailing_zeros() as usize;
                    vars[j] ^= vars[h];
                    v &= v - 1
                }
            }
            if vars[j] != 0 {
                a |= 1 << (j - 1)
            }
        }
        a
    }
}
fn solve(r: &[R], term: u64, missing: u64, lab: &[u128], d: &B) -> Option<u64> {
    if r.is_empty() {
        return Some(term);
    }
    let mut sys = Sys { p: [0; 96] };
    let mut z = [0u128; 12];
    let t = term & !missing;
    let mut valid = 0;
    for j in bits(t) {
        let u = red(lab[j.trailing_zeros() as usize], d);
        if u == 0 {
            continue;
        }
        valid |= j;
        for h in bits(u as u64) {
            z[h.trailing_zeros() as usize] |= j as u128;
        }
    }
    let (a, b, c) = r[0];
    // Eliminate the two free vector coefficients of an unobserved terminal.
    let mut piv = HashMap::<usize, (u64, u64, u128)>::new();
    for &(x, y, v) in &r[1..] {
        let (mut f, mut g, mut u) = (x ^ a, y ^ b, v ^ c);
        loop {
            let h = ((f as u128) | ((g as u128) << 42))
                & ((missing as u128) | ((missing as u128) << 42));
            if h == 0 {
                break;
            }
            let l = h.trailing_zeros() as usize;
            if let Some(&(xx, yy, vv)) = piv.get(&l) {
                f ^= xx;
                g ^= yy;
                u ^= vv
            } else {
                piv.insert(l, (f, g, u));
                f = 0;
                g = 0;
                u = 0;
                break;
            }
        }
        if f == 0 && g == 0 && u == 0 {
            continue;
        }
        u = red(u, d);
        for (j, &m) in z.iter().enumerate() {
            if !sys.eq((((f as u128 & m) | ((g as u128 & m) << 42)) << 1) | (u >> j & 1)) {
                return None;
            }
        }
    }
    let hit = sys.possible(84);
    Some((hit | (hit >> 42)) as u64 & valid | term & t & !valid)
}
fn probe(i: usize, b: &Bank, job: &[usize], rev: bool) {
    let g = job[..5].iter().fold(0u64, |a, &j| a | 1 << j);
    let q = job[5..].iter().fold(0u64, |a, &j| a | 1 << j);
    let top = (1u64 << 42) - 1 - g;
    let mut rr = vec![vec![]; 45];
    for m in std::iter::once(0).chain(subsets(g)) {
        for j in bits(top | 1 << 42) {
            let k = j.trailing_zeros() as usize;
            if let Some(r) = b.raw.get(&(m | (j & top))) {
                for &(x, y, v) in r {
                    let a = b.mask[x ^ y] & q;
                    let h = if k == 42 {
                        if !a.is_power_of_two() {
                            continue;
                        }
                        42 + job[5..].iter().position(|&j| a == 1 << j).unwrap()
                    } else {
                        if a != 0 {
                            continue;
                        }
                        k
                    };
                    rr[h].push((b.codes[x], b.codes[y], v as u128));
                    rr[h].push((b.codes[y], b.codes[x], v as u128));
                }
            }
        }
    }
    let mut ax = [0usize; 3];
    for x in 1..4096 {
        let a = b.mask[x] & q;
        if a.is_power_of_two() {
            let h = job[5..].iter().position(|&j| a == 1 << j).unwrap();
            ax[h] += 1;
            rr[42 + h].push((b.codes[x], 0, 0));
            rr[42 + h].push((0, b.codes[x], 0));
        }
    }
    assert!(ax.iter().all(|&n| n > 0));
    if rev {
        for v in &mut rr {
            v.reverse()
        }
    }
    let mut term = 0;
    let mut missing = 0;
    let mut lab = [0u128; 45];
    for j in bits(top | 7 << 42) {
        let k = j.trailing_zeros() as usize;
        let r = &rr[k];
        if r.is_empty() {
            missing |= j;
            term |= j;
            continue;
        }
        lab[k] = r[0].2;
        if r.iter().all(|p| p.2 == r[0].2) {
            term |= j
        }
    }
    assert_eq!(term >> 42, 0);
    let mut bank = HashMap::<u64, Vec<R>>::new();

    let mut d = B::new();
    let mut hist = vec![];
    let mut reach = 0;
    let mut active = 0;
    // Mode zero checks arbitrary order. Modes one and two test depth three.
    let mut trials = 0;
    let order = |s: u64| {
        let mut v = bits(s).collect::<Vec<_>>();
        if rev {
            v.reverse()
        }
        v
    };
    let mut failures = [-1, -1];
    for mode in 0..3 {
        if mode > 0 && missing.count_ones() > 1 {
            break;
        }
        if mode > 0 {
            failures[mode - 1] = 0;
            d.clear();
        }
        let sink = if mode == 2 { missing } else { 0 };
        let mid = missing ^ sink;
        loop {
            let mut next = d.clone();
            let visible = bits(term & !missing)
                .filter(|j| red(lab[j.trailing_zeros() as usize], &d) != 0)
                .fold(0, |s, j| s | j);
            for p in order((top & !missing) | if mode == 0 { 7 << 42 } else { 0 }) {
                let k = p.trailing_zeros() as usize;
                let r = &rr[k];
                let mut opt = visible & !p;
                if term & p != 0 && opt == 0 {
                    continue;
                }
                let mut extend = |rows: &mut Vec<R>, mask: u64| {
                    let v = bank.entry(mask).or_insert_with(|| {
                        let mut rows = vec![];
                        let target = bits(mask & top)
                            .fold(0u128, |t, h| t ^ lab[h.trailing_zeros() as usize]);
                        let tagged = if mask >> 42 != 0 {
                            1 << job[(mask >> 42).trailing_zeros() as usize + 5]
                        } else {
                            0
                        };
                        for m in std::iter::once(0).chain(subsets(g)) {
                            if let Some(v) = b.raw.get(&(m | (mask & top))) {
                                for &(x, y, u) in v {
                                    if b.mask[x ^ y] & q == tagged {
                                        rows.push((b.codes[x], b.codes[y], u as u128 ^ target));
                                        rows.push((b.codes[y], b.codes[x], u as u128 ^ target));
                                    }
                                }
                            }
                        }
                        if rev {
                            rows.reverse()
                        }
                        rows
                    });
                    let offset = if mask & p != 0 && k < 42 { lab[k] } else { 0 };
                    rows.extend(v.iter().map(|&(x, y, u)| (x, y, u ^ offset)));
                };
                loop {
                    let Some(hit) = solve(r, opt, sink, &lab, &d) else {
                        break;
                    };
                    opt &= hit;
                    let prev = opt;
                    for j in order(prev) {
                        let mut joined = r.clone();
                        extend(&mut joined, p | j);
                        // Condition on p shifting j. Any additional shifted gate h must coexist with j.
                        let mut local = opt;
                        loop {
                            trials += 1;
                            local &= solve(&joined, local, sink, &lab, &d).unwrap_or(0);
                            if local & j == 0 {
                                opt ^= j;
                                break;
                            }
                            let saved = local;
                            for h in order(local ^ j) {
                                let mut together = Vec::new();
                                extend(&mut together, j | h);
                                if together.iter().any(|r| red(r.2, &d) != 0) {
                                    local ^= h;
                                    continue;
                                }
                                let old = joined.len();
                                extend(&mut joined, p | h);
                                extend(&mut joined, p | j | h);
                                trials += 1;
                                if solve(&joined, local, sink, &lab, &d).unwrap_or(0) & (j | h)
                                    != j | h
                                {
                                    local ^= h
                                }
                                joined.truncate(old);
                            }
                            if saved == local {
                                break;
                            }
                        }
                    }

                    if prev == opt {
                        if mode == 0 && term & p == 0 {
                            active |= p;
                        } else {
                            if mode == 0 {
                                reach |= opt;
                            }
                            for l in bits(opt) {
                                add(&mut next, lab[l.trailing_zeros() as usize]);
                            }
                        }
                        break;
                    }
                }
            }
            if mode == 0 {
                hist.push(next.len());
                if active != 0 || next == d || next.len() == 12 {
                    break;
                }
                d = next;
                continue;
            }
            // Project away one extra unknown terminal label only when its span is forced.
            if sink != 0 {
                let limit = next.len() + 1;
                for r in &rr[42..] {
                    let mut v = B::new();
                    for &(x, y, u) in r {
                        let z = 1u128 << 96 | (x as u128) << 54 | (y as u128) << 12 | u;
                        let w = red(z, &v);
                        if w < 4096 {
                            add(&mut next, w);
                        } else {
                            add(&mut v, w);
                        }
                        if next.len() > limit {
                            break;
                        }
                    }
                }
                if next.len() > limit {
                    failures[mode - 1] = 1;
                    break;
                }
                if next.len() < limit {
                    break;
                }
            }
            // Nonconstant projected singleton targets force the gate into layer one.
            let mut eligible = 0;
            for j in bits(top & !missing) {
                let k = j.trailing_zeros() as usize;
                if rr[k].iter().all(|row| red(row.2 ^ lab[k], &next) == 0) {
                    eligible |= j
                }
            }
            for p in bits((7 << 42) | (top & !missing & !eligible)) {
                let r = &rr[p.trailing_zeros() as usize];
                let mut possible = false;
                for h in 0..if mid == 0 { 1 } else { 4 } {
                    let mut strata = [Vec::new(), Vec::new()];
                    for &(x, y, u) in r {
                        let a = x ^ (if h & 1 > 0 { mid } else { 0 });
                        let b = y ^ (if h & 2 > 0 { mid } else { 0 });
                        strata[((a & b & mid) != 0) as usize].push((x, y, u))
                    }
                    if strata
                        .iter()
                        .all(|z| solve(z, eligible, 0, &lab, &next).is_some())
                    {
                        possible = true;
                        break;
                    }
                }
                if !possible {
                    failures[mode - 1] = 1;
                    break;
                }
            }

            break;
        }
    }
    println!(
        "{i} {} {} {active} {reach} {} {} {trials} {hist:?}",
        term.count_ones(),
        missing,
        failures[0],
        failures[1]
    );
}
fn controls() {
    let mut seed = 11937u64;
    let mut random = || {
        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
        seed >> 32
    };
    let mut passes = 0;
    for i in 0..1000 {
        let d = if i % 2 == 0 { vec![4] } else { vec![] };
        let lab = [1u128, 2, 3];
        let hidden = if i % 3 == 0 { 8 } else { 0 };
        let aa = random() & 7;
        let bb = random() & 7;
        let mut r = vec![];
        for _ in 0..2 + i % 7 {
            let x = random() & 15;
            let y = random() & 15;
            let v = bits((x & aa) ^ (y & bb))
                .fold(0u128, |u, z| u ^ lab[z.trailing_zeros() as usize])
                ^ ((x & hidden) >> 3) as u128 * 7;
            r.push((
                x,
                y,
                if i % 5 == 0 {
                    (random() & 7) as u128
                } else {
                    v
                },
            ));
        }
        let mut ans = None;
        for z in 0..64 {
            let mut good = false;
            for h in 0..if hidden != 0 { 64 } else { 1 } {
                let mut u0 = None;
                if r.iter().all(|&(x, y, u)| {
                    let v = bits((x & z & 7) ^ (y & (z >> 3)))
                        .fold(u, |u, z| u ^ lab[z.trailing_zeros() as usize])
                        ^ ((x & hidden) >> 3) as u128 * (h & 7)
                        ^ ((y & hidden) >> 3) as u128 * (h >> 3);
                    let w = red(v, &d);
                    *u0.get_or_insert(w) == w
                }) {
                    good = true;
                    break;
                }
            }
            if good {
                ans = Some(ans.unwrap_or(0) | (z & 7) | (z >> 3))
            }
        }
        assert_eq!(ans, solve(&r, 7, hidden, &lab, &d));
        passes += ans.is_some() as usize;
    }
    eprintln!(
        "Brute controls {passes} feasible, {} inconsistent",
        1000 - passes
    );
}
fn main() {
    controls();
    let t = std::fs::read_to_string("data").unwrap();
    let mut a = t.split_whitespace().map(|s| s.parse::<usize>().unwrap());
    let terms: Vec<_> = a.by_ref().take(42).collect();
    let out: Vec<_> = a.by_ref().take(42).map(|x| x as u64).collect();
    let forms: Vec<_> = a.by_ref().take(108).collect();
    let cal: Vec<_> = a.by_ref().take(12).collect();
    let jobs: Vec<_> = a.collect();
    let codes: Vec<_> = (0usize..4096)
        .map(|x| {
            terms.iter().enumerate().fold(0u64, |c, (i, &t)| {
                c | ((((t & x).count_ones() & 1) as u64) << i)
            })
        })
        .collect();
    let mask: Vec<_> = (0usize..4096)
        .map(|x| {
            forms.chunks(2).enumerate().fold(0u64, |c, (i, t)| {
                c | ((((t[0] & x).count_ones() & (t[1] & x).count_ones() & 1) as u64) << i)
            })
        })
        .collect();
    let mut raw = HashMap::<u64, Vec<(usize, usize, u64)>>::new();
    for x in 1..4096 {
        for y in 1..=x {
            let m = codes[x] & codes[y];
            if m.count_ones() <= 6 {
                let u = bits(m).fold(0, |t, b| t ^ out[b.trailing_zeros() as usize]);
                raw.entry(m).or_default().push((x, y, u));
            }
        }
    }
    let b = Bank { codes, mask, raw };
    let args: Vec<_> = std::env::args()
        .skip(1)
        .map(|x| x.parse::<usize>().unwrap())
        .collect();
    let selected: Vec<usize> = if args[0] == 0 {
        cal
    } else {
        (0..args[0]).collect()
    };
    let nw = if args[0] == 0 { 1 } else { 4 };
    std::thread::scope(|s| {
        for t in 0..nw {
            let b = &b;
            let jobs = &jobs;
            let sel = &selected;
            let rev = args[1] != 0;
            s.spawn(move || {
                for &i in sel.iter().skip(t).step_by(nw) {
                    probe(i, b, &jobs[8 * i..8 * i + 8], rev)
                }
            });
        }
    });
}
```
