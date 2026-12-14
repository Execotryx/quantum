# Exploratory replay instructions

Created 13-12-2026-20-21-02, Asia/Qyzylorda. [Experiment record](challenge40.json). Source revision 18022bac. This appendix preserves the temporary probes used for the challenge. The production replay is unchanged.

## Mixed endpoint test

Copy the crate under `tools/dqi_orbit_replay` to a temporary directory. Apply the following diff to that copy, then use `cargo check` and `cargo build --release`. Use only its binary. Its original unit fixtures refer to the older family. We cross-compiled from Windows for x86_64-unknown-linux-musl with rust-lld. From the project root in Linux, run with the existing frozen Python environment, src and tools on PYTHONPATH and BIN pointing to the resulting executable.

```python
from dqi_orbit41 import *
import subprocess, os
f = FieldTest()
alt = read_json(EVIDENCE/'alternate-frames.json')
ctl = transfer(original(alt["terms"]), alt["frame"], CANONICAL)
words = [str(w) for u,v,z in ctl for w in (map_pair(u,f.reverse), map_pair(v,f.reverse), z)]
subprocess.run([os.environ['BIN'], 'control'], input=' '.join(words), text=True, check=True)
```

For each probe row, set WEIGHT to weight and SECONDS_LIMIT to seconds. Pass start and the three offsets as decimal arguments. For instance, `WEIGHT=14 SECONDS_LIMIT=60 "$BIN" 27 11 85 95`. The first two numeric fields after the status count weight-13 and weight-14 rejections. The rest count visits before pruning at each plane depth. Timeouts vary with machine load. Keep all completed exclusions separate from timeouts.

