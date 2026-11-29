"""Independent, non-destructive Global Findex validation; never writes model artifacts."""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit, logit
from sklearn.compose import ColumnTransformer
from sklearn.isotonic import IsotonicRegression
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, confusion_matrix, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
DATA_2024 = ROOT / "data/raw/global_findex/extracted/findex_microdata_2025_labelled_update112425.csv"
DATA_2021 = ROOT / "data/raw/global_findex/2021/extracted/WLD_2021_FINDEX_v03_M.csv"
OUT = ROOT / "reports/production_validation"
TARGETS = {
    "has_account": ("account", {1: 1, 0: 0}),
    "formal_savings": ("fin17a", {1: 1, 2: 0}),
    "formal_borrowing": ("fin22a", {1: 1, 2: 0}),
    "uses_digital_payment": ("anydigpayment", {1: 1, 0: 0}),
}
FEATURES = ["age", "female", "educ", "inc_q", "emp_in", "urbanicity"]
CATEGORICAL = FEATURES[1:]
SEEDS = [42, 43, 44, 45, 46]
BOOTSTRAPS = 200
MIN_SUBGROUP_N = 500


def load_data(path: Path, columns: list[str], *, wave: str) -> pd.DataFrame:
    wave_columns = ["urbanicity_f2f" if wave == "2021" and name == "urbanicity" else name for name in columns]
    usecols = list(dict.fromkeys(wave_columns + ["wgt", "economycode", "year"]))
    frame = pd.read_csv(path, usecols=usecols, low_memory=False)
    if wave == "2021":
        frame = frame.rename(columns={"urbanicity_f2f": "urbanicity"})
        frame = frame[frame.year.isin([2021, 2022])].copy()
    frame["economycode"] = frame.economycode.astype("string")
    frame["wgt"] = pd.to_numeric(frame.wgt, errors="coerce")
    frame["age"] = pd.to_numeric(frame.age, errors="coerce")
    return frame


def prepare_target(frame: pd.DataFrame, target: str) -> pd.DataFrame:
    source, mapping = TARGETS[target]
    work = frame.copy()
    work["target"] = pd.to_numeric(work[source], errors="coerce").map(mapping)
    usable = work.target.notna() & work.wgt.notna() & work.wgt.gt(0) & work.economycode.notna()
    return work.loc[usable].copy().assign(target=lambda d: d.target.astype(int))


def make_model(features: list[str]) -> Pipeline:
    categorical = [column for column in CATEGORICAL if column in features]
    numeric = [column for column in features if column not in categorical]
    transformers = []
    if numeric:
        transformers.append(("numeric", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), numeric))
    if categorical:
        transformers.append(("categorical", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("encoder", OneHotEncoder(handle_unknown="ignore"))]), categorical))
    return Pipeline([("preprocessor", ColumnTransformer(transformers)), ("classifier", LogisticRegression(max_iter=1000, solver="lbfgs", random_state=42))])


def split_countries(frame: pd.DataFrame, seed: int, test_size: float = .20) -> tuple[np.ndarray, np.ndarray]:
    for attempt in range(seed, seed + 100):
        train, test = next(GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=attempt).split(frame, frame.target, frame.economycode))
        if frame.iloc[train].target.nunique() == 2 and frame.iloc[test].target.nunique() == 2:
            return train, test
    raise ValueError(f"Unable to make two-class country-group split for seed {seed}")


def fit_weighted(frame: pd.DataFrame, features: list[str]) -> Pipeline:
    model = make_model(features)
    model.fit(frame[features], frame.target, classifier__sample_weight=frame.wgt)
    return model


def calibration_models(model: Pipeline, calibration: pd.DataFrame, features: list[str]) -> dict[str, object]:
    p = np.clip(model.predict_proba(calibration[features])[:, list(model.classes_).index(1)], 1e-6, 1 - 1e-6)
    logit_model = LogisticRegression(C=1e6, max_iter=2000, solver="lbfgs")
    logit_model.fit(logit(p).reshape(-1, 1), calibration.target, sample_weight=calibration.wgt)
    isotonic = IsotonicRegression(out_of_bounds="clip")
    isotonic.fit(p, calibration.target, sample_weight=calibration.wgt)
    return {"sigmoid": logit_model, "isotonic": isotonic}


