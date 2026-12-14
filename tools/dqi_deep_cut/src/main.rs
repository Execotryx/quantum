//! Conditional final-source screen. Input layout and GF(2) solver adapted from
//! docs/evidence/score338-20261213/five-to-three-challenge.md.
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
fn probe(i: usize, b: &Bank, job: &[usize], rev: bool, expected: u64) -> String {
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
    assert_eq!(missing, expected);
    let mut bank = HashMap::<u64, Vec<R>>::new();

    let order = |s| {
        let mut v = bits(s).collect::<Vec<_>>();
        if rev {
            v.reverse();
        }
        v
    };
    let mut inspect = |p: u64, forced: u64, d: &B| -> Option<u64> {
        let k = p.trailing_zeros() as usize;
        let mut opt = bits(term & !missing & !p)
            .filter(|j| red(lab[j.trailing_zeros() as usize], d) != 0)
            .fold(0, |a, b| a | b);
        if term & p != 0 && opt == 0 {
            return Some(0);
        }
        let mut r = rr[k].clone();
        let mut append = |rows: &mut Vec<R>, mask: u64| {
            let v = bank.entry(mask).or_insert_with(|| {
                let mut rows = vec![];
                let target =
                    bits(mask & top).fold(0u128, |t, h| t ^ lab[h.trailing_zeros() as usize]);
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

        // Each earlier source can also be tested with any of the forced later seeds firing.
        let mut extend = |rows: &mut Vec<R>, mask: u64| {
            append(rows, mask);
            for sub in subsets(forced & !mask) {
                append(rows, mask | sub);
            }
        };
        for sub in subsets(forced) {
            extend(&mut r, p | sub);
        }
        if forced != 0 {
            let mut pair = vec![];
            for j in bits(opt & !forced) {
                pair.clear();
                extend(&mut pair, j);
                if pair.iter().any(|r| red(r.2, d) != 0) {
                    opt ^= j;
                }
            }
        }
        loop {
            let hit = solve(&r, opt, 0, &lab, d)?;
            opt &= hit;
            let prev = opt;
            for j in order(prev) {
                let mut joined = r.clone();
                extend(&mut joined, p | j);
                // Condition on p shifting j. Any additional shifted gate h must coexist with j.
                let mut local = opt;
                loop {
                    local &= solve(&joined, local, 0, &lab, d).unwrap_or(0);
                    if local & j == 0 {
                        opt ^= j;
                        break;
                    }
                    let saved = local;
                    for h in order(local ^ j) {
                        let mut together = Vec::new();
                        extend(&mut together, j | h);
                        if together.iter().any(|r| red(r.2, d) != 0) {
                            local ^= h;
                            continue;
                        }
                        let old = joined.len();
                        extend(&mut joined, p | h);
                        extend(&mut joined, p | j | h);

                        if solve(&joined, local, 0, &lab, d).unwrap_or(0) & (j | h) != j | h {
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
                return Some(opt);
            }
        }
    };
    let outside = (top | 7 << 42) & !term;
    let mut candidates = vec![];
    let empty = B::new();
    // The latest exceptional source either lies outside the terminal set, or
    // shifts at least one visible destination. Test both possibilities.
    let mut outside_first = 0;
    for p in order(outside) {
        if inspect(p, 0, &empty).is_some() {
            outside_first |= p;
        }
    }
    for p in order(term & !missing) {
        if let Some(hit) = inspect(p, 0, &empty) {
            if hit != 0 {
                candidates.push((p, hit));
            }
        }
    }
    let mut unresolved = 0u64;
    for &(last, hit) in &candidates {
        let mut d = B::new();
        for j in bits(hit) {
            add(&mut d, lab[j.trailing_zeros() as usize]);
        }
        loop {
            if d.len() == 12 || bits(outside).any(|p| inspect(p, last, &d).is_some()) {
                unresolved |= last;
                break;
            }
            let mut next = d.clone();
            for p in order(term & !missing & !last) {
                if let Some(grant) = inspect(p, last, &d) {
                    for j in bits(grant) {
                        add(&mut next, lab[j.trailing_zeros() as usize]);
                    }
                }
            }
            if d == next {
                break;
            }
            d = next;
        }
    }
    let sources = candidates.iter().fold(0u64, |a, &(p, _)| a | p);
    let status = if outside_first | unresolved != 0 {
        "open"
    } else if missing != 0 {
        "needs-input"
    } else {
        "excluded"
    };
    format!("{i}\t{missing}\t{sources}\t{outside_first}\t{unresolved}\t{status}")
}
#[test]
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
    let t = std::fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap();
    let mut a = t.split_whitespace().map(|s| s.parse::<usize>().unwrap());
    let terms: Vec<_> = a.by_ref().take(42).collect();
    let out: Vec<_> = a.by_ref().take(42).map(|x| x as u64).collect();
    let forms: Vec<_> = a.by_ref().take(108).collect();
    let _cal: Vec<_> = a.by_ref().take(12).collect();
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

    let lines = std::fs::read_to_string(std::env::args().nth(2).unwrap()).unwrap();
    let mut selected: Vec<_> = lines
        .lines()
        .skip(1)
        .enumerate()
        .filter_map(|(i, row)| {
            let r = row.split_whitespace().collect::<Vec<_>>();
            assert_eq!(i, r[0].parse::<usize>().unwrap());
            let job = r[1..3]
                .iter()
                .flat_map(|s| s.split(','))
                .map(|n| n.parse::<usize>().unwrap())
                .collect::<Vec<_>>();
            assert_eq!(&jobs[i * 8..i * 8 + 8], job);
            let miss = r[5].parse().unwrap();
            (r[12] == "excluded" && r[9] != "excluded").then_some((i, miss, r[9]))
        })
        .collect();
    assert_eq!(selected.len(), 19122);
    let policy = std::env::args().nth(3).unwrap_or_else(|| "forward".into());
    assert!(matches!(
        policy.as_str(),
        "forward" | "reverse" | "check-new"
    ));
    let rev = policy != "forward";
    let mut expected = Vec::new();
    if policy == "check-new" {
        let ledger = std::fs::read_to_string(std::env::args().nth(4).unwrap()).unwrap();
        let mut rows = ledger.lines().skip(1);
        selected.retain(|&(i, missing, old)| {
            let row = rows.next().unwrap();
            let fields = row.split_whitespace().collect::<Vec<_>>();
            assert_eq!(i, fields[0].parse::<usize>().unwrap());
            assert_eq!(missing, fields[1].parse::<u64>().unwrap());
            let verify = old == "open" && fields[5] != "open";
            if verify {
                expected.push(row.to_owned());
            }
            verify
        });
        assert!(rows.next().is_none() && !expected.is_empty());
    }
    let count = selected.len();
    let mut rows = vec![String::new(); count];
    std::thread::scope(|scope| {
        for (targets, chunk) in rows
            .chunks_mut(count.div_ceil(2))
            .zip(selected.chunks(count.div_ceil(2)))
        {
            let b = &b;
            let jobs = &jobs;
            scope.spawn(move || {
                for (target, &(i, miss, _)) in targets.iter_mut().zip(chunk) {
                    *target = probe(i, b, &jobs[8 * i..8 * i + 8], rev, miss);
                }
            });
        }
    });
    if policy == "check-new" {
        assert_eq!(rows, expected);
        eprintln!("Rechecked {count} decisions in reverse");
        return;
    }
    println!("id\tmissing\tordinary_sources\toutside_sources\tunresolved_sources\tstatus");
    for row in rows {
        println!("{row}");
    }
}

/// Tiny ordered row bank for the cut logic, independent of the field dictionary.
/// T and U absorb the three replacement signals on their left controls.
/// V absorbs P on both controls. T + U vanishes on every supplied axis.
#[test]
fn planted_and_corrupted_suffixes() {
    let mut b = Bank {
        codes: vec![0; 4096],
        mask: vec![0; 4096],
        raw: HashMap::new(),
    };
    for j in 0..37 {
        let address = 64 + j;
        let bit = 1u64 << j;
        b.codes[address] = bit;
        // P fires alone => V=1. T and U have equal labels.
        let y = match j {
            0 => 3,
            1 | 2 => 1,
            3 => 2,
            _ => 0,
        };
        b.raw.entry(bit).or_default().push((address, address, y));
    }
    for k in 0..3 {
        for (a, c) in [(2, 4), (6, 0), (3, 5), (7, 1)] {
            let x = 128 + 32 * k + 2 * a;
            let y = 512 + 2 * c;
            b.codes[x] = a as u64;
            b.codes[y] = c as u64;
            b.mask[x ^ y] = 1 << k;
            b.codes[x ^ y] = 6;
            let p = a & c & 1;
            let t = (((a >> 1) ^ 1) & (c >> 1)) & 1;
            let u = (((a >> 2) ^ 1) & (c >> 2)) & 1;
            let v = p;
            let out = (t ^ u ^ p ^ (v << 1)) as u64;
            b.raw.entry(p as u64).or_default().push((x, y, out));
        }
    }
    let job = [37, 38, 39, 40, 41, 0, 1, 2];
    let check = |b: &Bank| {
        let s = probe(0, b, &job, false, 0);
        assert_eq!(s, probe(0, b, &job, true, 0));
        s
    };
    let result = check(&b);
    assert!(result.ends_with("open"));
    let mask = result
        .split_whitespace()
        .nth(4)
        .unwrap()
        .parse::<u64>()
        .unwrap();
    assert_ne!(mask & 1, 0, "P must remain a possible final source");
    let rows = b.raw.get_mut(&0).unwrap();
    for i in (0..rows.len()).step_by(2) {
        let (x, y, v) = rows[i];
        rows.push((x, y, v ^ 2048));
    }
    assert!(check(&b).ends_with("excluded"));
    b.raw.remove(&(1 << 36));
    assert!(probe(0, &b, &job, false, 1 << 36).ends_with("needs-input"));
}
