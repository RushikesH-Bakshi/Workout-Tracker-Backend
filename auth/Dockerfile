
FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY __init__.py .
COPY /main ./main

EXPOSE 7020

CMD ["gunicorn", "--reload", "-b", "0.0.0.0:7020", "-w", "10", "__init__:app"]