```diff
--- a/src/main.rs
+++ b/src/main.rs
@@ -121,7 +121,60 @@
     }
 }

+
+// Return the first violated principal rank. Test the latest pair plus earlier active planes.
+struct Tests {
+    probes:Vec<Vec<(u64,u32,usize)>>,
+    pairs:[[u32;2];42],
+    rejected:[u64;2],
+}
+impl Tests {
+ fn new(f:&Field,labels:&[u32])->Self {
+    let mut probes=vec![vec![];labels.len()];
+    let max=env::var("WEIGHT").unwrap_or("14".to_string()).parse::<usize>().unwrap();
+    for s in 1..4096 {
+       let mask=labels.iter().enumerate().filter(|(_,z)|(f.dual[s]&**z).count_ones()%2==1).fold(0u64,|m,(i,_)|m|(1<<i));
+       let w=mask.count_ones() as usize;
+       if (13..=max).contains(&w) {
+         for (i,list) in probes.iter_mut().enumerate() {
+            if mask>>i&1==1 {list.push((mask,f.inv(s as u32),w-12));}
+         }
+       }
+    }
+    for list in &mut probes {list.sort_by_key(|e| e.2);}
+    Self{probes,pairs:[[0;2];42],rejected:[0;2]}
+ }
+ fn accept(&mut self,f:&Field,used:u64,i:usize,u:u32,v:u32)->bool {
+   self.pairs[i]=[u,v];
+   for &(mask,p,k) in &self.probes[i] {
+     let mut others=mask & used & !(1u64<<i);
+     if others.count_ones()<k as u32 {continue}
+     let mut vecs=[u,v,0,0,0,0];
+     for j in 1..=k {
+        let a=others.trailing_zeros() as usize;
+        others&=others-1;
+        vecs[2*j..2*j+2].copy_from_slice(&self.pairs[a]);
+     }
+     let n=2*k+2;
+     let mut basis=[0u8;8];
+     let mut rank=0;
+     for r in 0..n {
+        let mut row=1u8<<(r^1);
+        let b=f.row(vecs[r],p);
+        for c in 0..n {row^=(((b&vecs[c]).count_ones()&1) as u8)<<c;}
+        while row!=0 {
+            let z=row.trailing_zeros() as usize;
+            if basis[z]==0 {basis[z]=row;rank+=1;break;}
+            row^=basis[z];
+        }
+     }
+     if rank>2*k {self.rejected[k-1]+=1;return false}
+   }
+   true
+ }
+}
 struct Check<'a> {
+    tests:Tests, active:Vec<Vec<u32>>, included:u64,
     f: &'a Field,
     edges: Vec<Vec<(u32, usize)>>,
     allowed: Vec<[bool; 4096]>,
@@ -131,15 +184,15 @@
 }
 impl<'a> Check<'a> {
     fn new(f: &'a Field, x: u32, y: u32) -> Self {
-        let mut labels: Vec<_> = (0..39).map(|i| f.exp[105 * i]).collect();
-        labels.extend([x, y]);
+        let mut labels: Vec<_> = (0..39).map(|i| f.exp[[0,x as usize,y as usize][i/13]+315*(i%13)]).collect();
+        if let Some(e) = env::args().nth(4) { labels.push(f.exp[e.parse::<usize>().unwrap()]) }
         let active = f.active(&labels);
         assert!(active[39..].iter().all(Vec::is_empty));
         let mut edges = vec![vec![]; 39];
         let mut allowed = vec![[false; 4096]; 39];
         let mut sizes = vec![0; 39];
         for i in 0..39 {
-            assert!(!active[i].is_empty());
+
             for &p in &active[i] {
                 for j in 0..39 {
                     if i != j && active[j].contains(&p) {
@@ -159,11 +212,12 @@
         }
         Self {
             f,
+            tests:Tests::new(f,&labels), included:(0..39).filter(|&i|!active[i].is_empty()).fold(0u64,|a,i|a|(1u64<<i)),active,
             edges,
             allowed,
             sizes,
             visits: [0; 40],
-            until: Instant::now() + Duration::from_secs(300),
+            until: Instant::now() + Duration::from_secs(env::var("SECONDS_LIMIT").unwrap_or("8".to_string()).parse().unwrap()),
         }
     }

@@ -175,8 +229,9 @@
         u: u32,
         v: u32,
     ) -> Result<(), &'static str> {
-        let depth = 39 - free.count_ones() as usize;
+        let depth = (self.included.count_ones() - free.count_ones()) as usize;
         self.visits[depth] += 1;
+        if !self.tests.accept(self.f,self.included ^ free,i,u,v){return Ok(())}
         if free == 0 {
             return Err("compatible");
         }
@@ -197,8 +252,33 @@
             .filter(|j| free >> j & 1 == 1)
             .min_by_key(|&j| (spaces[j].dim, self.sizes[j], j))
             .unwrap();
-        if spaces[k].dim > 12 {
+        if spaces[k].dim > 16 {
             return Err("dimension_limit");
+        }
+        if spaces[k].dim >= 8 {
+            let left=spaces[k];
+            // affine coset for partner by intersecting each trace equation
+            for a in left.values().into_iter().skip(1) {
+                let mut right=left;
+                let mut base=0u32;
+                let mut ok=true;
+                for &p in &self.active[k] {
+                    let row=self.f.row(a,p);
+                    if (base&row).count_ones()%2==0 {
+                       if let Some(&pivot)=right.cols[..right.dim].iter().find(|&&x|(x&row).count_ones()%2==1){base^=pivot;}else{ok=false;break}
+                    }
+                    right.restrict(row);
+                }
+                if !ok {continue}
+                for off in right.values(){
+                    let b=base^off;
+                    if a<b && b<(a^b) {
+                        debug_assert!(self.allowed[k][self.f.bracket(a,b) as usize]);
+                        self.extend(spaces,free^(1<<k),k,a,b)?;
+                    }
+                }
+            }
+            return Ok(())
         }
         let elems = spaces[k].values();
         for (pos, &a) in elems.iter().enumerate().skip(1) {
@@ -215,7 +295,7 @@
             if self.allowed[i][g] {
                 self.extend(
                     [Space::new(); 39],
-                    ((1 << 39) - 1) ^ (1 << i),
+                    self.included ^ (1 << i),
                     i,
                     1,
                     (g as u32) << 12,
@@ -254,6 +334,8 @@
             }
         }
     }
+    let mut tests=Tests::new(f,&labels);
+    for (i,t) in items.chunks_exact(3).enumerate(){assert!(tests.accept(f,(1u64<<(i+1))-1,i,t[0],t[1]));}
     println!("control_ok");
 }

@@ -264,13 +346,14 @@
         positive(&f);
         return;
     }
-    assert_eq!(args.len(), 3);
+    assert!(args.len()==3 || args.len()==4);
     let i = args[0].parse().unwrap();
     let x = args[1].parse().unwrap();
     let y = args[2].parse().unwrap();
     let mut check = Check::new(&f, x, y);
+    assert!(check.included>>i&1==1);
     let status = check.search(i).err().unwrap_or("excluded");
-    print!("{status}");
+    print!("{status} {} {}",check.tests.rejected[0],check.tests.rejected[1]);
     for &n in check.visits.iter().skip(1).take_while(|n| **n != 0) {
         print!(" {n}");
     }
```

