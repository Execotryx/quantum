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
// For one unknown terminal, fix its two incoming bits from p.
// Its label can be any single vector. Taking differences inside
// each value class removes it and the source intercept together.
fn source_solve(r: &[R], term: u64, sink: u64, lab: &[u128], d: &B) -> Option<u64> {
    if !sink.is_power_of_two() {
        return solve(r, term, sink, lab, d);
    }
    let mut hit = None;
    for a in [0, sink] {
        for b in [0, sink] {
            let mut strata = [None; 2];
            let mut diff = Vec::with_capacity(r.len() + 1);
            diff.push((0, 0, 0));
            for &(x, y, t) in r {
                let s = (((x ^ a) & (y ^ b) & sink) != 0) as usize;
                if let Some((u, v, w)) = strata[s] {
                    diff.push((x ^ u, y ^ v, t ^ w));
                } else {
                    strata[s] = Some((x, y, t));
                }
            }
            if let Some(mask) = solve(&diff, term, 0, lab, d) {
                hit = Some(hit.unwrap_or(0) | mask);
                if mask == term {
                    return hit;
                }
            }
        }
    }
    hit
}

// Condition selected middle sources on both of their raw inputs.
// Unconditioned sources may vary freely at every destination whose
// label is in granted. The same unknown label span covers all classes.
fn rejection(
    classes: &[Vec<R>],
    singletons: &[Vec<R>],
    conditioned: u64,
    eligible: u64,
    unknown: usize,
    lab: &[u128],
    mut granted: B,
) -> Option<&'static str> {
    let mut groups = Vec::new();
    for class in classes {
        let mut strata = HashMap::<(u64, u64), Vec<R>>::new();
        for &(x, y, u) in class {
            strata
                .entry((x & conditioned, y & conditioned))
                .or_default()
                .push((x, y, u));
        }
        groups.extend(strata.into_values());
    }
    let limit = granted.len() + unknown;
    if unknown != 0 {
        for r in &groups {
            let mut v = B::new();
            for &(x, y, u) in r {
                let z = 1u128 << 96 | (x as u128) << 54 | (y as u128) << 12 | u;
                let w = red(z, &v);
                if w < 4096 {
                    add(&mut granted, w);
                } else {
                    add(&mut v, w);
                }
            }
        }
    }
    if granted.len() > limit {
        return Some("rank");
    }
    if granted.len() == limit {
        // If an unconditioned gate is in layer two, every outgoing
        // effect is in the grant. Its projected singleton targets must
        // therefore agree. A conflicting gate can only be in layer one.
        let later = bits(eligible & !conditioned)
            .filter(|j| {
                let k = j.trailing_zeros() as usize;
                singletons[k]
                    .iter()
                    .all(|r| red(r.2 ^ lab[k], &granted) == 0)
            })
            .fold(0, |a, j| a | j);
        if groups
            .iter()
            .any(|r| solve(r, later, 0, lab, &granted).is_none())
        {
            return Some("fit");
        }
    }
    None
}
fn probe(i: usize, b: &Bank, job: &[usize], rev: bool) -> String {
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

    let d = B::new();
    let order = |s: u64| {
        let mut v = bits(s).collect::<Vec<_>>();
        if rev {
            v.reverse()
        }
        v
    };
    let mut outcomes = Vec::new();
    for sink in std::iter::once(0).chain(subsets(missing)) {
        let mid = missing ^ sink;
        let mut opts = Vec::new();
        let mut eligible = term & !missing;
        let visible = eligible;
        for p in order(top & !missing) {
            let k = p.trailing_zeros() as usize;
            let mut r = rr[k].clone();
            let mut opt = visible & !p;
            if term & p != 0 && opt == 0 {
                continue;
            }
            let mut raw_extend = |rows: &mut Vec<R>, mask: u64| {
                let v = bank.entry(mask).or_insert_with(|| {
                    let mut rows = vec![];
                    let target =
                        bits(mask & top).fold(0u128, |t, h| t ^ lab[h.trailing_zeros() as usize]);
                    debug_assert_eq!(mask & !top, 0);
                    for m in std::iter::once(0).chain(subsets(g)) {
                        if let Some(v) = b.raw.get(&(m | (mask & top))) {
                            for &(x, y, u) in v {
                                if b.mask[x ^ y] & q == 0 {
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
                let offset = if mask & p != 0 { lab[k] } else { 0 };
                rows.extend(v.iter().map(|&(x, y, u)| (x, y, u ^ offset)));
            };
            let mut extend = |rows: &mut Vec<R>, mask: u64| {
                raw_extend(rows, mask);
                if mask & p != 0 && mask & sink == 0 && sink.is_power_of_two() {
                    raw_extend(rows, mask | sink);
                }
            };
            if sink.is_power_of_two() {
                extend(&mut r, p | sink);
            }
            loop {
                let Some(hit) = source_solve(&r, opt, sink, &lab, &d) else {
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
                        local &= source_solve(&joined, local, sink, &lab, &d).unwrap_or(0);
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

                            if source_solve(&joined, local, sink, &lab, &d).unwrap_or(0) & (j | h)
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
                    eligible |= p;
                    if opt != 0 {
                        opts.push((p, opt));
                    }
                    break;
                }
            }
        }
        opts.sort_by_key(|&(p, opt)| (std::cmp::Reverse(opt.count_ones()), p));
        // A missing terminal can fire as a bare seed here. Its entire
        // label is projected out below, so its value is unrestricted.
        let forced = (7 << 42) | (top & !missing & !eligible);
        let mut classes = Vec::new();
        for p in bits(forced) {
            let mut rows = rr[p.trailing_zeros() as usize].clone();
            let tagged = if p >> 42 != 0 {
                1 << job[p.trailing_zeros() as usize - 42 + 5]
            } else {
                0
            };
            for extra in subsets(sink) {
                for m in std::iter::once(0).chain(subsets(g)) {
                    if let Some(v) = b.raw.get(&(m | (p & top) | extra)) {
                        for &(x, y, u) in v {
                            if b.mask[x ^ y] & q == tagged {
                                rows.push((b.codes[x], b.codes[y], u as u128));
                                rows.push((b.codes[y], b.codes[x], u as u128));
                            }
                        }
                    }
                }
            }
            classes.push(rows);
        }
        let mut why = String::from("open");
        let all_sources = opts.iter().fold(0u64, |acc, &(p, _)| acc | p);
        let prefixes = std::iter::once(mid).chain(opts.iter().scan(mid, |s, &(p, _)| {
            *s |= p;
            Some(*s)
        }));
        for conditioned in prefixes.chain(
            subsets(all_sources)
                .filter(|s| s.count_ones() <= 4)
                .map(|s| s | mid),
        ) {
            let mut granted = B::new();
            for &(p, opt) in &opts {
                if p & conditioned != 0 {
                    continue;
                }
                for gate in bits(opt) {
                    add(&mut granted, lab[gate.trailing_zeros() as usize]);
                }
            }
            if granted.len() + (sink.count_ones() as usize) < 12 {
                // A valid circuit must pass every stratification, even if some
                // candidate sources actually lie in the first or final layer.
                if let Some(reason) = rejection(
                    &classes,
                    &rr,
                    conditioned,
                    eligible,
                    sink.count_ones() as usize,
                    &lab,
                    granted,
                ) {
                    why = format!("{reason}-{conditioned}");
                    break;
                }
            }
        }
        outcomes.push(format!("{sink}:{why}"));
    }
    format!(
        "{i}\t{missing}\t{}\t{}",
        outcomes.join(","),
        if outcomes.iter().any(|s| s.ends_with("open")) {
            "open"
        } else {
            "excluded"
        }
    )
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
    let _cal: Vec<_> = a.by_ref().take(12).collect();
    let jobs: Vec<_> = a.collect();
    assert_eq!(jobs.len(), 29376 * 8);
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
    let ledger =
        include_str!("../../../docs/evidence/score338-20261213/five-to-three-challenge.tsv");
    let mut selected = Vec::new();
    for (id, line) in ledger.lines().skip(1).enumerate() {
        let fields: Vec<_> = line.split('\t').collect();
        assert_eq!(fields[0].parse::<usize>().unwrap(), id);
        let job = fields[1..3]
            .iter()
            .flat_map(|s| s.split(','))
            .map(|s| s.parse::<usize>().unwrap())
            .collect::<Vec<_>>();
        assert_eq!(job, &jobs[8 * id..8 * id + 8]);
        if fields[12] != "excluded" {
            selected.push(id);
        }
    }
    assert_eq!(selected.len(), 4236);
    assert!(matches!(args.as_slice(), [0] | [1]), "expected 0 or 1");
    let rev = args[0] != 0;

    println!("id\tmissing\tplacements\tdepth3");
    std::thread::scope(|s| {
        let mut threads = vec![];
        for t in 0..2 {
            let b = &b;
            let jobs = &jobs;
            let selected = &selected;
            threads.push(s.spawn(move || {
                selected
                    .iter()
                    .skip(t)
                    .step_by(2)
                    .map(|&i| (i, probe(i, b, &jobs[8 * i..8 * i + 8], rev)))
                    .collect::<Vec<_>>()
            }));
        }
        let mut results: Vec<_> = threads
            .into_iter()
            .flat_map(|t| t.join().unwrap())
            .collect();
        results.sort_unstable();
        for (_, res) in results {
            println!("{res}");
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn original_linear_solver() {
        controls();
    }

    #[test]
    fn single_terminal_matches_exhaustive_label_and_shifts() {
        let mut seed = 8065u64;
        let mut random = || {
            seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
            seed >> 32
        };
        let lab = [1u128, 2, 3];
        let mut feasible = 0;
        for i in 0..500 {
            let rows = (0..2 + i % 9)
                .map(|_| (random() & 15, random() & 15, (random() & 7) as u128))
                .collect::<Vec<_>>();
            let mut expected = None;
            for z in 0u64..64 {
                let possible = (0u64..32).any(|h| {
                    let mut first = None;
                    rows.iter().all(|&(x, y, t)| {
                        let out = bits((x & z & 7) ^ (y & (z >> 3)))
                            .fold(t, |v, j| v ^ lab[j.trailing_zeros() as usize]);
                        let active = ((x ^ (h & 8)) & (y ^ ((h >> 1) & 8)) & 8) != 0;
                        let u = out ^ (active as u128 * (h as u128 & 7));
                        *first.get_or_insert(u) == u
                    })
                });
                if possible {
                    expected = Some(expected.unwrap_or(0) | (z & 7) | (z >> 3));
                }
            }
            assert_eq!(source_solve(&rows, 7, 8, &lab, &B::new()), expected);
            feasible += usize::from(expected.is_some());
        }
        assert!((1..500).contains(&feasible));
    }

    #[test]
    fn planted_middle_shift_survives_and_wrong_label_fails() {
        // Bit 0 in layer two receives a flip from an active source.
        // Bit 1 in layer three receives the resulting signal.
        let mut rows = Vec::new();
        for x in 0u64..4 {
            for y in 0u64..4 {
                if x & y == 0 {
                    let middle = (x ^ 1) & y & 1;
                    let terminal = (x & (y ^ (middle << 1))) >> 1;
                    rows.push((x, y, 7 ^ middle as u128 ^ (terminal as u128 * 2)));
                }
            }
        }
        assert_eq!(
            rejection(
                &[rows.clone()],
                &[vec![], vec![(0, 0, 2)]],
                1,
                3,
                0,
                &[1, 2],
                B::new()
            ),
            None
        );
        assert_eq!(
            rejection(
                &[rows],
                &[vec![], vec![(0, 0, 4)]],
                1,
                3,
                0,
                &[1, 4],
                B::new()
            ),
            Some("fit")
        );
    }

    #[test]
    fn residual_dimension_shared_across_classes() {
        let class = |v| vec![(0, 0, 0), (1, 0, 0), (0, 2, 0), (1, 2, v)];
        let rows = [class(4), class(8)];
        assert_eq!(rejection(&rows, &[], 0, 0, 1, &[], B::new()), Some("rank"));
        assert_eq!(rejection(&rows, &[], 0, 0, 2, &[], B::new()), None);
        assert_eq!(rejection(&rows, &[], 0, 0, 1, &[], vec![4]), None);
    }
}
