FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements-api.txt .
RUN pip install -r requirements-api.txt

COPY racional ./racional

# Usuario sin privilegios
RUN useradd --create-home app
USER app

EXPOSE 8000
# Render (y otros) pasan el puerto en $PORT
CMD ["sh", "-c", "uvicorn racional.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
