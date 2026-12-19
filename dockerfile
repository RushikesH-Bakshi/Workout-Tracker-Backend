
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY *.py .

EXPOSE 7060

RUN ["nohup", "gunicorn", "--reload", "-b", "0.0.0.0:7060", "-w", "10", "__init__:app", "2>&1", "&", "disown"]