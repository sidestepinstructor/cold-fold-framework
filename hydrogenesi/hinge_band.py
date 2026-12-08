"""The hinge band: elliptic seam Sigma and the lattice Lambda that seals it.

Math doc section I (elliptic constraint) and section II (lattice, vacuum).

    r1(P) + r2(P) = 2a          elliptic constraint
    a^2 = b^2 + c^2             semi-axes and half focal distance
    Lambda = {v : T_v(Sigma) = Sigma}  translations preserving the seam
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class EllipticSeam:
    """The seam produced by the arrest: an ellipse with two foci."""
    a: float
    b: float

    def __post_init__(self):
        if not self.a >= self.b > 0:
            raise ValueError("require a >= b > 0")

    @property
    def c(self) -> float:
        """Half focal distance, a^2 = b^2 + c^2."""
        return float(np.sqrt(self.a ** 2 - self.b ** 2))

    @property
    def eccentricity(self) -> float:
        return self.c / self.a

    @property
    def foci(self):
        return (np.array([-self.c, 0.0]), np.array([self.c, 0.0]))

    @property
    def preferred_axis(self) -> np.ndarray:
        """e_3: the axis the elliptic asymmetry singles out."""
        return np.array([0.0, 0.0, 1.0])

    def point_at(self, t) -> np.ndarray:
        t = np.asarray(t, dtype=float)
        return np.stack([self.a * np.cos(t), self.b * np.sin(t)], axis=-1)

    def focal_sum(self, P) -> np.ndarray:
        """r1 + r2 at points P. Equals 2a on the seam."""
        P = np.atleast_2d(np.asarray(P, dtype=float))
        f1, f2 = self.foci
        return np.linalg.norm(P - f1, axis=-1) + np.linalg.norm(P - f2, axis=-1)

    def on_seam(self, P, tol=1e-9):
        return np.abs(self.focal_sum(P) - 2 * self.a) < tol

    def scaled(self, ratio: float) -> "EllipticSeam":
        """Renormalization: same shape, smaller scale (section III)."""
        return EllipticSeam(self.a * ratio, self.b * ratio)


@dataclass(frozen=True)
class Lattice:
    """Lambda: discrete translations preserving the seam, Lambda ~ Z^n.

    A BOUNDED seam admits only the trivial translation, so n = 0. Rank n >= 1
    requires a periodic seam -- an elliptic cylinder along e_3 with pitch h
    gives Lambda ~ Z^1 (README, issue 3).
    """
    pitch: float | None = None

    @property
    def rank(self) -> int:
        return 0 if self.pitch is None else 1

    def generators(self):
        if self.pitch is None:
            return []
        return [np.array([0.0, 0.0, self.pitch])]

    def preserves(self, seam: EllipticSeam, v, tol=1e-9) -> bool:
        """T_v(Sigma) = Sigma for v in Lambda."""
        v = np.asarray(v, dtype=float)
        if self.pitch is None:
            return bool(np.allclose(v, 0.0, atol=tol))
        return abs(v[0]) < tol and abs(v[1]) < tol and \
            abs(v[2] / self.pitch - round(v[2] / self.pitch)) < tol


def vacuum_measure(bounding_volume: float, lattice: Lattice) -> float:
    """vol(G) for G = (M+ u_S M-) \\ Lambda.

    Lambda is discrete, hence Lebesgue-null, so vol(G) = vol(M) for every
    lattice: 'vol(G) > 0' holds automatically and constrains nothing
    (README, issue 3).
    """
    return float(bounding_volume)
