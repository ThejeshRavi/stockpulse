FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home appuser

COPY --chown=appuser:appuser ingestion.py .
COPY --chown=appuser:appuser yahoo_provider.py .

USER appuser

CMD ["python", "ingestion.py"]
