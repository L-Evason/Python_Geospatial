FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY import_osm.py .
COPY import_postcodes.py .

CMD ["sh", "-c", "python -u import_osm.py && python -u import_postcodes.py"]