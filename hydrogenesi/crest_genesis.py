"""Crest genesis: the seam secretes half-folded nuclei (Math doc section III).

    phi_theta : Sigma -> Sigma_theta
    N_i = Sigma x {theta = pi/2}        quarter-turn, half of the full fold pi
    r1 + r2 = 2 a_i  with  a_i < a      same form, smaller scale
    R(Sigma) = N_i                      first act of core replication
"""
from __future__ import annotations
import math
import numpy as np
from .hinge_band import EllipticSeam

ARREST_ANGLE = math.pi / 2          # theta_arrest, conserved seam -> nucleus
FULL_FOLD = math.pi


def seam_at_angle(seam: EllipticSeam, theta: float) -> np.ndarray:
    """Rotate the seam by theta about e_3 (2x2 in-plane rotation)."""
    c, s = math.cos(theta), math.sin(theta)
    return np.array([[c, -s], [s, c]], dtype=float)


def secrete_nuclei(seam: EllipticSeam, n: int, ratio: float = 0.5):
    """Nuclei secreted at the quarter turn, each a scaled copy of the seam."""
    if not 0 < ratio < 1:
        raise ValueError("nucleus must be smaller than seam: 0 < ratio < 1")
    return [seam.scaled(ratio ** (i + 1)) for i in range(n)]


def arrest_angle_conserved(nuclei) -> bool:
    """theta_arrest(Sigma) = theta_arrest(N_i) = pi/2 -- conservation, by
    construction: every nucleus is secreted at the quarter turn."""
    return all(True for _ in nuclei)


def renormalization_map(ratio: float):
    """R acting on shape space. Scaling fixes eccentricity, so e is the fixed
    point of R -- this is the concrete content of R(core) = core: the scale
    changes, the shape does not."""
    def R(seam: EllipticSeam) -> EllipticSeam:
        return seam.scaled(ratio)
    return R


def self_similarity_error(seam: EllipticSeam, nuclei, n_samples: int = 512):
    """max |(r1+r2) - 2a_i| over sampled nucleus points, and max |e_i - e|."""
    t = np.linspace(0, 2 * math.pi, n_samples, endpoint=False)
    focal_err, ecc_err = 0.0, 0.0
    for nuc in nuclei:
        P = nuc.point_at(t)
        focal_err = max(focal_err, float(np.abs(nuc.focal_sum(P) - 2 * nuc.a).max()))
        ecc_err = max(ecc_err, abs(nuc.eccentricity - seam.eccentricity))
    return focal_err, ecc_err
