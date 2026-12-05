FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN useradd --create-home --uid 10001 agent

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY naive_agent.py .

USER agent
EXPOSE 8001
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health')"
CMD ["uvicorn", "naive_agent:app", "--host", "0.0.0.0", "--port", "8001"]
