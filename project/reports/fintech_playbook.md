# Fintech playbook

> Evidence-informed playbook, not causal advice. Recommendations below are generated from project assets; associations and country index patterns do not establish causes or prescribe individual decisions.

## Review observed patterns for formal borrowing

The largest absolute coefficient in the generated baseline for formal borrowing is the employment category feature (|coefficient| 0.833). Use this as a prompt for descriptive follow-up with survey and community evidence, not as a causal intervention rule.

Evidence: `reports/phase3_findex_top_features.csv`.

## Review observed patterns for formal savings

The largest absolute coefficient in the generated baseline for formal savings is the education category feature (|coefficient| 0.897). Use this as a prompt for descriptive follow-up with survey and community evidence, not as a causal intervention rule.

Evidence: `reports/phase3_findex_top_features.csv`.

## Review observed patterns for has account

The largest absolute coefficient in the generated baseline for has account is the education category feature (|coefficient| 1.299). Use this as a prompt for descriptive follow-up with survey and community evidence, not as a causal intervention rule.

Evidence: `reports/phase3_findex_top_features.csv`.

## Review observed patterns for uses digital payment

The largest absolute coefficient in the generated baseline for uses digital payment is the education category feature (|coefficient| 1.037). Use this as a prompt for descriptive follow-up with survey and community evidence, not as a causal intervention rule.

Evidence: `reports/phase3_findex_top_features.csv`.

## Use index tiers as exploratory context

Start country-level investigation with tier bands rather than a literal league table: United Kingdom is currently in the top tier (score 92.8; sensitivity rank range #1–#1), while Chad is in the bottom tier (score 2.7; range #93–#132). Inspect the two sub-indices and their source years before selecting a question for further research.

Evidence: `reports/country_index_results.csv`, `config/country_index.json`.

## Validate inclusion gaps with disaggregated research

For uses digital payment, the generated subgroup asset reports weighted prevalence of 37.4% in education categories group 1.0 and 81.1% in group 3.0. Review whether service design assumptions fit both observed profiles; these descriptive differences do not establish cause or deservingness.

Evidence: `reports/production_validation/subgroup_descriptive_metrics.csv`.
