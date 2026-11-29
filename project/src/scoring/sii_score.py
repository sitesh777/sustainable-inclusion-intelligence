from math import isfinite


def validate_range(name, value, minimum, maximum):
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be numeric.")

    if not isfinite(value):
        raise ValueError(f"{name} must be finite.")

    if not minimum <= value <= maximum:
        raise ValueError(
            f"{name} must be between {minimum} and {maximum}."
        )

    return value


def individual_sis(account_access_probability, green_context_score):
    """
    Individual Sustainable Inclusion Score.

    Higher score = greater sustainable inclusion opportunity/priority.
    This is not an individual credit score or lending decision.
    """
    p_account = validate_range(
        "account_access_probability",
        account_access_probability, 0, 1
    )
    green = validate_range(
        "green_context_score", green_context_score, 0, 100
    )

    access_gap = 70 * (1 - p_account)
    green_context = 0.30 * green

    score = access_gap + green_context

    return {
        "score": round(score, 4),
        "access_gap_component": round(access_gap, 4),
        "green_context_component": round(green_context, 4),
        "interpretation": "Higher score indicates greater sustainable inclusion opportunity/priority.",
    }


def business_sis(
    credit_access_probability,
    resource_efficiency_score,
    green_context_score,
):
    """
    Business Sustainable Inclusion Score.

    Inputs must be measured or explicitly supplied.
    No firm-level prediction is inferred from aggregate survey data.
    """
    p_credit = validate_range(
        "credit_access_probability", credit_access_probability, 0, 1
    )
    efficiency = validate_range(
        "resource_efficiency_score", resource_efficiency_score, 0, 100
    )
    green = validate_range(
        "green_context_score", green_context_score, 0, 100
    )

    credit_gap = 35 * (1 - p_credit)
    resource_component = 0.45 * efficiency
    green_component = 0.20 * green

    score = credit_gap + resource_component + green_component

    return {
        "score": round(score, 4),
        "credit_access_gap_component": round(credit_gap, 4),
        "resource_efficiency_component": round(resource_component, 4),
        "green_context_component": round(green_component, 4),
        "interpretation": "Higher score indicates greater sustainable inclusion opportunity/priority.",
    }


def epi_green_context(epi_overall_score):
    """
    Provisional green-context proxy using EPI 2026 overall score.
    EPI score is already on a 0–100 scale.
    """
    return validate_range(
        "epi_overall_score", epi_overall_score, 0, 100
    )
