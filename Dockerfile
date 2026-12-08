FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV DATABASE_PATH=/data/wiremit.db
ENV PYTHONUNBUFFERED=1

EXPOSE 5000

CMD ["sh", "-c", "python run.py && python -m flask --app app.api run --host=0.0.0.0 --port=5000"]
