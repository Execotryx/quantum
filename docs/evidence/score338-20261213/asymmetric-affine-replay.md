# Replay for asymmetric suffixes and affine corrections

Created 14-12-2026-04-52-38, Asia/Qyzylorda. [Report](../../dqi-asymmetric-affine-14-12-2026-04-52-38.md) · [Run data](asymmetric-affine.json) · [Affine enumeration](asymmetric-affine-planes.md)

Run Python blocks from the repository root with Python 3.13 or newer and assertions enabled. For the Rust blocks use a separate temporary Cargo binary (edition 2024, no dependencies). Each named block is a complete main.rs. Run cargo check and use release builds. Output lines can arrive in any order. Sort by the first integer for comparison. None of these checks require the native verifier.

## Record format

The parent indices refer to zero-based positions in joint-four-to-two.json → asymmetric. Each counts entry gives groups, representatives and choices per layout. The remaining list gives the first parent index of each surviving group and its minimum nonlinear depth. The six actual indices in a group are recorded under depth. Each depth row contains omissions, retained triple, indices, total orbit weight, five singleton ranks per orientation (three old and two new), and the terminal tests. The last field holds first index, terminal pool size, missing singleton count, deletion rank, depth-three counts (nodes and incompatible children), depth-four counts (terminal and penultimate nodes), and the first relaxed terminal/penultimate pair or null for exhaustion.

The four Rust runs retain stdout. Columns are parent index, inconclusive flag, partial shift trial counter, accepted states by suffix size including the empty set, and the stack on termination. The ordinary runs append the triple's indicator mask. A stack lists gates last first with two bits per later destination in that order. An attempted trial beyond the allowance sets the inconclusive flag. In the ordinary runs, stopping when the necessary label span becomes available would also be inconclusive. Counts of states from capped runs are partial.

## Depth tests and input preparation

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
def solve(g,w,L):
    active=[k for k in range(42) if k not in g+w]
    sub=[0]
    for j in g:sub+=[r|1<<j for r in sub]
    @cache
    def rows0(m):
        return list(rows00(m))
    def rows00(m):
        for s in sub:
            if any(not ((C[x]|C[y]) & (7<<w[0])) for x,y in B.get(s|m,())):
                yield act(out,s|m)
    T={}
    for k in active:
        A=set(rows0(1<<k))
        if len(A)<=1:T[k]=next(iter(A),None)
    D=basis(out[j] for j in g)
    constraints={}
    for k,j in itertools.combinations(T,2):
        constraints[k,j]=list(rows0(1<<k|1<<j))

    stats=[0,0,0]
    def visit(K,avail,G):
        stats[0]+=1
        vals=[v&4095 for v in G]
        if rk(vals+D)-rk(vals)<=len(K)-len(G):
            stats[2]+=1
            return K
        V=vals+[T[k] for k in avail if T[k]!=None]
        if rk(V+D)-rk(V)>len(K)-len(G)+sum(T[k]==None for k in avail):return
        for p,k in enumerate(avail):
            W=list(G)
            if T[k]!=None:W.append((4096<<k)|T[k])
            for j in K:
                W.extend((4096<<k)|(4096<<j)|v for v in constraints[j,k])
            W=basis(W)
            if W and min(W)<4096:
                stats[1]+=1
                continue
            r=visit(K+[k],avail[p+1:],W)
            if r:return r
    result=visit([],list(T),[])
    assert result is None
    d4stat=[0,0]
    X={}
    for k in active:
        X[k]=[((C[x]|(C[y]<<42)),act(out,s|1<<k)) for s in sub for a,b in B.get(s|1<<k,()) if not (C[a]|C[b])&(7<<w[0]) for x,y in ((a,b),(b,a))]
    def before(K,G):
        vals=[v&4095 for v in G]
        pfree=len(K)-len(G)
        cand=[]
        mask=sum((1<<j)|(1<<(j+42)) for j in K)
        for j in active:
            if j in K:continue
            a=rows0(1<<j) + [v for k in K for v in rows0(1<<j|1<<k)]
            if rk(vals+[v^a[0] for v in a])-rk(vals)>pfree:continue
            if any(v<4096 for v in basis((((x&mask)|(1<<84))<<12)|y for x,y in X[j])):continue
            cand.append((j,[(4096<<j)|v for v in a]))
        def pen(P,avail,H):
            d4stat[1]+=1
            W=vals+[v for v in H if v<4096]
            if rk(W)-rk(vals)>pfree:return
            V=vals+[v&4095 for v in H]
            free=pfree-(rk(W)-rk(vals))+len(P)-sum(v>=4096 for v in H)
            if rk(V+D)-rk(V)<=free:return P
            V.extend(a[0]&4095 for j,a in avail if a)
            if rk(V+D)-rk(V)>free+sum(not a for j,a in avail):return
            for pos,(j,a) in enumerate(avail):
                A=H+a+[(4096<<j)|(4096<<k)|v for k in P for v in rows0(1<<j|1<<k)]
                result=pen(P+[j],avail[pos+1:],basis(A))
                if result is not None:return result
        return pen([],cand,[])
    def visit(K,avail,G):
        d4stat[0]+=1
        if d4stat[0]>4000 or d4stat[1]>30000:return "cap"
        if K:
            ans=before(K,G)
            if ans is not None:return [K,ans]
        for p,k in enumerate(avail):
            W=list(G)
            if T[k]!=None:W.append((4096<<k)|T[k])
            for j in K:
                W.extend((4096<<k)|(4096<<j)|v for v in constraints[j,k])
            W=basis(W)
            if W and min(W)<4096:continue
            r=visit(K+[k],avail[p+1:],W)
            if r:return r
    result=visit([],list(T),[])
    return [L[0][0],len(T),sum(T[k]==None for k in T),len(D),stats[:2],d4stat,result]