def predict_probability(model: Pipeline, frame: pd.DataFrame, features: list[str]) -> np.ndarray:
    return model.predict_proba(frame[features])[:, list(model.classes_).index(1)]


def calibrate_probability(method: str, calibration: object, probability: np.ndarray) -> np.ndarray:
    clipped = np.clip(probability, 1e-6, 1 - 1e-6)
    if method == "uncalibrated":
        return clipped
    if method == "sigmoid":
        return calibration.predict_proba(logit(clipped).reshape(-1, 1))[:, 1]
    return np.asarray(calibration.predict(clipped), dtype=float).clip(1e-6, 1 - 1e-6)


def metrics(frame: pd.DataFrame, p: np.ndarray) -> dict[str, float]:
    y, w = frame.target.to_numpy(), frame.wgt.to_numpy()
    pred = (p >= .5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1], sample_weight=w).ravel()
    sensitivity = tp / (tp + fn) if tp + fn else np.nan
    specificity = tn / (tn + fp) if tn + fp else np.nan
    clipped_logit = logit(np.clip(p, 1e-6, 1 - 1e-6))
    calibration = LogisticRegression(C=1e6, max_iter=2000, solver="lbfgs")
    calibration.fit(clipped_logit.reshape(-1, 1), y, sample_weight=w)
    bins = np.minimum((p * 10).astype(int), 9)
    ece = 0.0
    for group in np.unique(bins):
        mask = bins == group
        mass = w[mask].sum() / w.sum()
        ece += mass * abs(np.average(p[mask], weights=w[mask]) - np.average(y[mask], weights=w[mask]))
    return {
        "n": int(len(frame)), "countries": int(frame.economycode.nunique()),
        "weighted_prevalence": float(np.average(y, weights=w)),
        "roc_auc": float(roc_auc_score(y, p, sample_weight=w)),
        "average_precision": float(average_precision_score(y, p, sample_weight=w)),
        "brier": float(brier_score_loss(y, p, sample_weight=w)),
        "sensitivity_at_0_5": float(sensitivity), "specificity_at_0_5": float(specificity),
        "confusion_tn": float(tn), "confusion_fp": float(fp), "confusion_fn": float(fn), "confusion_tp": float(tp),
        "calibration_intercept": float(calibration.intercept_[0]), "calibration_slope": float(calibration.coef_[0, 0]),
        "ece_10_bins": float(ece),
    }


def cluster_bootstrap_ci(frame: pd.DataFrame, p: np.ndarray, seed: int, reps: int = BOOTSTRAPS) -> dict[str, list[float]]:
    rng = np.random.default_rng(seed)
    countries = frame.economycode.unique()
    by_country = {code: index for code, index in frame.groupby("economycode", sort=False).groups.items()}
    names = ["roc_auc", "average_precision", "brier", "weighted_prevalence", "sensitivity_at_0_5", "specificity_at_0_5", "calibration_intercept", "calibration_slope"]
    observed = {key: [] for key in names}
    for _ in range(reps):
        sampled = rng.choice(countries, size=len(countries), replace=True)
        idx = np.concatenate([np.asarray(by_country[code], dtype=int) for code in sampled])
        boot = frame.loc[idx].reset_index(drop=True)
        probability = p[idx]
        if boot.target.nunique() < 2:
            continue
        values = metrics(boot, probability)
        for key in names:
            observed[key].append(values[key])
    return {key: [float(np.nanquantile(vals, .025)), float(np.nanquantile(vals, .975))] if vals else [float("nan"), float("nan")] for key, vals in observed.items()}


def subgroup_frames(frame: pd.DataFrame) -> dict[str, pd.Series]:
    age = pd.cut(frame.age, bins=[14, 24, 34, 44, 54, 100], labels=["15-24", "25-34", "35-44", "45-54", "55+"])
    groups = {"sex_code": frame.female.astype("string"), "income_quintile": frame.inc_q.astype("string"), "education_code": frame.educ.astype("string"), "residence_code": frame.urbanicity.astype("string"), "age_band": age.astype("string")}
    groups["sex_by_income"] = frame.female.astype("string") + "×" + frame.inc_q.astype("string")
    return groups


