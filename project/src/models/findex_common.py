"""Shared data preparation, model specifications and metric helpers.

Every number produced by the Phase A pipeline comes from these helpers so the
training comparison, the API metadata and the explanation reference are all
built from the same definitions.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

RANDOM_STATE = 42
TEST_SIZE = 0.20
FOLDS = 5

# A2 — age bounds. Findex interviews adults. Values below 15 are not adults and
# values above 100 are outside the documented survey range; both are excluded
# (never clamped) so the policy cannot invent an age. See
# reports/model_comparison.md for the observed counts.
AGE_MIN = 15
AGE_MAX = 100

NUMERIC_FEATURES = ["age"]
CATEGORICAL_FEATURES = ["female", "educ", "inc_q", "emp_in", "urbanicity"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

TARGETS: dict[str, dict] = {
    "has_account": {"source": "account", "mapping": {1: 1, 0: 0}, "label": "Account ownership"},
    "formal_savings": {"source": "fin17a", "mapping": {1: 1, 2: 0}, "label": "Formal savings"},
    "formal_borrowing": {"source": "fin22a", "mapping": {1: 1, 2: 0}, "label": "Formal borrowing"},
    "uses_digital_payment": {"source": "anydigpayment", "mapping": {1: 1, 0: 0}, "label": "Digital payments"},
}

# Human-readable grouping of the one-hot columns. Contributions are summed over
# these groups so the output has six drivers, not fourteen encoded columns.
DRIVER_LABELS = {
    "age": "Age",
    "female": "Sex",
    "educ": "Education",
    "inc_q": "Income quintile",
    "emp_in": "Employment status",
    "urbanicity": "Urban or rural residence",
}

HGB_GRID: tuple[dict, ...] = (
    {"learning_rate": 0.05, "max_leaf_nodes": 15},
    {"learning_rate": 0.05, "max_leaf_nodes": 31},
    {"learning_rate": 0.10, "max_leaf_nodes": 15},
    {"learning_rate": 0.10, "max_leaf_nodes": 31},
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_findex_frame(path: Path) -> tuple[pd.DataFrame, dict]:
    """Load the Findex extract and apply the documented age rule.

    Returns the filtered frame plus an audit record so the exclusion counts are
    reported rather than silently dropped.
    """
    frame = pd.read_csv(path, low_memory=False)
    missing = [column for column in FEATURES + ["economycode", "wgt"] if column not in frame.columns]
    missing += [config["source"] for config in TARGETS.values() if config["source"] not in frame.columns]
    if missing:
        raise ValueError(f"Missing required columns: {sorted(set(missing))}")

    frame["age"] = pd.to_numeric(frame["age"], errors="coerce")
    frame["wgt"] = pd.to_numeric(frame["wgt"], errors="coerce")
    frame["economycode"] = frame["economycode"].astype("string")

    total = len(frame)
    age_missing = int(frame["age"].isna().sum())
    under = int((frame["age"] < AGE_MIN).sum())
    over = int((frame["age"] > AGE_MAX).sum())
    frame = frame[frame["age"].between(AGE_MIN, AGE_MAX)].copy()

    # Numeric codes stay float so genuinely missing responses survive to the
    # pipeline's most-frequent imputer; they are never silently recoded.
    for column in CATEGORICAL_FEATURES:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").astype(float)

    if frame["economycode"].isna().any():
        raise ValueError("Some observations have missing country identifiers.")
    if (frame["wgt"].dropna() <= 0).any():
        raise ValueError("Non-positive survey weights found.")

    audit = {
        "input_rows": total,
        "excluded_age_missing": age_missing,
        "excluded_age_below_min": under,
        "excluded_age_above_max": over,
        "rows_after_age_rule": len(frame),
        "age_min": AGE_MIN,
        "age_max": AGE_MAX,
    }
    return frame, audit


def target_arrays(frame: pd.DataFrame, target: str) -> tuple[pd.DataFrame, pd.Series, pd.Series, pd.Series]:
    """Usable rows for one target: explicit yes/no answers, positive weight."""
    config = TARGETS[target]
    source = pd.to_numeric(frame[config["source"]], errors="coerce")
    y_all = source.map(config["mapping"])
    usable = y_all.notna() & frame["wgt"].notna() & frame["wgt"].gt(0) & frame["economycode"].notna()
    subset = frame.loc[usable]
    return (
        subset[FEATURES].copy(),
        y_all.loc[usable].astype(int),
        subset["wgt"].astype(float),
        subset["economycode"].astype(str),
    )


def logistic_preprocessor(sparse: bool = True) -> ColumnTransformer:
    return ColumnTransformer(
        [
            ("numeric", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), NUMERIC_FEATURES),
            (
                "categorical",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=sparse)),
                    ]
                ),
                CATEGORICAL_FEATURES,
            ),
        ]
    )


def build_logistic(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("preprocessor", logistic_preprocessor()),
            ("classifier", LogisticRegression(max_iter=1000, solver="lbfgs", random_state=seed)),
        ]
    )


def build_hist_gradient_boosting(seed: int, params: dict) -> Pipeline:
    return Pipeline(
        [
            ("preprocessor", logistic_preprocessor(sparse=False)),
            (
                "classifier",
                HistGradientBoostingClassifier(
                    max_iter=200,
                    learning_rate=params["learning_rate"],
                    max_leaf_nodes=params["max_leaf_nodes"],
                    min_samples_leaf=40,
                    l2_regularization=1.0,
                    early_stopping=False,
                    random_state=seed,
                ),
            ),
        ]
    )


def balanced_sample_weights(weights: pd.Series, y: pd.Series) -> np.ndarray:
    """Survey weight * the class factor of `class_weight="balanced"`.

    sklearn's balanced mode uses n_samples / (n_classes * n_class). Applying it
    here explicitly (instead of passing both `class_weight` and
    `sample_weight`) keeps the multiplication auditable: the survey weight
    stays the design weight and the class factor only rescales the two classes.
    """
    y_array = np.asarray(y)
    counts = {value: int((y_array == value).sum()) for value in (0, 1)}
    total = len(y_array)
    factors = {value: total / (2.0 * counts[value]) for value in (0, 1)}
    return np.asarray(weights, dtype=float) * np.array([factors[value] for value in y_array])


def expected_calibration_error(y, probability, weights, bins: int = 10) -> float:
    """Weighted ECE with fixed-width probability bins."""
    y_array = np.asarray(y, dtype=float)
    p_array = np.asarray(probability, dtype=float)
    w_array = np.asarray(weights, dtype=float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    index = np.clip(np.digitize(p_array, edges[1:-1]), 0, bins - 1)
    total = w_array.sum()
    error = 0.0
    for bucket in range(bins):
        mask = index == bucket
        weight = w_array[mask].sum()
        if weight <= 0:
            continue
        observed = np.average(y_array[mask], weights=w_array[mask])
        predicted = np.average(p_array[mask], weights=w_array[mask])
        error += (weight / total) * abs(observed - predicted)
    return float(error)


def evaluate(y, probability, weights) -> dict:
    from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

    return {
        "pr_auc": float(average_precision_score(y, probability, sample_weight=weights)),
        "roc_auc": float(roc_auc_score(y, probability, sample_weight=weights)),
        "brier": float(brier_score_loss(y, probability, sample_weight=weights)),
        "ece": expected_calibration_error(y, probability, weights),
    }


def best_threshold(y, probability, weights) -> tuple[float, float]:
    """Threshold maximising weighted F1 on out-of-fold predictions only."""
    y_array = np.asarray(y, dtype=float)
    p_array = np.asarray(probability, dtype=float)
    w_array = np.asarray(weights, dtype=float)
    candidates = np.unique(np.quantile(p_array, np.linspace(0.02, 0.98, 97)))
    best = (0.5, -1.0)
    for threshold in candidates:
        predicted = p_array >= threshold
        tp = w_array[(predicted == 1) & (y_array == 1)].sum()
        fp = w_array[(predicted == 1) & (y_array == 0)].sum()
        fn = w_array[(predicted == 0) & (y_array == 1)].sum()
        denominator = 2 * tp + fp + fn
        f1 = 0.0 if denominator <= 0 else 2 * tp / denominator
        if f1 > best[1] + 1e-12:
            best = (float(threshold), float(f1))
    return best


def weighted_mean(values: np.ndarray, weights: np.ndarray) -> float:
    return float(np.average(values, weights=weights))