results=[]
for (g,w),L in groups.items():
    R=check(g,w,L)
    results.append([g,w,[i for i,z,n in L],sum(n for i,z,n in L),R,solve(g,w,L)])
assert all(r[-1][-1]!='cap' for r in results)

E=json.loads((D/'asymmetric-affine.json').read_text())
assert json.loads(json.dumps(results))==E["depth"]
from tempfile import mkdtemp
Q=Path(mkdtemp())
print(Q)
for name,ids in [('all',set(i for i,g,z,n in cases)),('extra',{int(row.split()[0]) for row in E['continued']})]:
    (Q/name).mkdir()
    with (Q/name/'data').open('w') as f:
        print(*t,*out,file=f)
        for i,g,z,n in cases:
            if i in ids:print(i,sum(1<<j for j in g),*z,file=f)
```

## Independent singleton collisions

Continue after the preceding block. This tests eight specified groups in the filtered order, without any ordering search.

```python
def collision(g,z):
    sub=[0]
    for j in g:sub+=[r|1<<j for r in sub]
    S={k:[(r,act(out,m)) for s in sub if (m:=s|((1<<k)&((1<<42)-1))) in B for a,b in B[m] for r in (a<<12|b,b<<12|a) if pats(z,r)==(1<<k)>>42] for k in range(44) if k not in g}
    def can(k,coords):
        H={}
        for x,y in S[k]:
            v=transpose(coords,x)
            if H.setdefault(v,y)!=y:return False
        return True
    T=[k for k in S if can(k,z)]
    assert len(T)==4 and max(T)<42
    f=z+tuple(x for j in T for x in (t[j],t[j]<<12))
    assert not any(can(k,f) for k in S if k not in T)
    return T
for j in (5,6,68,191,241,242,299,312):
    print(j,{tuple(collision(g,z)) for i,g,z,n in cases[6*j:6*j+6]})
