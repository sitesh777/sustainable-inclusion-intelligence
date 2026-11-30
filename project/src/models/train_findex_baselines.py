"""Phase A — train, compare and document the Findex inclusion classifiers.

Usage (from `project/`):

    python -m src.models.train_findex_baselines --seed 42

What it does
------------
1. Applies the documented age rule (15-100, excluded not clamped) and hashes
   the source extract.
2. Splits complete countries into a development set and a country-disjoint
   holdout before any modelling.
3. Compares the survey-weighted logistic baseline with an explicitly weighted
   balanced logistic model and a small, fixed HistGradientBoosting grid using
   5 country-grouped CV folds on the development countries only.
4. Chooses the decision threshold from out-of-fold predictions (never from the
   holdout) and evaluates every candidate once on the holdout.
5. Applies the promotion rule. Existing artifacts stay in place unless the
   candidate clears every criterion; a backup is kept in models/findex/_previous.
6. Writes reports/model_comparison.md, reports/model_comparison_*.csv and the
   artifact metadata consumed by the API (backend/assets/model_metrics.json).
"""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold

from src.models.findex_common import (
    FEATURES,
    FOLDS,
    HGB_GRID,
    RANDOM_STATE,
    TARGETS,
    TEST_SIZE,
    balanced_sample_weights,
    best_threshold,
    build_hist_gradient_boosting,
    build_logistic,
    evaluate,
    load_findex_frame,
    sha256_file,
    target_arrays,
)
from src.runtime_integrity import sha256_runtime_asset, write_utf8_lf

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/raw/global_findex/extracted/findex_microdata_2025_labelled_update112425.csv"
MODEL_DIR = ROOT / "models/findex"
PREVIOUS_DIR = MODEL_DIR / "_previous"
REPORT_DIR = ROOT / "reports"
ASSET_ROOT = ROOT / "backend/assets"
SPLIT_MANIFEST = REPORT_DIR / "phase3_country_holdout_manifest.csv"

PROMOTION_MIN_PR_GAIN = 0.01
PROMOTION_CLEAR_PR_GAIN = 0.03

CANDIDATES: dict[str, dict] = {
    "logistic_weighted": {
        "family": "logistic",
        "params": {},
        "description": "L2 logistic regression, survey weights only",
    },
    "logistic_balanced": {
        "family": "logistic_balanced",
        "params": {},
        "description": "L2 logistic regression, survey weight x balanced class factor",
    },
}
for grid_index, params in enumerate(HGB_GRID):
    CANDIDATES[f"hgb_lr{params['learning_rate']:.2f}_leaves{params['max_leaf_nodes']}"] = {
        "family": "hgb",
        "params": params,
        "description": (
            f"HistGradientBoosting, lr={params['learning_rate']}, "
            f"leaves={params['max_leaf_nodes']}, 200 iterations"
        ),
    }


def country_split(y: pd.Series, groups: pd.Series, seed: int) -> tuple[np.ndarray, np.ndarray, int]:
    for attempt in range(seed, seed + 30):
        splitter = GroupShuffleSplit(n_splits=1, test_size=TEST_SIZE, random_state=attempt)
        dev_index, holdout_index = next(splitter.split(np.zeros(len(y)), y, groups))
        if y.iloc[dev_index].nunique() == 2 and y.iloc[holdout_index].nunique() == 2:
            dev_countries = set(groups.iloc[dev_index])
            holdout_countries = set(groups.iloc[holdout_index])
            if not dev_countries & holdout_countries:
                return dev_index, holdout_index, attempt
    raise ValueError("Could not create a two-class country-disjoint split.")


def cv_folds(y: pd.Series, groups: pd.Series, seed: int):
    splitter = StratifiedGroupKFold(n_splits=FOLDS, shuffle=True, random_state=seed)
    for train_index, test_index in splitter.split(np.zeros(len(y)), y, groups):
        if y.iloc[train_index].nunique() == 2 and y.iloc[test_index].nunique() == 2:
            yield train_index, test_index


