"""Division: symmetry breaking at the seam (Math doc section II, first block).

    G -> H            symmetry group breaks to a subgroup
    R^3 -> M+ u_S M-  space splits at the seam Sigma
    Sigma = dM+ = dM- the seam is the common boundary
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Plane:
    """Plane {x : n.x = d} in R^3."""
    normal: tuple
    offset: float

    def contains(self, x, tol=1e-9) -> bool:
        return abs(float(np.dot(self.normal, x)) - self.offset) < tol


def three_plane_intersection(p1: Plane, p2: Plane, p3: Plane):
    """Solve P1 n P2 n P3 = {O}. Returns (O, unique).

    The intersection is the single point O iff the three normals are linearly
    independent (det != 0). Otherwise the intersection is a line, a plane, or
    empty -- and the arrest point is not defined.
    """
    A = np.array([p1.normal, p2.normal, p3.normal], dtype=float)
    b = np.array([p1.offset, p2.offset, p3.offset], dtype=float)
    det = float(np.linalg.det(A))
    if abs(det) < 1e-12:
        return None, False
    return np.linalg.solve(A, b), True


def symmetry_breaks(order_G: int, order_H: int) -> bool:
    """G -> H requires H to be a subgroup: |H| divides |G| (Lagrange)."""
    return order_G % order_H == 0 and order_H < order_G


@dataclass
class Division:
    """The split of R^3 into M+ and M- glued along the seam."""
    arrest_point: np.ndarray
    group_order: int
    subgroup_order: int

    @property
    def index(self) -> int:
        """[G:H] -- the number of cosets, i.e. how many ways the break went."""
        return self.group_order // self.subgroup_order

    def side(self, x, axis=(0.0, 0.0, 1.0)) -> str:
        """Which half of the division a point lies in, relative to the seam."""
        s = float(np.dot(np.asarray(x, float) - self.arrest_point, axis))
        return "M+" if s > 0 else ("M-" if s < 0 else "Sigma")