## Depth-three rejection

Run this transient research calculation from the same project root with Python 3.13 and assertions enabled. The counter output for each template is in the record. A passing count assertion requires precisely 972 checked configurations and zero survivors per layout.

```python
import json,itertools,collections
a=json.load(open('docs/evidence/score338-20261213/alternatives.json'))
c=json.load(open('docs/evidence/dqi-product-audit-20261212/constraints.json'))
def rk(rows):
 B={}
 for row in rows:
  while row:
   l=row.bit_length()
   if l not in B:B[l]=row;break
   row^=B[l]
 return len(B)
for idx in [0,3]:
 t=c[idx]['terms']
 pairs=a['layers'][str(c[idx]['calls'])]['pairs']
 C=[sum(((x&z).bit_count()%2)<<i for i,z in enumerate(t)) for x in range(4096)]
 Q=[sum((((x&u).bit_count()&(x&v).bit_count())%2)<<i for i,(_,_,u,_,v,_) in enumerate(pairs)) for x in range(4096)]
 bank=collections.defaultdict(list)
 for x,k in enumerate(C[1:],1):
  for y in range(1,x+1):
   s=k&C[y]
   if s.bit_count()<=5:bank[s].append((Q[x^y],x,y))
 print('supports',len(bank))
 stats=collections.Counter()
 for (i,p),(j,q) in itertools.combinations(enumerate(pairs),2):
  d=sum(1<<m for m in set(p[:2]+q[:2]))

  if d.bit_count()!=4:continue
  mix=(1<<i)|(1<<j)
  subset=[0]
  for m in p[:2]+q[:2]:subset+=[r|(1<<m) for r in subset]
  def success(r):return any(not h&mix for h,_,_ in bank.get(r,[]))
  if any(success(r) for r in subset):continue
  ok=[];bad=[];uns=[]
  for k in range(42):
   if d>>k&1:continue
   vals=[r for r in subset if success(r|(1<<k))]
   if len(vals)==1 and vals[0]==0:ok.append(k)
   elif len(vals)>1:bad.append(k)
   else:uns.append(k)
  stats[len(ok),len(bad),len(uns)]+=1
  if sum(stats.values())==1:print(p,q,ok,bad,uns)

  out=c[idx+2]['terms']
  # Mixed seed singleton residual ranks and combined lower bound
  assert rk(x for x in range(4096) if Q[x]&mix==0)==12
  residual=[]
  for kind in [1<<i,1<<j,mix]:
   B={}
   def add(row,v):
    while row:
     l=row.bit_length()
     if l not in B:B[l]=row,v;return
     a0,b0=B[l];row^=a0;v^=b0
    if v:residual.append(v)
   for z in range(4096):
    if Q[z]&mix==kind:
     add((1<<24)|z,0)
     add((1<<24)|(z<<12),0)
   start=len(residual)
   for m in p[:2]+q[:2]:
    for h,x,y in bank[1<<m]:
     if h&mix==kind:
      add((1<<24)|(x<<12)|y,out[m])
      add((1<<24)|(y<<12)|x,out[m])
   stats["mixed" if kind!=mix else "both",rk(residual[start:])]+=1
   if kind!=mix:assert len(residual)>start
  assert rk(residual)==4
  forced=[]
  def affine(k):
   basis={}
   out=c[idx+2]['terms']
   for r in subset:
    for h,x,y in bank.get(r|(1<<k),[]):
     if h&mix:continue
     for X,Y in [(x,y),(y,x)]:
      row=(1<<24)|(X<<12)|Y
      v=0
      for m in p[:2]+q[:2]:
       if r>>m&1:v^=out[m]
      while row:
       l=row.bit_length()
       if l not in basis:basis[l]=(row,v);break
       row ^= basis[l][0];v^=basis[l][1]
      else:
       if v:return False
   data=[(row,v) for l,(row,v) in basis.items() if l<25]
   def vec(a):return sum(((row&a).bit_count()%2)<<(12*l) for l,(row,v) in enumerate(data))
   b={}
   for m in ok:
    for f in (t[m],t[m]<<12):
     val=vec(f)*out[m]
     while val:
      l=val.bit_length()
      if l not in b:b[l]=val;break
      val ^=b[l]
   target=sum(v<<(l*12) for l,(_,v) in enumerate(data))
   while target:
    l=target.bit_length()
    if l not in b:return False
    target ^=b[l]
   return True
  for k in bad:
   if not affine(k):forced.append(k)
  stats['forced',len(forced)]+=1
  assert len(forced)==12
  def links(k):
   rows=[x<<12|y for h,x,y in bank[1<<k] if not h&mix]
   rows+=[z>>12|(z&4095)<<12 for z in rows]
   base=rows[0]
   B={}
   for row in rows[1:]:
    row^=base
    while row:
     l=row.bit_length()
     if l not in B:B[l]=row;break
     row ^=B[l]
   data=list(B.values())
   def vec(a):return sum(((row&a).bit_count()%2)<<(12*l) for l,row in enumerate(data))
   L=[];B={}
   for m in ok:
    if m==k:continue
    for b,f in enumerate((t[m],t[m]<<12)):
     val=vec(f)*out[m]
     col=1<<(m*2+b)
     while val:
      l=val.bit_length()
      if l not in B:B[l]=val,col;break
      u,v=B[l];val ^=u;col ^=v
     else:L.append(col)
   def test(m,basis):
    for h,x,y in bank.get(1<<k|1<<m,[]):
     if h&mix:continue
     for row in (x<<12|y,y<<12|x):
      B={}
      for col in basis:
       val=0;mask=col
       while mask:
        n=(mask&-mask).bit_length()-1;mask&=mask-1
        if ((row^base)&(t[n>>1]<<(12*(n&1)))).bit_count()&1:val^=out[n>>1]
       while val:
        l=val.bit_length()
        if l not in B:B[l]=val,col;break
        u,v=B[l];val ^=u;col ^=v
       else:
        if col>>(2*m)&3:break
      else:return False
    return True
   while True:
    sup=0
    for v in L:sup|=v
    for m in ok:
     if sup>>(2*m)&3 and not test(m,L):
      for b in [m*2,m*2+1]:
       for val in L:
        if val>>b&1:
         L.remove(val)
         L=[w^val if w>>b&1 else w for w in L]
         break
      break
    else:return {m for m in ok if sup>>(2*m)&3}
  res=set().union(*(links(k) for k in ok))
  stats["terminal",len(res)]+=1
  def rank(ms):
   R={}
   for m in ms:
    v=out[m]
    while v:
     l=v.bit_length()
     if l not in R:R[l]=v;break
     v^=R[l]
   return len(R)
  if rank(res)==rank(res.union(p[:2]+q[:2])):print("survives",p,q,res);stats["survives"]+=1
 print(stats)
 assert stats[26,12,0]==972 and not stats["survives"]
```
