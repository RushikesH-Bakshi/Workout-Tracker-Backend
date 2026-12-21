
FROM python:3.12-slim

WORKDIR /app

COPY init/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY /auth ./auth
COPY /main ./main

EXPOSE 7020

CMD ["gunicorn", "--reload", "-b", "0.0.0.0:7020", "-w", "10", "__init__:app"]