from fractions import Fraction

import integrated_pipeline as ip


def test_recycle_conserves_total_baryon_number():
    p = ip.IntegratedCosmologicalPipeline(verbose=False)
    cycles = p.stage_7_recycle()["cycles"]
    assert [c["nuclei"] for c in cycles] == [1, 2, 4, 8]
    assert {Fraction(c["B_total"]) for c in cycles} == {Fraction(1)}
    assert [Fraction(c["B_each"]) for c in cycles] == [1, Fraction(1, 2), Fraction(1, 4), Fraction(1, 8)]
