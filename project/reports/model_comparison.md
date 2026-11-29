# Model comparison - Findex inclusion classifiers

Generated 2026-11-29 16:59 UTC - seed 42 - source SHA-256 `59f22173a99edf1206504e50cb9329147eae5e944bd6b75c16df5c1b2034472a`.

## Protocol

- Age rule (A2): keep ages 15-100; exclude missing age (0), below 15 (0) and above 100 (0). Rows after the rule: 144,090. Ages are never clamped.
- Complete countries are split into a development set (80%) and a country-disjoint holdout (20%) before any modelling. The holdout is touched once per candidate.
- 5 `StratifiedGroupKFold` folds (country-grouped, stratified) run inside the development countries only. Fold metrics use the Global Findex survey weight.
- Candidate set is small and fixed: L2 logistic with survey weights, the same logistic with an explicit survey-weight x balanced-class-factor weight, and a four-point HistGradientBoosting grid (learning rate 0.05/0.10 x max leaves 15/31, 200 iterations, no early stopping).
- The decision threshold maximises weighted F1 on out-of-fold development predictions. The final test set is never used to choose a threshold.
- ECE is weighted with ten fixed-width probability bins.

## Promotion rule (applied per target)

1. Mean PR-AUC gain across folds >= 0.01.
2. Every individual fold improves (no single-fold gain).
3. Brier and ECE do not get worse on out-of-fold predictions.
4. PR-AUC also improves on the country-disjoint holdout.
5. A tree model must win clearly (>= 0.03) to justify losing exact additive per-request drivers; a marginal tree win keeps the logistic model.

## Out-of-fold comparison

| Target | Candidate | PR-AUC mean +- sd | PR-AUC OOF | ROC-AUC OOF | Brier | ECE | Worst fold PR-AUC |
|---|---|---:|---:|---:|---:|---:|---:|
| `has_account` | logistic_weighted | 0.8665 +- 0.0169 | 0.8647 | 0.7492 | 0.1790 | 0.0114 | 0.8450 |
| `has_account` | logistic_balanced | 0.8666 +- 0.0169 | 0.8651 | 0.7494 | 0.2144 | 0.1832 | 0.8451 |
| `has_account` | hgb_lr0.05_leaves15 | 0.8725 +- 0.0177 | 0.8704 | 0.7583 | 0.1758 | 0.0080 | 0.8506 |
| `has_account` | hgb_lr0.05_leaves31 | 0.8717 +- 0.0178 | 0.8698 | 0.7575 | 0.1761 | 0.0079 | 0.8495 |
| `has_account` | hgb_lr0.10_leaves15 | 0.8719 +- 0.0177 | 0.8699 | 0.7577 | 0.1761 | 0.0091 | 0.8499 |
| `has_account` | hgb_lr0.10_leaves31 | 0.8705 +- 0.0176 | 0.8686 | 0.7557 | 0.1769 | 0.0119 | 0.8487 |
| `formal_savings` | logistic_weighted | 0.4186 +- 0.0614 | 0.4074 | 0.7144 | 0.1507 | 0.0071 | 0.3645 |
| `formal_savings` | logistic_balanced | 0.4181 +- 0.0616 | 0.4105 | 0.7174 | 0.2040 | 0.2227 | 0.3646 |
| `formal_savings` | hgb_lr0.05_leaves15 | 0.4198 +- 0.0658 | 0.4072 | 0.7127 | 0.1511 | 0.0150 | 0.3593 |
| `formal_savings` | hgb_lr0.05_leaves31 | 0.4160 +- 0.0654 | 0.4038 | 0.7104 | 0.1516 | 0.0166 | 0.3568 |
| `formal_savings` | hgb_lr0.10_leaves15 | 0.4177 +- 0.0668 | 0.4048 | 0.7106 | 0.1515 | 0.0169 | 0.3567 |
| `formal_savings` | hgb_lr0.10_leaves31 | 0.4115 +- 0.0654 | 0.3997 | 0.7074 | 0.1523 | 0.0196 | 0.3527 |
| `formal_borrowing` | logistic_weighted | 0.1607 +- 0.0145 | 0.1586 | 0.6531 | 0.0852 | 0.0012 | 0.1393 |
| `formal_borrowing` | logistic_balanced | 0.1603 +- 0.0144 | 0.1590 | 0.6548 | 0.2198 | 0.3555 | 0.1390 |
| `formal_borrowing` | hgb_lr0.05_leaves15 | 0.1680 +- 0.0186 | 0.1651 | 0.6714 | 0.0847 | 0.0046 | 0.1387 |
| `formal_borrowing` | hgb_lr0.05_leaves31 | 0.1624 +- 0.0165 | 0.1603 | 0.6662 | 0.0850 | 0.0071 | 0.1374 |
| `formal_borrowing` | hgb_lr0.10_leaves15 | 0.1640 +- 0.0172 | 0.1618 | 0.6671 | 0.0850 | 0.0074 | 0.1386 |
| `formal_borrowing` | hgb_lr0.10_leaves31 | 0.1585 +- 0.0158 | 0.1565 | 0.6601 | 0.0854 | 0.0110 | 0.1354 |
| `uses_digital_payment` | logistic_weighted | 0.7563 +- 0.0347 | 0.7521 | 0.7281 | 0.2098 | 0.0104 | 0.6982 |
| `uses_digital_payment` | logistic_balanced | 0.7564 +- 0.0346 | 0.7527 | 0.7283 | 0.2127 | 0.0555 | 0.6985 |
| `uses_digital_payment` | hgb_lr0.05_leaves15 | 0.7634 +- 0.0353 | 0.7573 | 0.7339 | 0.2077 | 0.0089 | 0.7038 |
| `uses_digital_payment` | hgb_lr0.05_leaves31 | 0.7620 +- 0.0352 | 0.7564 | 0.7326 | 0.2083 | 0.0127 | 0.7026 |
| `uses_digital_payment` | hgb_lr0.10_leaves15 | 0.7626 +- 0.0352 | 0.7568 | 0.7329 | 0.2082 | 0.0125 | 0.7033 |
| `uses_digital_payment` | hgb_lr0.10_leaves31 | 0.7598 +- 0.0350 | 0.7549 | 0.7306 | 0.2092 | 0.0165 | 0.7009 |