def fit_candidate(name: str, seed: int, X, y, weights):
    spec = CANDIDATES[name]
    if spec["family"] == "logistic":
        model = build_logistic(seed)
        return model.fit(X, y, classifier__sample_weight=weights)
    if spec["family"] == "logistic_balanced":
        model = build_logistic(seed)
        return model.fit(X, y, classifier__sample_weight=balanced_sample_weights(weights, y))
    model = build_hist_gradient_boosting(seed, spec["params"])
    return model.fit(X, y, classifier__sample_weight=weights)


def compare_target(target: str, frame: pd.DataFrame, seed: int) -> dict:
    X, y, weights, groups = target_arrays(frame, target)
    dev_index, holdout_index, split_seed = country_split(y, groups, seed)

    X_dev = X.iloc[dev_index]
    y_dev = y.iloc[dev_index]
    w_dev = weights.iloc[dev_index]
    g_dev = groups.iloc[dev_index]
    X_hold = X.iloc[holdout_index]
    y_hold = y.iloc[holdout_index]
    w_hold = weights.iloc[holdout_index]

    fold_rows: list[dict] = []
    oof: dict[str, np.ndarray] = {name: np.zeros(len(y_dev)) for name in CANDIDATES}
    oof_seen = {name: np.zeros(len(y_dev), dtype=bool) for name in CANDIDATES}

    for fold_index, (train_index, test_index) in enumerate(cv_folds(y_dev, g_dev, seed), start=1):
        for name in CANDIDATES:
            model = fit_candidate(
                name,
                seed,
                X_dev.iloc[train_index],
                y_dev.iloc[train_index],
                w_dev.iloc[train_index],
            )
            probability = model.predict_proba(X_dev.iloc[test_index])[:, 1]
            oof[name][test_index] = probability
            oof_seen[name][test_index] = True
            fold_rows.append(
                {
                    "target": target,
                    "candidate": name,
                    "fold": fold_index,
                    **evaluate(y_dev.iloc[test_index], probability, w_dev.iloc[test_index]),
                }
            )

    if not all(oof_seen[name].all() for name in CANDIDATES):
        raise RuntimeError(f"{target}: out-of-fold predictions are incomplete")

    summary_rows = []
    for name in CANDIDATES:
        metrics = evaluate(y_dev, oof[name], w_dev)
        fold_metrics = [row for row in fold_rows if row["candidate"] == name]
        summary_rows.append(
            {
                "target": target,
                "candidate": name,
                "family": CANDIDATES[name]["family"],
                "description": CANDIDATES[name]["description"],
                "pr_auc_mean": float(np.mean([row["pr_auc"] for row in fold_metrics])),
                "pr_auc_sd": float(np.std([row["pr_auc"] for row in fold_metrics], ddof=1)),
                "pr_auc_oof": metrics["pr_auc"],
                "roc_auc_oof": metrics["roc_auc"],
                "brier_oof": metrics["brier"],
                "ece_oof": metrics["ece"],
                "min_fold_pr_auc": float(min(row["pr_auc"] for row in fold_metrics)),
            }
        )

    baseline = next(row for row in summary_rows if row["candidate"] == "logistic_weighted")
    tree_rows = [row for row in summary_rows if row["family"] == "hgb"]
    best_tree = max(tree_rows, key=lambda row: row["pr_auc_mean"])

    holdout_rows = []
    for name in ("logistic_weighted", "logistic_balanced", best_tree["candidate"]):
        model = fit_candidate(name, seed, X_dev, y_dev, w_dev)
        probability = model.predict_proba(X_hold)[:, 1]
        holdout_rows.append(
            {"target": target, "candidate": name, **evaluate(y_hold, probability, w_hold)}
        )

    baseline_holdout = next(row for row in holdout_rows if row["candidate"] == "logistic_weighted")
    tree_holdout = next(row for row in holdout_rows if row["candidate"] == best_tree["candidate"])

    fold_gains = [
        tree["pr_auc"] - base["pr_auc"]
        for tree, base in zip(
            [row for row in fold_rows if row["candidate"] == best_tree["candidate"]],
            [row for row in fold_rows if row["candidate"] == "logistic_weighted"],
        )
    ]
    pr_gain = best_tree["pr_auc_mean"] - baseline["pr_auc_mean"]
    criteria = {
        "pr_auc_gain_at_least_0.01": pr_gain >= PROMOTION_MIN_PR_GAIN,
        "gain_not_from_single_fold": min(fold_gains) > 0,
        "brier_not_worse": best_tree["brier_oof"] <= baseline["brier_oof"] + 1e-12,
        "ece_not_worse": best_tree["ece_oof"] <= baseline["ece_oof"] + 1e-12,
        "holdout_pr_auc_gain": tree_holdout["pr_auc"] > baseline_holdout["pr_auc"],
    }
    criteria_all_met = all(criteria.values())

    if criteria_all_met and pr_gain >= PROMOTION_CLEAR_PR_GAIN:
        decision = "promote_tree"
        reason = (
            "Tree candidate clears every criterion with a clear margin "
            f"(+{pr_gain:.4f} mean PR-AUC across {FOLDS} folds)."
        )
        explainability = (
            "A promoted tree model would be explained per request with exact "
            "TreeSHAP contributions grouped to the six drivers, plus the same "
            "baseline-plus-contributions reconciliation test."
        )
    elif criteria_all_met:
        decision = "keep_logistic_marginal_tree"
        reason = (
            "Tree candidate meets the numerical criteria but only marginally "
            f"(+{pr_gain:.4f} mean PR-AUC, below the {PROMOTION_CLEAR_PR_GAIN:.2f} clear-win bar). "
            "Kept the logistic model so per-request drivers stay exactly additive."
        )
        explainability = "Not applicable: logistic retained."
    else:
        decision = "keep_logistic"
        failed = ", ".join(key for key, value in criteria.items() if not value)
        reason = f"Candidate did not clear: {failed}."
        explainability = "Not applicable: logistic retained."

    threshold, oof_f1 = best_threshold(y_dev, oof["logistic_weighted"], w_dev)

    return {
        "target": target,
        "split_seed": split_seed,
        "rows": int(len(X)),
        "countries": int(groups.nunique()),
        "dev_rows": int(len(X_dev)),
        "dev_countries": int(g_dev.nunique()),
        "holdout_rows": int(len(X_hold)),
        "holdout_countries": int(groups.iloc[holdout_index].nunique()),
        "positive_rate_unweighted": float(y.mean()),
        "positive_rate_weighted": float(np.average(y, weights=weights)),
        "folds": fold_rows,
        "summary": summary_rows,
        "best_tree": best_tree["candidate"],
        "holdout": holdout_rows,
        "fold_gains": fold_gains,
        "criteria": criteria,
        "pr_gain": pr_gain,
        "decision": decision,
        "reason": reason,
        "explainability_plan": explainability,
        "threshold": threshold,
        "threshold_oof_f1": oof_f1,
    }


