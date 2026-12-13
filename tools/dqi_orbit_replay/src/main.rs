//! Independent inverse-trace relaxation for one-layer field multiplication.
use std::{
    env,
    io::{self, Read},
    time::{Duration, Instant},
};

struct Field {
    log: [usize; 4096],
    exp: [u32; 8190],
    dual: [u32; 4096],
}
impl Field {
    fn new() -> Self {
        let mut f = Self {
            log: [0; 4096],
            exp: [0; 8190],
            dual: [0; 4096],
        };
        let mut a = 1;
        for i in 0..4095 {
            f.log[a as usize] = i;
            f.exp[i] = a;
            f.exp[i + 4095] = a;
            a <<= 1;
            if a >= 4096 {
                a ^= 0x1053;
            }
        }
        assert_eq!(a, 1);
        for a in 1..4096 {
            assert_eq!(f.exp[f.log[a]], a as u32);
            let mut tr = 0;
            let mut b = a as u32;
            for _ in 0..12 {
                tr ^= b;
                b = f.mul(b, b);
            }
            assert!(tr <= 1);
            if tr != 0 {
                // Tr(v * 2^k) = 1 at v = a / 2^k.
                for k in 0..12 {
                    let v = f.exp[f.log[a] + 4095 - k] as usize;
                    f.dual[v] |= 1 << k;
                }
            }
        }
        f
    }
    fn mul(&self, a: u32, b: u32) -> u32 {
        if a == 0 || b == 0 {
            0
        } else {
            self.exp[self.log[a as usize] + self.log[b as usize]]
        }
    }
    fn inv(&self, a: u32) -> u32 {
        assert_ne!(a, 0);
        self.exp[4095 - self.log[a as usize]]
    }
    fn bracket(&self, u: u32, v: u32) -> u32 {
        self.mul(u & 4095, v >> 12) ^ self.mul(v & 4095, u >> 12)
    }
    fn row(&self, u: u32, s: u32) -> u32 {
        self.dual[self.mul(u >> 12, s) as usize] | self.dual[self.mul(u & 4095, s) as usize] << 12
    }
    fn active(&self, labels: &[u32]) -> Vec<Vec<u32>> {
        let mut hits = vec![vec![]; labels.len()];
        for s in 1..4096 {
            let fires = |v: u32| (self.dual[s as usize] & v).count_ones() % 2 == 1;
            let n = labels.iter().filter(|v| fires(**v)).count();
            assert!(n >= 12);
            if n == 12 {
                for (k, &v) in labels.iter().enumerate() {
                    if fires(v) {
                        hits[k].push(self.inv(s));
                    }
                }
            }
        }
        hits
    }
}

#[derive(Clone, Copy)]
struct Space {
    cols: [u32; 24],
    dim: usize,
}
impl Space {
    fn new() -> Self {
        Self {
            cols: std::array::from_fn(|i| 1 << i),
            dim: 24,
        }
    }
    fn restrict(&mut self, row: u32) {
        let odd = |v: &u32| (v & row).count_ones() % 2 == 1;
        let Some(i) = self.cols[..self.dim].iter().rposition(odd) else {
            return;
        };
        let pivot = self.cols[i];
        self.dim -= 1;
        self.cols[i] = self.cols[self.dim];
        for col in &mut self.cols[..i] {
            if odd(col) {
                *col ^= pivot;
            }
        }
    }
    fn values(&self) -> Vec<u32> {
        let mut items = Vec::with_capacity(1 << self.dim);
        items.push(0);
        for &v in &self.cols[..self.dim] {
            for k in 0..items.len() {
                items.push(items[k] ^ v);
            }
        }
        items.sort_unstable();
        items
    }
}

struct Check<'a> {
    f: &'a Field,
    edges: Vec<Vec<(u32, usize)>>,
    allowed: Vec<[bool; 4096]>,
    sizes: Vec<usize>,
    visits: [u64; 40],
    until: Instant,
}
impl<'a> Check<'a> {
    fn new(f: &'a Field, x: u32, y: u32) -> Self {
        let mut labels: Vec<_> = (0..39).map(|i| f.exp[105 * i]).collect();
        labels.extend([x, y]);
        let active = f.active(&labels);
        assert!(active[39..].iter().all(Vec::is_empty));
        let mut edges = vec![vec![]; 39];
        let mut allowed = vec![[false; 4096]; 39];
        let mut sizes = vec![0; 39];
        for i in 0..39 {
            assert!(!active[i].is_empty());
            for &p in &active[i] {
                for j in 0..39 {
                    if i != j && active[j].contains(&p) {
                        edges[i].push((p, j));
                    }
                }
            }
            for g in 1..4096 {
                if active[i]
                    .iter()
                    .all(|&p| (f.dual[p as usize] & g).count_ones() % 2 == 1)
                {
                    allowed[i][g as usize] = true;
                    sizes[i] += 1;
                }
            }
        }
        Self {
            f,
            edges,
            allowed,
            sizes,
            visits: [0; 40],
            until: Instant::now() + Duration::from_secs(300),
        }
    }

