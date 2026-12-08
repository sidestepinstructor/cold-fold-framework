"""Galaxy genesis: AGN capture and the Sister Split (Math doc sections IV, VIII).

    Phi(r) = -GM/r ,  E_bind = -3GM^2/(5R)
    M < M_c: R(core) != core (dormant) ;  M >= M_c: fixed point appears
    Omega = J / J_c :  Omega >= 1 Living ; Omega < 1 Quasar -> (kappa) Elliptical | Magnetar
"""
from __future__ import annotations
from dataclasses import dataclass
from .star_genesis import G


def potential(M: float, r: float) -> float:
    """Newtonian point potential, Phi(r) = -GM/r."""
    return -G * M / r


def binding_energy(M: float, R: float) -> float:
    """Uniform sphere, E_bind = -3GM^2/(5R). Deepens as M rises and R falls."""
    return -3.0 * G * M * M / (5.0 * R)


def agn_captured(M: float, M_c: float) -> bool:
    """Phase transition at M = M_c: below it no fixed point, above it one
    appears and the core shifts from accumulating to replicating."""
    return M >= M_c


GALACTIC_SIGILS = {"vessel": "accreting disk",
                   "replicating_core": "captured AGN core",
                   "expression": "relativistic jets"}


@dataclass(frozen=True)
class SplitOutcome:
    branch: str
    omega: float
    kappa: float | None = None


def sister_split(J: float, J_c: float, kappa: float | None = None) -> SplitOutcome:
    """The First Fork at galactic scale. Same bifurcation, different parameter."""
    Omega = J / J_c
    if Omega >= 1.0:
        return SplitOutcome("living", Omega)
    if kappa is None:
        return SplitOutcome("quasar", Omega)
    if kappa < 1.0:
        return SplitOutcome("elliptical_apex", Omega, kappa)
    return SplitOutcome("magnetar", Omega, kappa)


BIFURCATION_TABLE = [
    {"scale": "atomic/stellar", "parameter": "x = Z^2/(50.883 A (1-1.7826 I^2))",
     "success": "CNO / T-Tauri", "confinement": "no-return nuclear"},
    {"scale": "galactic", "parameter": "Omega = J/J_c",
     "success": "Living", "confinement": "Quasar -> Magnetar"},
]

CONFINEMENT_MEMBERS = ("quasar", "magnetar")   # elliptical_apex is the EXIT