```

## Ordered suffix runs

Use the first binary in the all directory with arguments `8 400000 1 7` and in extra with `8 1000000 1 6`. Compare with initial and continued respectively. Arguments give stopping length, trial allowance, stride and threads. The continuation contains all six orientations for each of ten groups selected for follow-up from a preliminary run. All exact exclusions use full enumeration up to an empty frontier.

## Exact suffix

```rust
use std::collections::HashMap;
const TOP: u64 = (1 << 42) - 1;
#[derive(Clone, Copy, Debug)]
struct Row {
    x: u64,
    y: u64,
    res: u32,
}
type Bank = HashMap<u64, Vec<Row>>;
#[derive(Clone, Copy, Debug, Default)]
struct Basis {
    b: [u32; 32],
}
impl Basis {
    fn relax(&mut self, mut r: u32, free: &mut usize, limit: usize) -> bool {
        while r != 0 {
            let p = r.ilog2() as usize;
            if self.b[p] == 0 {
                if p < 12 {
                    *free += 1;
                    if *free > limit {
                        return false;
                    }
                }
                self.b[p] = r;
                break;
            }
            r ^= self.b[p]
        }
        true
    }
}
struct Run<'a> {
    raw: &'a Bank,
    sub: Vec<u64>,
    mix: [(u64, u64); 4],
    cache: Bank,
    choices: HashMap<(u64, usize), u64>,
    stats: [usize; 16],
    total: usize,
    cap: usize,
    depth: usize,
}
fn dot(a: u32, b: u32) -> u32 {
    (a & b).count_ones() & 1
}
fn bit(a: u64, i: usize) -> u32 {
    ((a >> i) & 1) as u32
}
impl Run<'_> {
    fn rows(&mut self, m: u64) -> &[Row] {
        self.cache.entry(m).or_insert_with(|| {
            let mut bank = Vec::new();
            for &s in &self.sub {
                if let Some(a) = self.raw.get(&(s | (m & TOP))) {
                    for &Row { x, y, res } in a {
                        let mut q = 0;
                        for (j, &(a, b)) in self.mix.iter().enumerate() {
                            q |= (((a & x).count_ones() ^ (b & y).count_ones()) & 1) << j;
                        }
                        if ((q & 3 == 3) as u64 + 2 * ((q & 12 == 12) as u64)) != m >> 42 {
                            continue;
                        }
                        let l = x & TOP | ((q as u64 & 1) << 42) | ((q as u64 & 4) << 41);
                        let r = y & TOP | ((q as u64 & 2) << 41) | ((q as u64 & 8) << 40);
                        bank.push(Row {
                            x: l,
                            y: r,
                            res: res | (q << 12),
                        })
                    }
                }
            }
            bank
        })
    }
    fn grow(
        &mut self,
        s: &mut Vec<(usize, u32)>,
        rem: u64,
        roots: u32,
        h: Basis,
        k: usize,
        needed: u32,
        shift: u32,
        m: usize,
        test: &[(u32, u32)],
    ) -> bool {
        let n = s.len();
        if m == 0 {
            let mut nextr = 1 << n;
            for i in 0..n {
                if shift >> (2 * i) & 3 == 0 {
                    nextr |= roots & (1 << i)
                }
            }
            s.push((k, shift));
            if self.dfs(s, rem & !(1 << k), nextr, h) {
                return true;
            }
            s.pop();
            return false;
        }
        let i = m - 1;
        let mask = !(((1u32 << i) - 1) << 16);
        let mut base = Basis::default();
        let mut free = 0;
        for &v in &h.b[12..16 + n] {
            if v != 0 && !base.relax(v & mask, &mut free, i) {
                return false;
            }
        }
        let mut rtest = Vec::with_capacity(test.len());
        'opt: for pair in ((needed >> (2 * i)) & 1)..4u32 {
            self.total += 1;
            if self.total > self.cap {
                return true;
            }
            let mut rank = base;
            let mut f = free;
            rtest.clear();
            for &(u, r) in test {
                let yes = ((u >> (2 * i)) & 3) ^ pair == 3;
                let t = if yes { r | 1 << (16 + i) } else { r };
                if !rank.relax(t, &mut f, i) {
                    continue 'opt;
                }
                rtest.push((if yes { u ^ s[i].1 } else { u }, t))
            }
            let next = if i == 0 { rank } else { h };
            if self.grow(
                s,
                rem,
                roots,
                next,
                k,
                needed,
                shift | (pair << (2 * i)),
                i,
                &rtest,
            ) {
                return true;
            }
        }
        false
    }
    fn dfs(&mut self, s: &mut Vec<(usize, u32)>, rem: u64, roots: u32, h: Basis) -> bool {
        let n = s.len();
        self.stats[n] += 1;
        if n >= self.depth || self.total > self.cap {
            return true;
        }
        let used = s.iter().fold(0u64, |m, (i, _)| m | 1 << i);
        let tag = (used, h.b[12..16].iter().filter(|&&v| v != 0).count());
        let mut opts = *self.choices.entry(tag).or_insert(rem);
        while opts != 0 {
            let k = opts.trailing_zeros() as usize;
            opts &= opts - 1;
            let mut test = Vec::<(u32, u32)>::new();
            let mut needed = 0;
            for (i, &(j, _)) in s.iter().enumerate() {
                if j < k && roots >> i & 1 != 0 {
                    needed |= 1 << (2 * i)
                }
            }
            let mut rank = Basis::default();
            let mut free = 0;
            for &v in &h.b[12..16 + n] {
                if v != 0 {
                    assert!(rank.relax(v & 65535, &mut free, n))
                }
            }
            let mut invalid = false;
            let mut w = 0;
            loop {
                for &Row { x, y, res } in self.rows(w | 1 << k) {
                    let mut u = 0;
                    for (i, &(j, _)) in s.iter().enumerate() {
                        u |= (bit(x, j) + 2 * bit(y, j)) << (2 * i)
                    }
                    let v = res | 1 << (16 + n);
                    test.push((u, v));
                    if !rank.relax(v, &mut free, n) {
                        invalid = true;
                        break;
                    }
                }
                if invalid || w == used {
                    break;
                }
                w = w.wrapping_sub(used) & used;
            }
            if invalid {
                *self.choices.get_mut(&tag).unwrap() &= !(1 << k);
                continue;
            }
            let next = if n == 0 { rank } else { h };
            if self.grow(s, rem, roots, next, k, needed, 0, n, &test) {
                return true;
            }
        }
        false
    }
}
fn main() {
    let data = std::fs::read_to_string("data").unwrap();
    let mut d = data.split_whitespace().map(|s| s.parse::<u64>().unwrap());
    let t: Vec<_> = d.by_ref().take(42).collect();
    let out: Vec<_> = d.by_ref().take(42).collect();
    let codes: Vec<u64> = (0..4096)
        .map(|x| {
            t.iter()
                .enumerate()
                .map(|(i, &v)| (dot(x, v as u32) as u64) << i)
                .sum()
        })
        .collect();
    let mut raw = Bank::new();
    for &x in &codes {
        for &y in &codes {
            let mut s = x & y;
            if s.count_ones() > 5 {
                continue;
            }
            let mut res = 0;
            while s != 0 {
                res ^= out[s.trailing_zeros() as usize] as u32;
                s &= s - 1;
            }
            raw.entry(x & y).or_default().push(Row { x, y, res });
        }
    }
    let args: Vec<_> = std::env::args()
        .skip(1)
        .map(|s| s.parse::<usize>().unwrap())
        .collect();
    let jobs: Vec<_> = d.collect();
    let raw = &raw;
    std::thread::scope(|sc| {
        for id in 0..args[3] {
            let jobs = &jobs;
            let t = &t;
            let args = &args;
            sc.spawn(move || {
                for j in jobs.chunks(6).step_by(args[2]).skip(id).step_by(args[3]) {
                    let mut sub = vec![0];
                    let mut g = j[1];
                    while g != 0 {
                        let a = g & g.wrapping_neg();
                        g ^= a;
                        sub.extend_from_within(..);
                        let m = sub.len() / 2;
                        for x in &mut sub[m..] {
                            *x |= a
                        }
                    }
                    let mut mix = [(0, 0); 4];
                    for (i, v) in j[2..].iter().enumerate() {
                        mix[i] = (
                            1 << t.iter().position(|a| *a == v >> 12).unwrap(),
                            1 << t.iter().position(|a| *a == v & 4095).unwrap(),
                        );
                    }
                    let mut r = Run {
                        raw,
                        sub,
                        mix,
                        cache: Bank::new(),
                        choices: HashMap::new(),
                        stats: [0; 16],
                        total: 0,
                        depth: args[0],
                        cap: args[1],
                    };
                    let mut path = Vec::new();
                    let found = r.dfs(&mut path, ((1 << 44) - 1) & !j[1], 0, Basis::default());
                    println!(
                        "{} {} {} {:?} {:?}",
                        j[0],
                        found,
                        r.total,
                        &r.stats[..=args[0]],
                        path
                    );
                }
            });
        }
    });
}
```

## Independent full-shift checks

Run the following Python separately. Expected nonzero state counts for 132, 564, 684 and 876 are [1,5,11,21], [1,4,28], [1,3,14,2] and [1,4,28].

```python
import json,collections,itertools
from pathlib import Path
D=Path('docs/evidence/score338-20261213')
c=json.loads((D/'../dqi-product-audit-20261212/constraints.json').read_text())
t,out=c[0]['terms'],c[2]['terms']
rows=json.loads((D/'joint-four-to-two.json').read_text())['asymmetric']
R=[(i,g,z,m) for i,(g,z,m,b,status,r,tr,ext) in enumerate(rows) if (ext or tr or [0])[-1]]
def dot(x,y):return (x&y).bit_count()&1
def act(M,x):
    y=0
    while x:
        y^=M[(x&-x).bit_length()-1]
        x&=x-1
    return y
