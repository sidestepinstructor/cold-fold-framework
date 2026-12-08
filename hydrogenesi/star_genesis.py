"""Star genesis: first fork, fission/fusion, the pulsar (Math doc sections V-VII).

Every formula in this module is standard physics and is validated against
published values in validation.csv.
"""
from __future__ import annotations
import math
import numpy as np

# --- constants (SI unless noted) -----------------------------------------
G = 6.67430e-11
C_CGS = 2.99792458e10
M_SUN = 1.98892e30
R_SUN = 6.957e8
L_SUN = 3.828e26
YEAR = 3.155693e7

CNO_NET_MEV = 26.73          # 4 1H -> 4He + 2e+ + 2nu + 3gamma
BINDING_PEAK = ("Fe-56", 8.790)   # MeV/nucleon; see README, issue 5
CNO_CYCLE = [
    ("12C + 1H -> 13N + gamma", "capture"),
    ("13N -> 13C + e+ + nu",    "beta+"),
    ("13C + 1H -> 14N + gamma", "capture"),
    ("14N + 1H -> 15O + gamma", "capture"),
    ("15O -> 15N + e+ + nu",    "beta+"),
    ("15N + 1H -> 12C + 4He",   "carbon restored"),
]


def fissility(Z: int, A: int) -> float:
    """Liquid-drop fissility, x = Z^2 / (50.883 A (1 - 1.7826 I^2)), I=(N-Z)/A.

    x < 1 barrier intact; x = 1 primordial apex (bifurcation); x > 1 no-return.
    """
    N = A - Z
    I = (N - Z) / A
    return Z * Z / (50.883 * A * (1.0 - 1.7826 * I * I))


def first_fork(x: float, contracting: bool = False) -> str:
    """The First Fork at x = 1."""
    if x > 1.0:
        return "no_return_nuclear"
    if contracting:
        return "t_tauri"
    return "double_cno"


def kelvin_helmholtz_time(M=M_SUN, R=R_SUN, L=L_SUN) -> float:
    """tau_KH = G M^2 / (R L), seconds. T-Tauri timescale."""
    return G * M * M / (R * L)


def fission_energy_mev(m_parent_u: float, m1_u: float, m2_u: float) -> float:
    """dE = dm c^2 with dm in atomic mass units (931.494 MeV/u)."""
    return (m_parent_u - (m1_u + m2_u)) * 931.49410242


def fusion_energy_mev(m1_u: float, m2_u: float, m_prod_u: float) -> float:
    return (m1_u + m2_u - m_prod_u) * 931.49410242


def homogeneous_state():
    """|Psi> = (1/sqrt2)(|Psi+> + |Psi->): symmetric superposition, the state
    of readiness for the split. Returns (amplitudes, norm)."""
    amp = np.array([1.0, 1.0]) / math.sqrt(2.0)
    return amp, float(np.sum(np.abs(amp) ** 2))


# --- the pulsar -----------------------------------------------------------

def moment_of_inertia(M: float, R: float) -> float:
    return 0.4 * M * R * R


def omega_from_L(L: float, M: float, R: float) -> float:
    """omega = L / I = 5L / (2 M R^2)."""
    return L / moment_of_inertia(M, R)


def spin_up_ratio(R_initial: float, R_final: float) -> float:
    """L = I omega conserved => omega ratio = (R_i / R_f)^2."""
    return (R_initial / R_final) ** 2


def period(omega: float) -> float:
    """P = 2 pi / omega."""
    return 2 * math.pi / omega


def dipole_spindown_cgs(B_gauss: float, R_cm: float, P_s: float) -> float:
    """-dE_rot/dt = (32 pi^4 / 3 c^3) B^2 R^6 / P^4, erg/s (CGS)."""
    return (32 * math.pi ** 4 / (3 * C_CGS ** 3)) * B_gauss ** 2 * R_cm ** 6 / P_s ** 4


PULSAR_SIGILS = {"vessel": "neutron star envelope",
                 "replicating_core": "degenerate core",
                 "expression": "pulsed EM emission"}
