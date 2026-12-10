FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT=8000
EXPOSE 8000

# Al arrancar prepara la base (servicios de ejemplo y usuario del dueño) y levanta la API.
CMD ["sh", "-c", "python -m scripts.preparar && uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
