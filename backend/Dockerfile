FROM python:3.11-slim

# Arbeitsverzeichnis im Container
WORKDIR /app

# Python-Abhängigkeiten zuerst kopieren
COPY requirements.txt .

# Abhängigkeiten installieren
RUN pip install --no-cache-dir -r requirements.txt

# Backend-Quellcode kopieren
COPY src/ ./src/

# Port dokumentieren
EXPOSE 8000

# FastAPI starten
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]