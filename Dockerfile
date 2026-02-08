FROM python:3.11-slim

# Install system-level spatial dependencies
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    libgeos-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Uriv's custom code
COPY . .

# Launch with 4 workers to handle the 21k user load test
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]