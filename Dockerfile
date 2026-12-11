FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot/ ./bot/
COPY data/ ./data/

RUN mkdir -p data

HEALTHCHECK --interval=60s --timeout=10s --start-period=15s --retries=3 \
  CMD ["python", "-c", "import sqlite3, os; sqlite3.connect(os.getenv('DB_PATH', 'data/bot.db')).execute('SELECT 1')"]

CMD ["python", "-m", "bot.main"]
