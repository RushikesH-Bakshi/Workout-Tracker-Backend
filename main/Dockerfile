
FROM python:3.12-slim

WORKDIR /app

COPY main/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY /init ./init
COPY /auth ./auth

EXPOSE 7020

CMD ["gunicorn", "--reload", "-b", "0.0.0.0:7020", "-w", "10", "__init__:app"]