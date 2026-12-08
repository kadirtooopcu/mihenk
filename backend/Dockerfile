# Derleme bağlamı depo köküdür (senaryolar imaja kopyalanır):
#   docker build -f backend/Dockerfile .
FROM python:3.15-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN useradd --create-home --uid 10001 mihenk

COPY backend/pyproject.toml backend/README.md backend/
COPY backend/src backend/src
RUN pip install ./backend

COPY scenarios scenarios
ENV MIHENK_SCENARIOS_DIR=/app/scenarios

USER mihenk
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
# Veritabanı tanımlıysa önce şemayı güncelle, sonra API'yi başlat.
CMD ["sh", "-c", "if [ -n \"$MIHENK_DATABASE_URL\" ]; then mihenk db upgrade; fi && exec uvicorn --factory mihenk.main:app_factory --host 0.0.0.0 --port 8000"]