## Country-disjoint holdout

| Target | Candidate | PR-AUC | ROC-AUC | Brier | ECE |
|---|---|---:|---:|---:|---:|
| `has_account` | logistic_weighted | 0.9170 | 0.7674 | 0.1448 | 0.0564 |
| `has_account` | logistic_balanced | 0.9172 | 0.7677 | 0.1999 | 0.2311 |
| `has_account` | hgb_lr0.05_leaves15 | 0.9210 | 0.7778 | 0.1416 | 0.0537 |
| `formal_savings` | logistic_weighted | 0.3535 | 0.7072 | 0.1338 | 0.0287 |
| `formal_savings` | logistic_balanced | 0.3521 | 0.7067 | 0.2024 | 0.2513 |
| `formal_savings` | hgb_lr0.05_leaves15 | 0.3582 | 0.7089 | 0.1338 | 0.0309 |
| `formal_borrowing` | logistic_weighted | 0.1439 | 0.6523 | 0.0769 | 0.0077 |
| `formal_borrowing` | logistic_balanced | 0.1430 | 0.6521 | 0.2149 | 0.3597 |
| `formal_borrowing` | hgb_lr0.05_leaves15 | 0.1579 | 0.6827 | 0.0762 | 0.0081 |
| `uses_digital_payment` | logistic_weighted | 0.6946 | 0.6898 | 0.2240 | 0.0388 |
| `uses_digital_payment` | logistic_balanced | 0.6949 | 0.6900 | 0.2243 | 0.0411 |
| `uses_digital_payment` | hgb_lr0.05_leaves15 | 0.7114 | 0.7054 | 0.2193 | 0.0354 |

## Decisions

| Target | Fold gains (tree - logistic) | Decision | Rationale |
|---|---|---|---|
| `has_account` | +0.0063, +0.0040, +0.0076, +0.0056, +0.0065 | **keep_logistic** | Candidate did not clear: pr_auc_gain_at_least_0.01. |
| `formal_savings` | +0.0088, -0.0120, +0.0065, -0.0052, +0.0078 | **keep_logistic** | Candidate did not clear: pr_auc_gain_at_least_0.01, gain_not_from_single_fold, brier_not_worse, ece_not_worse. |
| `formal_borrowing` | +0.0106, +0.0100, +0.0070, -0.0007, +0.0094 | **keep_logistic** | Candidate did not clear: pr_auc_gain_at_least_0.01, gain_not_from_single_fold, ece_not_worse. |
| `uses_digital_payment` | +0.0047, +0.0133, +0.0056, +0.0083, +0.0037 | **keep_logistic** | Candidate did not clear: pr_auc_gain_at_least_0.01. |

## Thresholds (out-of-fold only)

| Target | Threshold | OOF weighted F1 at threshold |
|---|---:|---:|
| `has_account` | 0.4045 | 0.8237 |
| `formal_savings` | 0.2176 | 0.4541 |
| `formal_borrowing` | 0.1149 | 0.2357 |
| `uses_digital_payment` | 0.3447 | 0.7179 |

## Deployed artifacts measured on their recorded holdout

The deployed artifacts are unchanged. Their numbers below are recomputed on the country holdout recorded in `reports/phase3_country_holdout_manifest.csv`, so they are measured evidence rather than copied constants.

| Target | PR-AUC | ROC-AUC | Brier | ECE | Holdout rows / countries |
|---|---:|---:|---:|---:|---:|
| `has_account` | 0.9170 | 0.7674 | 0.1448 | 0.0564 | 28,119 / 28 |
| `formal_savings` | 0.3535 | 0.7072 | 0.1338 | 0.0287 | 19,981 / 20 |
| `formal_borrowing` | 0.1439 | 0.6523 | 0.0769 | 0.0077 | 20,024 / 20 |
| `uses_digital_payment` | 0.6946 | 0.6898 | 0.2240 | 0.0388 | 20,068 / 20 |

## Formal borrowing - honest reading

Formal borrowing remains the hardest target: prevalence is about 10% unweighted and the behaviour is only weakly predicted by demographics. PR-AUC near prevalence is expected. No threshold, resampling or feature engineering was tuned to manufacture a better F1; the comparison reports the observed numbers.

## Reproduce

```bash
python -m src.models.train_findex_baselines --seed 42
```