def basis(rows):
    p={}
    for x in rows:
        while x and x.bit_length() in p:x^=p[x.bit_length()]
        if x:p[x.bit_length()]=x
    return list(p.values())
def rk(rows):return len(basis(rows))
def frame(z):return tuple(sorted({t.index(v&4095) for v in z}))
def masks(z):return tuple((t.index(v>>12)%3,t.index(v&4095)%3) for v in z)
C=[sum(dot(x,u)<<i for i,u in enumerate(t)) for x in range(4096)]
B=collections.defaultdict(list)
for x,u in enumerate(C[1:],1):
    for y in range(1,x+1):
        v=u&C[y]
        if v.bit_count()<=5:B[v].append((x,y))
def single(g,z):
    sub=[0]
    for k in g:sub+=[r|1<<k for r in sub]
    F=frame(z)
    M=sum(1<<k for k in F)
    return {k:[(x,y,v) for s in sub for x,y in B.get(s|1<<k,[]) if not ((C[x]|C[y])&M) for v in [act(out,s)]] for k in range(42) if k not in g and k not in F}
def exact(i):
    g,z=rows[i][:2]
    S=[j for j in range(44) if j not in g]
    sub=[0]
    for k in g:sub+=[r|1<<k for r in sub]
    from functools import cache
    @cache
    def inputs(m):
        ans=[]
        for v in sub:
            for x,y in B.get((m&((1<<42)-1))|v,[]):
                for x,y in [(x,y),(y,x)]:
                    q=sum(dot((x<<12)|y,u)<<j for j,u in enumerate(z))
                    if (q&3==3)+2*(q&12==12)!=m>>42:continue
                    l=C[x]|((q&1)<<42)|((q&4)<<41)
                    r=C[y]|((q&2)<<41)|((q&8)<<40)
                    ans.append((l,r,(q<<12)|act(out,v|(l&r&((1<<42)-1)))))
        return ans
    counts=[0]*8
    def dfs(order,roots,span):
        n=len(order)
        counts[n]+=1
        mask=sum(1<<k for k,_,_ in order)
        for k in S:
            if mask>>k&1:continue
            w=mask
            xx=[]
            while True:
                xx.extend(inputs(w|1<<k))
                if not w:break
                w=(w-1)&mask
            if xx:
                pre=basis([r&65535 for r in span]+[(1<<16)|r for l,b,r in xx])
                if sum(v<4096 for v in pre)>n:continue
            for shifts in itertools.product(range(4),repeat=n):
                u=sum((a&1)<<j for a,(j,_,_) in zip(shifts,order))
                v=sum((a>>1)<<j for a,(j,_,_) in zip(shifts,order))
                if any(j<k and not (u|v)>>j&1 for j in roots):continue
                trial=span
                for l,b,r in xx:
                    l^=u;b^=v;r|=1<<(16+k)
                    for j,w,t in order:
                        if (l&b)>>j&1:
                            r|=1<<(16+j)
                            l^=w;b^=t
                    trial=basis(trial+[r])
                    if any(x<4096 for x in trial):break
                else:
                    dfs([(k,u,v)]+order,{k}|{j for j in roots if not (u|v)>>j&1},trial)
    dfs([],set(),[])
    return counts