    fn extend(
        &mut self,
        mut spaces: [Space; 39],
        free: u64,
        i: usize,
        u: u32,
        v: u32,
    ) -> Result<(), &'static str> {
        let depth = 39 - free.count_ones() as usize;
        self.visits[depth] += 1;
        if free == 0 {
            return Err("compatible");
        }
        if Instant::now() >= self.until {
            return Err("time_limit");
        }
        for &(p, j) in &self.edges[i] {
            if free >> j & 1 == 0 {
                continue;
            }
            spaces[j].restrict(self.f.row(u, p));
            spaces[j].restrict(self.f.row(v, p));
            if spaces[j].dim < 2 {
                return Ok(());
            }
        }
        let k = (0..39)
            .filter(|j| free >> j & 1 == 1)
            .min_by_key(|&j| (spaces[j].dim, self.sizes[j], j))
            .unwrap();
        if spaces[k].dim > 12 {
            return Err("dimension_limit");
        }
        let elems = spaces[k].values();
        for (pos, &a) in elems.iter().enumerate().skip(1) {
            for &b in &elems[pos + 1..] {
                if b < (a ^ b) && self.allowed[k][self.f.bracket(a, b) as usize] {
                    self.extend(spaces, free ^ (1 << k), k, a, b)?;
                }
            }
        }
        Ok(())
    }
    fn search(&mut self, i: usize) -> Result<(), &'static str> {
        for g in 1..4096 {
            if self.allowed[i][g] {
                self.extend(
                    [Space::new(); 39],
                    ((1 << 39) - 1) ^ (1 << i),
                    i,
                    1,
                    (g as u32) << 12,
                )?;
            }
        }
        Ok(())
    }
}

fn positive(f: &Field) {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let items: Vec<u32> = input
        .split_whitespace()
        .map(|x| x.parse().unwrap())
        .collect();
    assert_eq!(items.len(), 126);
    let labels: Vec<_> = items.chunks_exact(3).map(|a| a[2]).collect();
    let active = f.active(&labels);
    assert_eq!(active.iter().map(Vec::len).sum::<usize>(), 21 * 12);
    for (i, t) in items.chunks_exact(3).enumerate() {
        for &p in &active[i] {
            for (j, w) in items.chunks_exact(3).enumerate() {
                if !active[j].contains(&p) {
                    continue;
                }
                for a in 0..2 {
                    for b in 0..2 {
                        assert_eq!(
                            (f.row(t[a], p) & w[b]).count_ones() % 2 == 1,
                            i == j && a != b
                        );
                    }
                }
            }
        }
    }
    println!("control_ok");
}

fn main() {
    let f = Field::new();
    let args: Vec<String> = env::args().skip(1).collect();
    if args == ["control"] {
        positive(&f);
        return;
    }
    assert_eq!(args.len(), 3);
    let i = args[0].parse().unwrap();
    let x = args[1].parse().unwrap();
    let y = args[2].parse().unwrap();
    let mut check = Check::new(&f, x, y);
    let status = check.search(i).err().unwrap_or("excluded");
    print!("{status}");
    for &n in check.visits.iter().skip(1).take_while(|n| **n != 0) {
        print!(" {n}");
    }
    println!();
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn kernel_matches_enumeration() {
        let mut space = Space::new();
        for i in 8..24 {
            space.restrict(1 << i);
        }
        let mut expected: Vec<_> = (0u32..256).collect();
        for row in [35, 71, 127, 255, 71, 44, 252, 128] {
            space.restrict(row);
            expected.retain(|v| (v & row).count_ones() % 2 == 0);
            assert_eq!(space.values(), expected);
        }
    }
    #[test]
    fn known_cases() {
        let f = Field::new();
        for n in 1..4096 {
            assert_eq!(f.mul(n, f.inv(n)), 1);
            assert_eq!(f.row(n, 1) >> 12, f.dual[n as usize]);
        }
        assert_eq!(Check::new(&f, 99, 299).search(9), Ok(()));
    }
}
