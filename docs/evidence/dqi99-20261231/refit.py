"""Refit only W and H2_I of the frozen public chemistry data.

Run with OPENBLAS_NUM_THREADS=1. Supply the public J5 zip, the official
dfthcsos verifier directory, and an empty output directory. The optimized
file needs native angle replay before it can be paired with other results.
"""

import argparse
import hashlib
import importlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import scipy.optimize as so

EXPECTED = "31f132eb15e6eb3843a58e4f4238cc1918908ad52aa6746d4f4d8507b472c320"
TOL = np.array([3.0e-13, 1.0e-15, 1.0e-15, 1.0e-8, 1.0e-8, 1.0e-8])
N, R, B = 76, 9, 127


def refit(archive: Path, official: Path, output: Path, count: int):
    output.mkdir(exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        blob = z.read("dfthcsos/submission.npz")
    if hashlib.sha256(blob).hexdigest() != EXPECTED:
        raise ValueError("Expected the unmodified J5 factorization")
    with np.load(io.BytesIO(blob), allow_pickle=False) as data:
        npz = dict(data)
    sys.path.insert(0, str(official / "scoreinfra"))
    fm = importlib.import_module("dfthc_math")
    rf = importlib.import_module("reference")
    ref = rf.load_reference(rf.check_fcidump())
    fixed = rf.load_fixed_shifts()
    S = fm.symmetric_from_lower(fixed["Hsym_lower"], N).astype(float)
    beta = float(fixed["H1_I"]) - 0.5 * np.trace(S)
    w, h = npz["W"], npz["H2_I"]
    u = fm.reconstruct_u_vectors(npz["angle_words"] / 64, npz["tree_edges"])
    v, uu = fm.split_u_vectors(u, w)
    native = fm.reconstruct_x(uu, w)
    native = np.tril(native) + np.swapaxes(np.tril(native, k=-1), -1, -2)
    # Cache the two-body residual in the basis of the decoded projectors.
    u2 = uu.reshape(-1, N)
    u2 = u2 / np.linalg.norm(u2, axis=1)[:, None]
    Y = (u2[:, :, None] * u2[:, None, :]).reshape(R * B, -1)
    gram = (u2 @ u2.T) ** 2
    err = fm.reconstruct_h2(native) - ref["tei"]
    ids = np.arange(N)
    err[:, :, ids, ids] -= 0.5 * S[:, :, None]
    err[ids, ids, :, :] -= 0.5 * S[None, :, :]
    nt = np.linalg.norm(err.ravel())
    D0 = Y @ err.reshape(N * N, N * N) @ Y.T
    del err
    H0, ecore = ref["h1_thc"], ref["ecore"]

    def blocks(a):
        return a.reshape(R, B, R, B).transpose(0, 2, 1, 3)

    gi = blocks(gram).copy()
    id9 = np.arange(R)
    r0 = blocks(D0)[id9, id9].copy()
    wt = w @ w.transpose(0, 2, 1)
    Hc = H0 - 56.5 * S + beta * np.eye(N)
    mu = np.concatenate((w, h[:, None, :]), axis=1)

    # Differentiate Lambda, gap and the two squared residuals with fixed row matching.
    def objective(t):
        b = t[:, :-1, :]
        p = t[:, -1, :] - b.sum(1)
        coeff = (b @ p[:, :, None]).ravel()
        A = Hc - (coeff @ Y).reshape(N, N)
        vals, U = np.linalg.eigh(A)
        V = V0
        z = (V.T * vals) @ V - A
        s = np.sign(vals)
        l1 = np.abs(t).sum(axis=1)
        lam = np.abs(vals).sum() + 0.25 * (l1**2).sum()
        e1 = (z * z).sum()
        gap = -22140.27335 - ecore + 113 * beta + np.abs(vals).sum() - vals.sum() + 0.5 * (p * p).sum()
        ga = np.stack([(U * s) @ U.T, (U * (s - 1)) @ U.T, 2 * ((U * np.sum((V @ z) * V, axis=1)) @ U.T - z)])
        gc = -(ga.reshape(3, -1) @ Y.T).reshape(3, R, B)
        gp = (gc[:, :, None, :] @ b[None, :, :, :]).squeeze(2)
        gp[1] += p
        gb = gc[:, :, :, None] * p[None, :, None, :] - gp[:, :, None, :]
        grad = np.concatenate((gb, gp[:, :, None, :]), axis=2)
        grad[0] += 0.5 * l1[:, None, :] * np.sign(t)
        dif = b @ b.transpose(0, 2, 1) - wt
        dc = np.sum((gi @ dif) @ gi.transpose(0, 1, 3, 2), axis=1)
        e2 = nt**2 + np.sum(dif * (2 * r0 + dc))
        ge2 = np.zeros_like(t)
        ge2[:, :-1, :] = 4 * (r0 + dc) @ b
        return np.array([lam, gap, e1, e2]), np.concatenate([grad, ge2[None]], axis=0), vals, U

    def mat(s):
        b = s[:, :-1, :]
        p = s[:, -1, :] - b.sum(1)
        return Hc - ((b @ p[:, :, None]).ravel() @ Y).reshape(N, N)

    _, E = np.linalg.eigh(mat(mu))
    V0 = v[so.linear_sum_assignment(-np.abs(v @ E))[1].argsort()]

    def rivals(s):
        _, U = np.linalg.eigh(mat(s))
        A = np.abs(V0 @ U)
        keys = {}
        for i in range(N):
            aa = A.copy()
            aa[i, i] = -100
            idx = so.linear_sum_assignment(-aa)[1]
            keys[tuple(idx)] = np.trace(A) - A[np.arange(N), idx].sum()
        return sorted((d, np.array(k)) for k, d in keys.items())

    # Two minimum-cost alternatives plus a third swap hidden by an overlapping cycle.
    rs = rivals(mu)[:2]
    ix = np.arange(N)
    ix[59], ix[61] = 61, 59
    rs.append((0.0, ix))
    perm = np.array([np.eye(N) - np.eye(N)[j] for _, j in rs])

    def allfun(t):
        a, g, ev, U = objective(t)
        b = t[:, :-1, :]
        p = t[:, -1, :] - b.sum(1)
        overlap = V0 @ U
        D = ev[None, :] - ev[:, None]
        np.fill_diagonal(D, np.inf)
        ma = (perm * np.abs(overlap)).sum(axis=(1, 2))
        dU = V0.T @ (perm * np.sign(overlap))
        T = (U.T @ dU) / D
        dH = U @ (0.5 * (T + T.transpose(0, 2, 1))) @ U.T
        gc = -(dH.reshape(-1, N * N) @ Y.T).reshape(len(rs), R, B)
        gp = (gc[:, :, None, :] @ b[None, :, :, :]).squeeze(2)
        gb = gc[:, :, :, None] * p[None, :, None, :] - gp[:, :, None, :]
        return np.r_[a, ma], np.concatenate((g, np.concatenate((gb, gp[:, :, None, :]), axis=2)))

    target = np.array([3.914898000003, (0.02 - 5e-13) ** 2, (0.02 - 5e-13) ** 2, 1.1e-8, 1.1e-8, 1.1e-8])
    mask = (abs(mu) > 1e-8).ravel()

    # Apply a minimum-norm correction along the constraint normals.
    def corr(J, v):
        n = np.linalg.norm(J, axis=1)
        M = J / n[:, None]
        return M.T @ np.linalg.solve(M @ M.T, v / n)

    def direction(G):
        M = G.reshape(7, -1)[:, mask]
        return M[0] - corr(M[1:], M[1:] @ M[0])

    def step(t, d, step):
        x = t.copy()
        x.ravel()[mask] -= d * step
        a, g = allfun(x)
        for _ in range(6):
            f = a[1:] - target
            if np.max(np.abs(f) / TOL) < 1:
                break
            x.ravel()[mask] -= corr(g.reshape(7, -1)[1:, mask], f)
            a, g = allfun(x)
        return x, a, g

    def proj(G, d):
        M = G.reshape(7, -1)[1:, mask]
        return d - corr(M, M @ d)

    # Project each limited-memory BFGS step onto the tangent space before restoring constraints.
    def optimize(count):
        X, V, G = step(mu, np.zeros(int(mask.sum())), 0)
        mem = []
        dscale = 1.0e-6
        trace = []
        for t in range(count):
            grad = direction(G)
            path = grad.copy()
            coeffs = []
            for s, y, r in reversed(mem):
                k = r * (s @ path)
                path -= k * y
                coeffs.append(k)
            path *= dscale
            for (s, y, r), q in zip(mem, reversed(coeffs)):
                path += s * (q - r * (y @ path))
            path = proj(G, path)
            k = 1.0
            for _ in range(15):
                x, z, gg = step(X, path, k)
                if (
                    z[0] <= V[0] - 0.0001 * k * (grad @ path)
                    and np.max(np.abs(z[1:] - target) / TOL) < 1
                    and np.min(x * mu) >= 0
                ):
                    break
                k *= 0.5
            else:
                print("stop", t)
                break
            s = (x - X).ravel()[mask]
            y = direction(gg) - grad
            if s @ y > 1.0e-23:
                dscale = (s @ y) / (y @ y)
                mem.append((s, y, 1.0 / (s @ y)))
                mem = mem[-23:]
            X, V, G = x, z, gg
            if t % 50 == 0 or t + 1 == count:
                a1 = rivals(X)[0][0]
                assert a1 > 0
                trace.append(dict(iteration=t, constraints=V.tolist(), minimum_overlap_margin=float(a1)))
        return X, trace

    candidate, trace = optimize(count)

    def check(t):
        coeff = t[:, :-1, :]
        offset = t[:, -1, :] - coeff.sum(1)
        return fm.evaluate_dfthc_vectors(u, coeff, offset, S, beta, ref, energy_upper=-22140.27335)

    baseline, proposed = check(mu), check(candidate)
    receipt = dict(before=baseline, after=proposed, trace=trace)
    (output / "fit.json").write_text(json.dumps(receipt, indent=2, allow_nan=False))
    if not (
        proposed["lambda_eff"] < baseline["lambda_eff"]
        and proposed["E_gap"] > 3.914898
        and max(proposed["error_1"], proposed["error_2"]) <= 0.02
        and proposed["gap_in_domain"]
        and proposed["Lambda"] > 49
        and rivals(candidate)[0][0] > 0
    ):
        raise ValueError("The local fit did not pass the improvement and accuracy checks")
    npz.update(W=candidate[:, :-1, :], H2_I=candidate[:, -1, :])
    np.savez_compressed(output / "submission.npz", **npz)
    print("Local fit", baseline, proposed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "official", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--count", type=int, default=1301)
    refit(**vars(parser.parse_args()))