B[0]=[(x,0) for x in range(4096)]
for i in [132,564,684,876]:
    print(i,exact(i))

```

## Grouped continuation

Run in all with arguments `9 2500000 9 3`. The third argument now limits original support weight. The key list is the 74 groups still unresolved after continued. For crosscheck repeat with keys [1050,1470,1644], replace the root comparison `j > k` with `j < k` and use `9 6000000 9 3`. Both orders must empty the same frontiers. The assignment trial counts can differ.

## Ordinary suffix

```rust
use std::collections::HashMap;
const TOP: u64 = (1 << 42) - 1;
#[derive(Clone, Copy, Debug)]
struct Row {
    x: u64,
    y: u64,
    res: u32,
}
type Bank = HashMap<u64, Vec<Row>>;
#[derive(Clone, Copy, Debug, Default)]
struct Basis {
    b: [u32; 32],
}
impl Basis {
    fn relax(&mut self, mut r: u32, free: &mut usize, limit: usize) -> bool {
        while r != 0 {
            let p = r.ilog2() as usize;
            if self.b[p] == 0 {
                if p < 12 {
                    *free += 1;
                    if *free > limit {
                        return false;
                    }
                }
                self.b[p] = r;
                break;
            }
            r ^= self.b[p]
        }
        true
    }
}
struct Run<'a> {
    raw: &'a Bank,
    sub: Vec<u64>,
    plane: u64,
    want: Vec<u32>,
    cache: Bank,
    choices: HashMap<(u64, usize), u64>,
    stats: [usize; 16],
    total: usize,
    cap: usize,
    depth: usize,
}
fn dot(a: u32, b: u32) -> u32 {
    (a & b).count_ones() & 1
}
fn bit(a: u64, i: usize) -> u32 {
    ((a >> i) & 1) as u32
}
impl Run<'_> {
    fn rows(&mut self, m: u64) -> &[Row] {
        self.cache.entry(m).or_insert_with(|| {
            let mut bank = Vec::new();
            for &s in &self.sub {
                if let Some(a) = self.raw.get(&(s | (m & TOP))) {
                    for &Row { x, y, res } in a {
                        if (x | y) & self.plane == 0 {
                            bank.push(Row { x, y, res })
                        }
                    }
                }
            }
            bank
        })
    }
    fn grow(
        &mut self,
        s: &mut Vec<(usize, u32)>,
        rem: u64,
        roots: u32,
        h: Basis,
        k: usize,
        needed: u32,
        shift: u32,
        m: usize,
        test: &[(u32, u32)],
    ) -> bool {
        let n = s.len();
        if m == 0 {
            let mut nextr = 1 << n;
            for i in 0..n {
                if shift >> (2 * i) & 3 == 0 {
                    nextr |= roots & (1 << i)
                }
            }
            s.push((k, shift));
            if self.dfs(s, rem & !(1 << k), nextr, h) {
                return true;
            }
            s.pop();
            return false;
        }
        let i = m - 1;
        let mask = !(((1u32 << i) - 1) << 16);
        let mut base = Basis::default();
        let mut free = 0;
        for &v in &h.b[12..16 + n] {
            if v != 0 && !base.relax(v & mask, &mut free, i) {
                return false;
            }
        }
        let mut rtest = Vec::with_capacity(test.len());
        'opt: for pair in ((needed >> (2 * i)) & 1)..4u32 {
            self.total += 1;
            if self.total > self.cap {
                return true;
            }
            let mut rank = base;
            let mut f = free;
            rtest.clear();
            for &(u, r) in test {
                let yes = ((u >> (2 * i)) & 3) ^ pair == 3;
                let t = if yes { r | 1 << (16 + i) } else { r };
                if !rank.relax(t, &mut f, i) {
                    continue 'opt;
                }
                rtest.push((if yes { u ^ s[i].1 } else { u }, t))
            }
            let next = if i == 0 { rank } else { h };
            if self.grow(
                s,
                rem,
                roots,
                next,
                k,
                needed,
                shift | (pair << (2 * i)),
                i,
                &rtest,
            ) {
                return true;
            }
        }
        false
    }
    fn dfs(&mut self, s: &mut Vec<(usize, u32)>, rem: u64, roots: u32, h: Basis) -> bool {
        let n = s.len();
        self.stats[n] += 1;
        if n >= self.depth || self.total > self.cap {
            return true;
        }
        let used = s.iter().fold(0u64, |m, (i, _)| m | 1 << i);
        let mut goal = Basis::default();
        let mut nf = 0;
        let mut budget = n - h.b[16..16 + n].iter().filter(|&&r| r != 0).count();
        for r in &h.b[16..16 + n] {
            goal.relax(r & 4095, &mut nf, n);
        }
        budget += nf;
        if self.want.iter().all(|&r| goal.relax(r, &mut nf, budget)) {
            return true;
        }
        let tag = (used, h.b[12..16].iter().filter(|&&v| v != 0).count());
        let mut opts = *self.choices.entry(tag).or_insert(rem);
        while opts != 0 {
            let k = opts.trailing_zeros() as usize;
            opts &= opts - 1;
            let mut test = Vec::<(u32, u32)>::new();
            let mut needed = 0;
            for (i, &(j, _)) in s.iter().enumerate() {
                if j > k && roots >> i & 1 != 0 {
                    needed |= 1 << (2 * i)
                }
            }
            let mut rank = Basis::default();
            let mut free = 0;
            for &v in &h.b[12..16 + n] {
                if v != 0 {
                    assert!(rank.relax(v & 65535, &mut free, n))
                }
            }
            let mut invalid = false;
            let mut w = 0;
            loop {
                for &Row { x, y, res } in self.rows(w | 1 << k) {
                    let mut u = 0;
                    for (i, &(j, _)) in s.iter().enumerate() {
                        u |= (bit(x, j) + 2 * bit(y, j)) << (2 * i)
                    }
                    let v = res | 1 << (16 + n);
                    test.push((u, v));
                    if !rank.relax(v, &mut free, n) {
                        invalid = true;
                        break;
                    }
                }
                if invalid || w == used {
                    break;
                }
                w = w.wrapping_sub(used) & used;
            }
            if invalid {
                *self.choices.get_mut(&tag).unwrap() &= !(1 << k);
                continue;
            }
            let next = if n == 0 { rank } else { h };
            if self.grow(s, rem, roots, next, k, needed, 0, n, &test) {
                return true;
            }
        }
        false
    }
}
fn main() {
    let data = std::fs::read_to_string("data").unwrap();
    let mut d = data.split_whitespace().map(|s| s.parse::<u64>().unwrap());
    let t: Vec<_> = d.by_ref().take(42).collect();
    let out: Vec<_> = d.by_ref().take(42).collect();
    let codes: Vec<u64> = (0..4096)
        .map(|x| {
            t.iter()
                .enumerate()
                .map(|(i, &v)| (dot(x, v as u32) as u64) << i)
                .sum()
        })
        .collect();
    let args: Vec<_> = std::env::args()
        .skip(1)
        .map(|s| s.parse::<usize>().unwrap())
        .collect();
    let jobs: Vec<_> = d.collect();
    let codes = &codes;
    let out = &out;
    std::thread::scope(|sc| {
        for id in 0..args[3] {
            let jobs = &jobs;
            let t = &t;
            let args = &args;
            sc.spawn(move || {
                let mut raw = Bank::new();
                let mut frame = 0u64;
                let keys = [
                    558, 618, 630, 654, 954, 1050, 1068, 1080, 1098, 1224, 1248, 1266, 1272, 1278,
                    1296, 1314, 1320, 1326, 1338, 1344, 1350, 1356, 1368, 1380, 1386, 1398, 1410,
                    1416, 1422, 1428, 1458, 1464, 1470, 1476, 1644, 1752, 1770, 1782, 1788, 1794,
                    1830, 1848, 1854, 1908, 1944, 1950, 2016, 2664, 2682, 2694, 2706, 2742, 2040,
                    2046, 2070, 2094, 2100, 2106, 2130, 2136, 2142, 2148, 2154, 2160, 2166, 2172,
                    2214, 2220, 2226, 2244, 2256, 2262, 2268, 2280,
                ];
                for &key in keys.iter().skip(id).step_by(args[3]) {
                    let j = jobs.chunks(6).find(|j| j[0] == key).unwrap();
                    let mut sub = vec![0];
                    let mut g = j[1];
                    while g != 0 {
                        let a = g & g.wrapping_neg();
                        g ^= a;
                        sub.extend_from_within(..);
                        let m = sub.len() / 2;
                        for x in &mut sub[m..] {
                            *x |= a
                        }
                    }
                    let mut mix = [(0, 0); 4];
                    for (i, v) in j[2..].iter().enumerate() {
                        mix[i] = (
                            1 << t.iter().position(|a| *a == v >> 12).unwrap(),
                            1 << t.iter().position(|a| *a == v & 4095).unwrap(),
                        );
                    }
                    let plane = mix.iter().fold(0u64, |m, &(a, b)| m | a | b);
                    assert_eq!(plane.count_ones(), 3);
                    let want = (0..42)
                        .filter(|&i| (j[1] >> i) & 1 == 1)
                        .map(|i| out[i] as u32)
                        .collect();
                    if frame != plane {
                        frame = plane;
                        raw.clear();
                        let pool = codes
                            .iter()
                            .copied()
                            .filter(|x| x & plane == 0)
                            .collect::<Vec<_>>();
                        assert_eq!(pool.len(), 1024);
                        for &x in &pool {
                            for &y in &pool {
                                let mut s = x & y;
                                if s.count_ones() > args[2] as u32 {
                                    continue;
                                }
                                let mut res = 0;
                                while s != 0 {
                                    res ^= out[s.trailing_zeros() as usize] as u32;
                                    s &= s - 1;
                                }
                                raw.entry(x & y).or_default().push(Row { x, y, res });
                            }
                        }
                    }
                    let mut r = Run {
                        raw: &raw,
                        sub,
                        plane,
                        want,
                        cache: Bank::new(),
                        choices: HashMap::new(),
                        stats: [0; 16],
                        total: 0,
                        depth: args[0],
                        cap: args[1],
                    };
                    let rem = TOP & !(plane | j[1]);
                    let mut path = Vec::new();
                    let found = r.dfs(&mut path, rem, 0, Basis::default());
                    let prefix = plane;
                    println!(
                        "{} {} {} {:?} {:?} {:?}",
                        j[0],
                        found,
                        r.total,
                        &r.stats[..=args[0]],
                        path,
                        prefix
                    );
                }
            });
        }
    });
}
```