def deployed_artifact_metrics(target: str, frame: pd.DataFrame, manifest: pd.DataFrame) -> dict:
    """Measure the deployed artifact on the countries recorded as its holdout."""
    artifact = MODEL_DIR / f"{target}_logistic_baseline.joblib"
    record = manifest[manifest.target == target]
    test_countries = set(record.loc[record.split == "test", "economycode"])
    train_countries = set(record.loc[record.split == "train", "economycode"])
    if not test_countries:
        raise ValueError(f"No recorded holdout countries for {target}")

    X, y, weights, groups = target_arrays(frame, target)
    mask = groups.isin(test_countries)
    model = joblib.load(artifact)
    probability = model.predict_proba(X.loc[mask])[:, 1]
    metrics = evaluate(y.loc[mask], probability, weights.loc[mask])

    edges = np.linspace(0, 1, 11)
    index = np.clip(np.digitize(probability, edges[1:-1]), 0, 9)
    w_test = weights.loc[mask].to_numpy()
    y_test = y.loc[mask].to_numpy()
    bins = []
    for bucket in range(10):
        selected = index == bucket
        if not selected.any():
            continue
        bins.append(
            {
                "lower": float(edges[bucket]),
                "upper": float(edges[bucket + 1]),
                "mean_predicted": float(np.average(probability[selected], weights=w_test[selected])),
                "observed_rate": float(np.average(y_test[selected], weights=w_test[selected])),
                "weight_share": float(w_test[selected].sum() / w_test.sum()),
                "rows": int(selected.sum()),
            }
        )

    return {
        "artifact": artifact.name,
        "metrics": metrics,
        "calibration_bins": bins,
        "training_data": {
            "observations": int(len(X)),
            "countries": int(groups.nunique()),
            "train_rows": int(groups.isin(train_countries).sum()),
            "test_rows": int(mask.sum()),
            "train_countries": len(train_countries),
            "test_countries": len(test_countries),
        },
    }


