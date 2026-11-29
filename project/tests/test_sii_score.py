from src.scoring.sii_score import (
    individual_sis,
    business_sis,
    epi_green_context,
)


def test_individual_sis():
    result = individual_sis(0.60, 60)
    assert result["score"] == 46.0


def test_individual_score_boundaries():
    assert individual_sis(1, 0)["score"] == 0
    assert individual_sis(0, 100)["score"] == 100


def test_business_sis():
    result = business_sis(0.40, 80, 60)
    assert result["score"] == 69.0


def test_business_score_boundaries():
    assert business_sis(1, 0, 0)["score"] == 0
    assert business_sis(0, 100, 100)["score"] == 100


def test_invalid_probability():
    try:
        individual_sis(1.5, 50)
    except ValueError:
        return
    assert False, "Invalid probability should raise ValueError"


def test_invalid_score():
    try:
        business_sis(0.5, 120, 50)
    except ValueError:
        return
    assert False, "Score above 100 should raise ValueError"


def test_epi_green_context():
    assert epi_green_context(65.5) == 65.5
