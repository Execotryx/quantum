"""Numerical proposal and ranking kernels for the fixed-shape chemistry screen."""

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import linear_sum_assignment

from .representation import batch_words

Floats = NDArray[np.float64]
Words = NDArray[np.int64]


def tangent_step(vectors: Floats, gradient: Floats, rows: int, angle: float,
                 seed: int) -> tuple[Floats, NDArray[np.intp]]:
    """Move the strongest rows along unit-sphere geodesics."""
    unit = vectors.reshape(-1, vectors.shape[-1])
    grad = gradient.reshape(unit.shape)
    tangent = grad - (grad * unit).sum(axis=1, keepdims=True) * unit
    norms = np.linalg.norm(tangent, axis=1)
    order = np.random.default_rng(seed).permutation(len(norms))
    ranked = order[np.argsort(-norms[order], kind="stable")[:rows]]
    chosen = ranked[norms[ranked] > 0]
    moved = unit.copy()
    moved[chosen] = np.cos(angle) * unit[chosen] - np.sin(angle) * tangent[chosen] / norms[chosen, None]
    return moved.reshape(vectors.shape), chosen


def transition_bits(words: Words) -> int:
    """Count address-to-address bit changes in five-word XOR packets."""
    _, packets = batch_words(words, 5, 7)
    return sum(int(np.bitwise_count(packet[:1]).sum() + np.bitwise_count(packet[1:] ^ packet[:-1]).sum())
               for packet in packets)


def one_body_residual(target: Floats, eig: Floats, ideal: Floats,
                      decoded: Floats) -> tuple[Floats, Floats]:
    """Match decoded rows to current eigenvalues, then reconstruct the residual."""
    rows, pairing = linear_sum_assignment(-np.abs(decoded @ ideal))
    matched = np.empty_like(eig)
    matched[rows] = eig[pairing]
    return (decoded.T * matched) @ decoded - target, matched


def replacement_loss(residual: Floats, weight: float, old: Floats, candidates: Floats) -> Floats:
    """Exact change in squared residual with the current assignment held fixed."""
    shifted = np.sum((candidates @ residual) * candidates, axis=1) - old @ residual @ old
    projector_delta = 1 - (candidates @ old) ** 2
    return 2 * weight * shifted + 2 * weight**2 * projector_delta
