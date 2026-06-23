FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Live PSX data by default. Override with -e PSX_SOURCE=csv for offline demo.
ENV PSX_SOURCE=live \
    PSX_STYLE=swing \
    PSX_EQUITY=1000000 \
    PSX_CACHE_TTL=1800

EXPOSE 8000
CMD ["uvicorn", "psx_screener.web.server:app", "--host", "0.0.0.0", "--port", "8000"]
