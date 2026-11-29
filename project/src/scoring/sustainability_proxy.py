"""A5 - the documented sustainability-context proxy.

There is no ground-truth sustainability label for an individual or a firm in
this project. What exists is a transparent, documented proxy assembled from
real inputs at their own observation level:

* country environmental performance (EPI 2026 snapshot),
* country climate readiness and vulnerability (ND-GAIN, latest available year),
* country business conditions (Enterprise Surveys country-survey aggregates),
* an entity efficiency input that the user supplies explicitly.

The proxy carries no claim of measurement. It is surfaced verbatim by the API
and repeated as guardrail copy in the UI so a score cannot be read as an
official rating.
"""

from __future__ import annotations

SUSTAINABILITY_PROXY = {
    "label": "Sustainability context proxy",
    "ground_truth_label_available": False,
    "statement": (
        "No ground-truth sustainability label exists for this entity. This score is "
        "a documented proxy built from real country context and a user-supplied "
        "efficiency input; it is not a measured or audited sustainability rating."
    ),
    "inputs": [
        {
            "key": "epi_overall_score",
            "level": "country",
            "source": "EPI 2026 snapshot",
            "role": "environmental performance context",
            "measured": True,
        },
        {
            "key": "nd_gain_readiness",
            "level": "country",
            "source": "ND-GAIN, latest available year per country",
            "role": "adaptation readiness context",
            "measured": True,
        },
        {
            "key": "enterprise_survey_aggregates",
            "level": "country survey aggregate",
            "source": "Enterprise Surveys",
            "role": "business environment context; never firm-level prediction",
            "measured": True,
        },
        {
            "key": "resource_efficiency_score",
            "level": "entity",
            "source": "user supplied",
            "role": "entity efficiency input",
            "measured": False,
        },
    ],
    "business_weights": {
        "credit_access_gap": 0.35,
        "resource_efficiency": 0.45,
        "green_context": 0.20,
        "note": "Heuristic weights from the existing SIS formula; not empirically validated.",
    },
    "individual_weights": {
        "access_gap": 0.70,
        "green_context": 0.30,
        "note": "Heuristic weights from the existing SIS formula; not empirically validated.",
    },
    "guardrails": [
        "Business inputs are a manual scenario, not a firm record.",
        "Country aggregates are never treated as entity-level measurements.",
        "EPI is environmental performance, not climate readiness or a sustainability rating.",
        "The proxy must not be presented as an official ranking or certification.",
    ],
}
