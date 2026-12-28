FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY __init__.py .
COPY /auth ./auth
COPY /main ./main

EXPOSE 7020

CMD ["gunicorn", "--reload", "-b", "0.0.0.0:7020", "-w", "10", "--access-logfile", "output.txt", "--error-logfile", "output.txt", "__init__:app"]