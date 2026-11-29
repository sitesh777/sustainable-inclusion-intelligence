FROM python:3.12-slim
WORKDIR /workspace
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend ./backend
COPY src/scoring ./src/scoring
COPY src/__init__.py ./src/__init__.py
ENV PYTHONPATH=/workspace PORT=8000
CMD ["sh", "-c", "uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
