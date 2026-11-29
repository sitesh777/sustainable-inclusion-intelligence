"""Exact additive driver explanations for the logistic inclusion models.

A logistic model's decision function is linear in the preprocessed features:

    baseline logit = intercept + mean(x) . coefficient
    predicted logit = baseline logit + sum(coefficient * (x - mean(x)))

The second term is split into the six human-readable drivers defined in
`findex_common.DRIVER_LABELS`, so the returned explanations reconcile exactly
with the model's own logit. Nothing is approximated or sampled.

These are associations in survey data, not causal effects.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.models.findex_common import DRIVER_LABELS, FEATURES

ASSOCIATION_NOTE = "Associations in survey data, not causal effects."


def _feature_driver(feature_name: str) -> str:
    """Map an encoded column such as `categorical__inc_q_3.0` to its driver key."""
    prefix, _, remainder = feature_name.partition("__")
    for key in DRIVER_LABELS:
        if remainder == key or remainder.startswith(f"{key}_"):
            return key
    raise ValueError(f"Unmapped encoded feature: {feature_name} ({prefix})")


def _sigmoid(value: float) -> float:
    return float(1.0 / (1.0 + np.exp(-value)))


def _sentence(label: str, target_label: str, contribution: float) -> str:
    direction = "higher" if contribution > 0 else "lower"
    return (
        f"{label} differs from the average profile and is associated with "
        f"{direction} predicted log-odds of {target_label.lower()} "
        f"({contribution:+.2f}); this is descriptive, not causal."
    )


def explain_row(
    model: Any,
    reference: dict[str, Any],
    target: str,
    row: dict[str, Any],
) -> dict[str, Any]:
    """Explain one profile for one target, reconciling exactly with the model."""
    preprocessor = model.named_steps["preprocessor"]
    classifier = model.named_steps["classifier"]
    frame = pd.DataFrame([{key: row[key] for key in FEATURES}], columns=FEATURES)

    encoded = preprocessor.transform(frame)
    if hasattr(encoded, "toarray"):
        encoded = encoded.toarray()
    encoded = np.asarray(encoded, dtype=float)[0]

    feature_names = list(reference["feature_names"])
    if list(preprocessor.get_feature_names_out()) != feature_names:
        raise ValueError(f"{target}: reference features do not match the artifact")
    mean = np.asarray(reference["weighted_mean"], dtype=float)
    coefficients = np.asarray(classifier.coef_[0], dtype=float)
    if not (len(mean) == len(coefficients) == len(feature_names) == len(encoded)):
        raise ValueError(f"{target}: feature dimensions do not line up")

    per_feature = coefficients * (encoded - mean)
    grouped = {key: 0.0 for key in DRIVER_LABELS}
    for name, value in zip(feature_names, per_feature):
        grouped[_feature_driver(name)] += float(value)

    baseline_logit = float(reference["baseline_logit"])
    predicted_logit = float(baseline_logit + per_feature.sum())
    model_logit = float(classifier.intercept_[0] + encoded @ coefficients)
    probability = float(model.predict_proba(frame)[0, 1])

    target_label = reference["label"]
    drivers = [
        {
            "key": key,
            "label": DRIVER_LABELS[key],
            "contribution": value,
            "direction": "higher" if value > 0 else "lower",
            "sentence": _sentence(DRIVER_LABELS[key], target_label, value),
        }
        for key, value in grouped.items()
    ]
    drivers.sort(key=lambda item: abs(item["contribution"]), reverse=True)

    return {
        "target": target,
        "label": target_label,
        "probability": probability,
        "baseline_probability": _sigmoid(baseline_logit),
        "baseline_logit": baseline_logit,
        "predicted_logit": predicted_logit,
        "drivers": drivers,
        "reconciliation": {
            "contributions_sum": float(per_feature.sum()),
            "model_logit": model_logit,
            "difference": float(predicted_logit - model_logit),
            "exact": bool(abs(predicted_logit - model_logit) < 1e-9),
        },
        "reference": {
            "rows": reference["reference_rows"],
            "countries": reference["reference_countries"],
        },
        "note": ASSOCIATION_NOTE,
    }
