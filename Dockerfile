FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY invoice_qc/ ./invoice_qc/

# Create necessary directories
RUN mkdir -p pdfs outputs

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Run the application
CMD ["uvicorn", "invoice_qc.api:app", "--host", "0.0.0.0", "--port", "8000"]


# ============= docker-compose.yml =============
version: '3.8'

services:
  invoice-qc:
    build: .
    container_name: invoice-qc-service
    ports:
      - "8000:8000"
    volumes:
      - ./pdfs:/app/pdfs
      - ./outputs:/app/outputs
    environment:
      - API_HOST=0.0.0.0
      - API_PORT=8000
      - DEBUG=True
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

