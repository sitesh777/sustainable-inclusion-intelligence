FROM python:3.12-slim
WORKDIR /workspace
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend ./backend
COPY src/__init__.py ./src/__init__.py
COPY src/runtime_integrity.py ./src/runtime_integrity.py
COPY src/index ./src/index
COPY src/explain ./src/explain
COPY src/scoring ./src/scoring
COPY src/models ./src/models
COPY config/country_index.json ./config/country_index.json
COPY reports/fintech_playbook.json ./reports/fintech_playbook.json
COPY reports/model_comparison_summary.csv ./reports/model_comparison_summary.csv
COPY reports/model_comparison_holdout.csv ./reports/model_comparison_holdout.csv
COPY reports/phase3_findex_top_features.csv ./reports/phase3_findex_top_features.csv
COPY reports/production_validation/subgroup_descriptive_metrics.csv ./reports/production_validation/subgroup_descriptive_metrics.csv
COPY reports/model_threshold_pr_curve.csv ./reports/model_threshold_pr_curve.csv
COPY reports/phase3_findex_target_samples.csv ./reports/phase3_findex_target_samples.csv
COPY frontend/src/lib/country-sort-fields.json ./frontend/src/lib/country-sort-fields.json
ENV PYTHONPATH=/workspace PORT=8000
CMD ["sh", "-c", "uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
