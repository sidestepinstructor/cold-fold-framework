"""Structural checks for origin_math_verification.py: the numbers are derived, and
the checks fail when the structure is broken (mutation tests)."""
import math

import pytest

import origin_math_verification as om

ROT60 = tuple((i + 1) % 6 for i in range(6))
ROT120 = tuple((i + 2) % 6 for i in range(6))
MIRROR = tuple((-i) % 6 for i in range(6))


# ── group structure ─────────────────────────────────────────────────────────
def test_enumerated_fold_group_satisfies_the_axioms():
    elements = om.enumerate_group(om.FOLD_GENERATORS)
    identity = om.validate_group(elements)
    assert identity == tuple(range(6))


def test_order_agrees_with_an_independent_count():
    elements = om.enumerate_group(om.FOLD_GENERATORS)
    assert len(elements) == om.orbit_stabilizer_order(elements)


@pytest.mark.parametrize("generators,order", [
    ((ROT120, MIRROR), 6),    # D_3: symmetries of a triangle
    ((ROT60, MIRROR), 12),    # D_6: symmetries of a hexagon / hexagram
    ((ROT120,), 3),           # Z_3 alone
    ((MIRROR,), 2),           # Z_2 alone
])
def test_enumeration_reproduces_known_group_orders(generators, order):
    assert len(om.enumerate_group(generators)) == order


def test_mutation_missing_element_breaks_closure():
    elements = om.enumerate_group((ROT60, MIRROR))
    with pytest.raises(AssertionError, match="not closed"):
        om.validate_group(elements[:-1])


def test_mutation_duplicate_element_is_detected():
    elements = om.enumerate_group(om.FOLD_GENERATORS)
    with pytest.raises(AssertionError, match="duplicate"):
        om.validate_group(elements + [elements[0]])


def test_mutation_corrupted_product_is_detected():
    elements = om.enumerate_group(om.FOLD_GENERATORS)
    a, b = elements[1], elements[2]

    def broken(p, q):
        return ("INVALID_ELEMENT",) if (p, q) == (a, b) else om.compose(p, q)

    with pytest.raises(AssertionError, match="not closed"):
        om.validate_group(elements, multiply=broken)


def test_section1_fails_when_generators_do_not_give_the_claimed_group(monkeypatch):
    monkeypatch.setattr(om, "FOLD_GENERATORS", (ROT120, MIRROR))
    monkeypatch.setattr(om, "CLAIMED_FOLD_GROUP", ("D_6", 12))
    v = om.OriginMathVerification()
    assert v.verify_fold_topology() is None
    assert v.failed == 1 and "order 6" in v.results["§1_Fold_Topology"]["error"]


def test_section1_passes_when_generators_give_the_claimed_group(monkeypatch):
    monkeypatch.setattr(om, "FOLD_GENERATORS", (ROT60, MIRROR))
    monkeypatch.setattr(om, "CLAIMED_FOLD_GROUP", ("D_6", 12))
    v = om.OriginMathVerification()
    assert v.verify_fold_topology()["derived_order"] == 12
    assert v.passed == 1


# ── force law ───────────────────────────────────────────────────────────────
def test_fall_off_is_measured_as_inverse_square_in_3d():
    assert abs(om.derived_force_exponent(dim=3) + 2.0) < 0.1


def test_exponent_comes_from_the_dimension():
    # same counting procedure in a plane: rays spread over a circle, so r^-1
    assert abs(om.derived_force_exponent(dim=2) + 1.0) < 0.1


def test_mutation_wrong_exponent_fails_the_check():
    def one_over_r(r, dim=3):
        return 1.0e6 / r
    with pytest.raises(AssertionError, match="expected r\\^-2"):
        om.check_inverse_square(measure=one_over_r)


def test_mutation_leaking_flux_fails_the_check():
    def leaking(r, dim=3):  # flux lost on the way out
        return om.detector_hits(r, dim=dim) * math.exp(-r / 8.0)
    with pytest.raises(AssertionError, match="expected r\\^-2"):
        om.check_inverse_square(measure=leaking)


def test_section2_reports_failure_when_the_measurement_is_wrong(monkeypatch):
    monkeypatch.setattr(om, "detector_hits", lambda r, dim=3, **k: 1.0e6 / r)
    v = om.OriginMathVerification()
    assert v.verify_vacuum_dynamo() is None
    assert v.failed == 1


# ── §3 AGN ignition ─────────────────────────────────────────────────────────
def test_section3_eddington_luminosity_is_si_with_c():
    v = om.OriginMathVerification()
    result = v.verify_agn_ignition()
    assert result["status"] == "PASS" and result["bondi_over_eddington"] > 1
    # L_Edd per solar mass is about 1.26e31 W with the proton-mass form; the
    # electron-scattering opacity form used here gives ~1.47e31 W
    L_per_msun = 4 * math.pi * om.OriginMathVerification.G * om.OriginMathVerification.M_sun \
        * om.OriginMathVerification.c / 0.034
    assert 1.2e31 < L_per_msun < 1.6e31


def test_mutation_thin_medium_fails_section3(monkeypatch):
    monkeypatch.setattr(om.OriginMathVerification, "AGN_RHO_INFINITY", 1e-27)
    v = om.OriginMathVerification()
    assert v.verify_agn_ignition() is None
    assert "below the Eddington rate" in v.results["§3_AGN_Ignition"]["error"]