def fmt(value: float, digits: int = 4) -> str:
    return f"{value:.{digits}f}"


def write_report(results: list[dict], deployed: dict[str, dict], audit: dict, data_hash: str, seed: int) -> None:
    lines = [
        "# Model comparison - Findex inclusion classifiers",
        "",
        f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} - seed {seed} - "
        f"source SHA-256 `{data_hash}`.",
        "",
        "## Protocol",
        "",
        f"- Age rule (A2): keep ages {audit['age_min']}-{audit['age_max']}; exclude missing age "
        f"({audit['excluded_age_missing']:,}), below {audit['age_min']} ({audit['excluded_age_below_min']:,}) "
        f"and above {audit['age_max']} ({audit['excluded_age_above_max']:,}). Rows after the rule: "
        f"{audit['rows_after_age_rule']:,}. Ages are never clamped.",
        "- Complete countries are split into a development set (80%) and a country-disjoint holdout (20%) "
        "before any modelling. The holdout is touched once per candidate.",
        f"- {FOLDS} `StratifiedGroupKFold` folds (country-grouped, stratified) run inside the development "
        "countries only. Fold metrics use the Global Findex survey weight.",
        "- Candidate set is small and fixed: L2 logistic with survey weights, the same logistic with an "
        "explicit survey-weight x balanced-class-factor weight, and a four-point HistGradientBoosting grid "
        "(learning rate 0.05/0.10 x max leaves 15/31, 200 iterations, no early stopping).",
        "- The decision threshold maximises weighted F1 on out-of-fold development predictions. The final "
        "test set is never used to choose a threshold.",
        "- ECE is weighted with ten fixed-width probability bins.",
        "",
        "## Promotion rule (applied per target)",
        "",
        f"1. Mean PR-AUC gain across folds >= {PROMOTION_MIN_PR_GAIN:.2f}.",
        "2. Every individual fold improves (no single-fold gain).",
        "3. Brier and ECE do not get worse on out-of-fold predictions.",
        "4. PR-AUC also improves on the country-disjoint holdout.",
        "5. A tree model must win clearly (>= 0.03) to justify losing exact additive per-request drivers; "
        "a marginal tree win keeps the logistic model.",
        "",
        "## Out-of-fold comparison",
        "",
        "| Target | Candidate | PR-AUC mean +- sd | PR-AUC OOF | ROC-AUC OOF | Brier | ECE | Worst fold PR-AUC |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for result in results:
        for row in result["summary"]:
            lines.append(
                f"| `{result['target']}` | {row['candidate']} | {fmt(row['pr_auc_mean'])} +- {fmt(row['pr_auc_sd'])} | "
                f"{fmt(row['pr_auc_oof'])} | {fmt(row['roc_auc_oof'])} | {fmt(row['brier_oof'])} | "
                f"{fmt(row['ece_oof'])} | {fmt(row['min_fold_pr_auc'])} |"
            )

    lines += [
        "",
        "## Country-disjoint holdout",
        "",
        "| Target | Candidate | PR-AUC | ROC-AUC | Brier | ECE |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for result in results:
        for row in result["holdout"]:
            lines.append(
                f"| `{result['target']}` | {row['candidate']} | {fmt(row['pr_auc'])} | "
                f"{fmt(row['roc_auc'])} | {fmt(row['brier'])} | {fmt(row['ece'])} |"
            )

    lines += [
        "",
        "## Decisions",
        "",
        "| Target | Fold gains (tree - logistic) | Decision | Rationale |",
        "|---|---|---|---|",
    ]
    for result in results:
        gains = ", ".join(f"{gain:+.4f}" for gain in result["fold_gains"])
        lines.append(f"| `{result['target']}` | {gains} | **{result['decision']}** | {result['reason']} |")

    lines += [
        "",
        "## Thresholds (out-of-fold only)",
        "",
        "| Target | Threshold | OOF weighted F1 at threshold |",
        "|---|---:|---:|",
    ]
    for result in results:
        lines.append(f"| `{result['target']}` | {fmt(result['threshold'], 4)} | {fmt(result['threshold_oof_f1'])} |")

    lines += [
        "",
        "## Deployed artifacts measured on their recorded holdout",
        "",
        "The deployed artifacts are unchanged. Their numbers below are recomputed on the country holdout "
        "recorded in `reports/phase3_country_holdout_manifest.csv`, so they are measured evidence rather "
        "than copied constants.",
        "",
        "| Target | PR-AUC | ROC-AUC | Brier | ECE | Holdout rows / countries |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for target, record in deployed.items():
        metrics = record["metrics"]
        training = record["training_data"]
        lines.append(
            f"| `{target}` | {fmt(metrics['pr_auc'])} | {fmt(metrics['roc_auc'])} | {fmt(metrics['brier'])} | "
            f"{fmt(metrics['ece'])} | {training['test_rows']:,} / {training['test_countries']} |"
        )

    lines += [
        "",
        "## Formal borrowing - honest reading",
        "",
        "Formal borrowing remains the hardest target: prevalence is about 10% unweighted and the "
        "behaviour is only weakly predicted by demographics. PR-AUC near prevalence is expected. "
        "No threshold, resampling or feature engineering was tuned to manufacture a better F1; the "
        "comparison reports the observed numbers.",
        "",
        "## Reproduce",
        "",
        "```bash",
        f"python -m src.models.train_findex_baselines --seed {seed}",
        "```",
        "",
    ]
    (REPORT_DIR / "model_comparison.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=RANDOM_STATE, help="Random seed for splits, folds and model fitting")
    parser.add_argument("--targets", nargs="*", default=list(TARGETS), choices=list(TARGETS))
    parser.add_argument("--data", type=Path, default=DATA_PATH)
    args = parser.parse_args()
    seed = args.seed

    if not args.data.is_file():
        raise FileNotFoundError(args.data)

    PREVIOUS_DIR.mkdir(parents=True, exist_ok=True)
    for target in TARGETS:
        artifact = MODEL_DIR / f"{target}_logistic_baseline.joblib"
        backup = PREVIOUS_DIR / artifact.name
        if artifact.is_file() and not backup.is_file():
            shutil.copy2(artifact, backup)

    frame, audit = load_findex_frame(args.data)
    data_hash = sha256_file(args.data)
    manifest = pd.read_csv(SPLIT_MANIFEST)

    results: list[dict] = []
    deployed: dict[str, dict] = {}
    for target in args.targets:
        print(f"\n=== {target} ===", flush=True)
        result = compare_target(target, frame, seed)
        results.append(result)
        deployed[target] = deployed_artifact_metrics(target, frame, manifest)
        print(
            f"logistic OOF PR-AUC {result['summary'][0]['pr_auc_oof']:.4f} - "
            f"best tree {result['best_tree']} {result['pr_gain']:+.4f} - {result['decision']}",
            flush=True,
        )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([row for result in results for row in result["folds"]]).to_csv(
        REPORT_DIR / "model_comparison_folds.csv", index=False
    )
    pd.DataFrame([row for result in results for row in result["summary"]]).to_csv(
        REPORT_DIR / "model_comparison_summary.csv", index=False
    )
    pd.DataFrame([row for result in results for row in result["holdout"]]).to_csv(
        REPORT_DIR / "model_comparison_holdout.csv", index=False
    )
    write_report(results, deployed, audit, data_hash, seed)

    metadata = {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "source": {
            "path": args.data.relative_to(ROOT).as_posix(),
            "sha256": data_hash,
            "age_policy": audit,
        },
        "features": {
            "included": FEATURES,
            "excluded_target_sources": {target: config["source"] for target, config in TARGETS.items()},
            "note": "Target definitions and every direct financial-service field stay out of the predictors.",
        },
        "promotion_rule": {
            "min_mean_pr_auc_gain": PROMOTION_MIN_PR_GAIN,
            "clear_win_pr_auc_gain": PROMOTION_CLEAR_PR_GAIN,
            "require_every_fold_gain": True,
            "require_brier_not_worse": True,
            "require_ece_not_worse": True,
            "require_holdout_gain": True,
        },
        "models": {},
    }

    for result in results:
        target = result["target"]
        record = deployed[target]
        artifact_path = MODEL_DIR / record["artifact"]
        trained_at = datetime.fromtimestamp(artifact_path.stat().st_mtime, tz=timezone.utc).isoformat()
        metadata["models"][target] = {
            "label": TARGETS[target]["label"],
            "target_field": TARGETS[target]["source"],
            "artifact": record["artifact"],
            "artifact_version": "1.0.0",
            "artifact_sha256": sha256_file(artifact_path),
            "trained_at": trained_at,
            "trained_at_source": "artifact file modification time (original training timestamp not recorded)",
            "metrics": record["metrics"],
            "training_data": record["training_data"],
            "evaluation": (
                "recorded country-disjoint holdout from reports/phase3_country_holdout_manifest.csv, "
                "measured on the deployed artifact"
            ),
            "decision_threshold": result["threshold"],
            "threshold_f1_oof": result["threshold_oof_f1"],
            "threshold_selection": "weighted F1 on out-of-fold development predictions; holdout never used",
            "calibration": {
                "method": "weighted expected calibration error, 10 fixed-width bins",
                "bins": record["calibration_bins"],
                "adopted": False,
            },
            "selection": {
                "decision": result["decision"],
                "reason": result["reason"],
                "pr_auc_gain_cv": result["pr_gain"],
                "fold_gains": result["fold_gains"],
                "criteria": result["criteria"],
                "best_tree_candidate": result["best_tree"],
                "explainability_plan": result["explainability_plan"],
            },
        }

    payload = json.dumps(metadata, indent=2)
    ASSET_ROOT.mkdir(parents=True, exist_ok=True)
    metrics_path = ASSET_ROOT / "model_metrics.json"
    write_utf8_lf(metrics_path, payload)
    write_utf8_lf(ASSET_ROOT / "model_metrics.sha256", sha256_runtime_asset(metrics_path) + "\n")
    write_utf8_lf(MODEL_DIR / "model_metrics.json", payload)
    print(f"\nWrote {metrics_path} ({len(payload):,} bytes) and reports/model_comparison.md")


if __name__ == "__main__":
    main()
