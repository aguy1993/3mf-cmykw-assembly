"""Geometry helpers for adding a profile. Points are row vectors in mm."""

import numpy as np


def fit_landmarks(source, target):
    """Proper rigid Kabsch transform for pre-matched features; no scaling."""
    x = np.asarray(source, dtype=float)
    y = np.asarray(target, dtype=float)
    if x.shape != y.shape or x.ndim != 2 or x.shape[1] != 3 or len(x) < 3:
        raise ValueError("Need matching N by 3 arrays")
    a, b = x.mean(0), y.mean(0)
    if min(np.linalg.matrix_rank(x - a), np.linalg.matrix_rank(y - b)) < 2:
        raise ValueError("Collinear landmarks leave a free rotation")
    u, _, vt = np.linalg.svd((x - a).T @ (y - b))
    adjust = np.eye(3)
    adjust[-1, -1] = np.sign(np.linalg.det(u @ vt))
    rotation = u @ adjust @ vt
    shift = b - a @ rotation
    error = np.linalg.norm(x @ rotation + shift - y, axis=1)
    return rotation, shift, float(np.sqrt(np.mean(error**2)))


def opposed_normals(source, target, rotation):
    """Return deviation from opposed normals in degrees."""
    a = np.asarray(source, dtype=float) @ rotation
    b = np.asarray(target, dtype=float)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if not denom:
        raise ValueError("Zero normal")
    return float(np.degrees(np.arccos(np.clip(-a @ b / denom, -1.0, 1.0))))
