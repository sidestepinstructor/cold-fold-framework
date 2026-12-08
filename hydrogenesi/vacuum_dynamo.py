"""Vacuum and dynamo: the gap drives spin (Math doc section II, later blocks).

    G = (M+ u_S M-) \\ Lambda ,  vol(G) > 0
    L = I omega ,  dL/dt = tau_vacuum
    D = (M, omega, e_3)

The dynamo is the END of the chain
DIVISION -> ARREST -> ELLIPTIC -> LATTICE -> VACUUM -> SPIN -> DYNAMO,
not its premise.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np

CHAIN = ["division", "cold_arrest", "elliptic_seam", "lattice",
         "vacuum", "spin", "dynamo"]


def torque_from_asymmetry(eccentricity: float, k: float = 1.0) -> float:
    """tau_vacuum from the seam's elliptic asymmetry.

    OPERATIONAL: the document asserts that the asymmetry generates torque but
    gives no functional form. Taken proportional to eccentricity, so a circular
    seam (e = 0) generates none -- which is the one property the text does fix.
    """
    return float(k * eccentricity)


def moment_of_inertia(M: float, R: float) -> float:
    """Uniform sphere, I = (2/5) M R^2."""
    return 0.4 * M * R * R


@dataclass
class Dynamo:
    """D = (M, omega, e_3)."""
    M: float
    R: float
    axis: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 1.0]))
    omega: float = 0.0

    @property
    def I(self) -> float:
        return moment_of_inertia(self.M, self.R)

    @property
    def L(self) -> float:
        """L = I omega."""
        return self.I * self.omega

    def spin_up(self, tau: float, duration: float, steps: int = 1000):
        """Integrate dL/dt = tau at fixed I. Returns (t, omega)."""
        t = np.linspace(0.0, duration, steps)
        omega = self.omega + tau * t / self.I
        self.omega = float(omega[-1])
        return t, omega

    def as_tuple(self):
        return (self.M, self.omega, tuple(self.axis))