def clustered_rate_intervals(frame: pd.DataFrame, probability: np.ndarray, mask: np.ndarray, seed: int, reps: int = 100) -> dict[str, list[float]]:
    rng = np.random.default_rng(seed)
    subset = frame.loc[mask].reset_index(drop=True)
    p = probability[mask]
    countries = subset.economycode.unique()
    country_rows = {code: np.flatnonzero(subset.economycode.to_numpy() == code) for code in countries}
    values = {key: [] for key in ("prevalence", "fpr", "fnr", "sensitivity", "specificity")}
    for _ in range(reps):
        chosen = rng.choice(countries, size=len(countries), replace=True)
        idx = np.concatenate([country_rows[code] for code in chosen])
        sample, ps = subset.iloc[idx], p[idx]
        y, w = sample.target.to_numpy(), sample.wgt.to_numpy()
        pred = ps >= .5
        pos, neg = y == 1, y == 0
        vals = {
            "prevalence": np.average(y, weights=w),
            "fpr": np.average(pred[neg], weights=w[neg]) if neg.any() else np.nan,
            "fnr": np.average((~pred[pos]), weights=w[pos]) if pos.any() else np.nan,
            "sensitivity": np.average(pred[pos], weights=w[pos]) if pos.any() else np.nan,
            "specificity": np.average((~pred[neg]), weights=w[neg]) if neg.any() else np.nan,
        }
        for key, value in vals.items():
            values[key].append(float(value))
    return {key: [float(np.nanquantile(result, .025)), float(np.nanquantile(result, .975))] for key, result in values.items()}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    columns = FEATURES + [source for source, _ in TARGETS.values()]
    current = load_data(DATA_2024, columns, wave="2024")
    historical = load_data(DATA_2021, columns, wave="2021")
    repeated_rows, calibration_rows, fairness_rows, ablation_rows, temporal_rows = [], [], [], [], []
    cluster_ci_rows = []
    for target in TARGETS:
        data = prepare_target(current, target).reset_index(drop=True)
        primary = None
        for seed in SEEDS:
            dev_idx, test_idx = split_countries(data, seed)
            development, test = data.iloc[dev_idx].reset_index(drop=True), data.iloc[test_idx].reset_index(drop=True)
            train_idx, cal_idx = split_countries(development, seed + 100)
            train, calibration = development.iloc[train_idx], development.iloc[cal_idx]
            if seed == SEEDS[0]:
                assert not set(train.economycode).intersection(calibration.economycode)
                assert not set(train.economycode).intersection(test.economycode)
                assert not set(calibration.economycode).intersection(test.economycode)
            model = fit_weighted(train, FEATURES)
            calibrators = calibration_models(model, calibration, FEATURES)
            raw = predict_probability(model, test, FEATURES)
            cal_predictions = {"uncalibrated": raw}
            cal_predictions["sigmoid"] = calibrate_probability("sigmoid", calibrators["sigmoid"], raw)
            cal_predictions["isotonic"] = calibrate_probability("isotonic", calibrators["isotonic"], raw)
            for method, probability in cal_predictions.items():
                score = metrics(test, probability)
                repeated_rows.append({"target": target, "seed": seed, "method": method, **score})
                if seed == SEEDS[0]:
                    ci = cluster_bootstrap_ci(test, probability, seed + 500, reps=BOOTSTRAPS)
                    for metric_name, limits in ci.items():
                        cluster_ci_rows.append({"target": target, "method": method, "metric": metric_name, "ci_low": limits[0], "ci_high": limits[1], "level": .95, "cluster_unit": "economycode"})
            if seed == SEEDS[0]:
                primary = (train, calibration, test, model, raw)
                for omitted, name in [("female", "without_sex"), ("inc_q", "without_income_quintile"), ("female_inc_q", "without_sex_or_income")]:
                    excluded = {"female", "inc_q"} if omitted == "female_inc_q" else {omitted}
                    features = [f for f in FEATURES if f not in excluded]
                    ablated = fit_weighted(train, features)
                    ablation_rows.append({"target": target, "model_variant": name, **metrics(test, predict_probability(ablated, test, features))})
        assert primary is not None
        train, calibration, test, model, probability = primary
        group_columns = subgroup_frames(test)
        for dimension, labels in group_columns.items():
            for label in labels.dropna().unique():
                mask = labels.eq(label).fillna(False).to_numpy(dtype=bool)
                n = int(mask.sum())
                record = {"target": target, "dimension": dimension, "group": str(label), "n": n, "countries": int(test.loc[mask, "economycode"].nunique()), "minimum_n": MIN_SUBGROUP_N}
                if n < MIN_SUBGROUP_N or np.unique(test.loc[mask, "target"]).size < 2:
                    record.update({"status": "suppressed_small_or_single_class", "roc_auc": np.nan, "average_precision": np.nan, "brier": np.nan, "calibration_intercept": np.nan, "calibration_slope": np.nan, "fpr": np.nan, "fnr": np.nan, "sensitivity": np.nan, "specificity": np.nan})
                else:
                    result = metrics(test.loc[mask].reset_index(drop=True), probability[mask])
                    ci = clustered_rate_intervals(test, probability, mask, 700 + n)
                    record.update({"status": "descriptive; not a fairness determination", "weighted_prevalence": result["weighted_prevalence"], "roc_auc": result["roc_auc"], "average_precision": result["average_precision"], "brier": result["brier"], "calibration_intercept": result["calibration_intercept"], "calibration_slope": result["calibration_slope"], "fpr": 1 - result["specificity_at_0_5"], "fnr": 1 - result["sensitivity_at_0_5"], "sensitivity": result["sensitivity_at_0_5"], "specificity": result["specificity_at_0_5"]})
                    for metric_name, limits in ci.items():
                        record[f"{metric_name}_ci_low"] = limits[0]
                        record[f"{metric_name}_ci_high"] = limits[1]
                fairness_rows.append(record)

        early = prepare_target(historical, target).reset_index(drop=True)
        later = data.copy()
        temporal = fit_weighted(early, FEATURES)
        temporal_probability = predict_probability(temporal, later, FEATURES)
        temporal_rows.append({"target": target, "train_release": "Global Findex 2021 release (2021 and 2022 fieldwork)", "test_release": "Global Findex 2025 release (2024 fieldwork)", "train_n": len(early), "train_countries": int(early.economycode.nunique()), "test_n": len(later), "test_countries": int(later.economycode.nunique()), "shared_countries": int(len(set(early.economycode) & set(later.economycode))), **metrics(later, temporal_probability)})

    pd.DataFrame(repeated_rows).to_csv(OUT / "repeated_country_validation.csv", index=False)
    pd.DataFrame(cluster_ci_rows).to_csv(OUT / "country_clustered_confidence_intervals.csv", index=False)
    pd.DataFrame(fairness_rows).to_csv(OUT / "subgroup_descriptive_metrics.csv", index=False)
    pd.DataFrame(ablation_rows).to_csv(OUT / "sensitive_feature_ablation.csv", index=False)
    pd.DataFrame(temporal_rows).to_csv(OUT / "temporal_validation_2021_to_2024.csv", index=False)
    metadata = {"seeds": SEEDS, "final_test_fraction_by_country": .20, "calibration_country_fraction_of_development": .20, "calibration_methods": ["sigmoid logistic recalibration", "isotonic regression"], "cluster_bootstrap_replicates": BOOTSTRAPS, "cluster_unit": "economycode", "subgroup_minimum_n": MIN_SUBGROUP_N, "notes": ["This is internal retrospective validation, not independent certification.", "Temporal scores are across independent Findex rounds and coding comparability still needs codebook review.", "Country-cluster confidence intervals do not replace official survey design variance estimation.", "Subgroup tables are descriptive and do not establish fairness."]}
    (OUT / "validation_run_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Wrote validation outputs to {OUT}")


if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=UserWarning)
    with threadpool_limits(limits=1):
        main()
