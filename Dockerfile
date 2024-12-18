# Updated Dockerfile
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

# Copy requirements first for better caching
COPY requirements.txt .

# Install dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# The EXPOSE instruction is optional for Cloud Run
EXPOSE ${PORT}

# Healthcheck configuration
HEALTHCHECK --interval=30s --timeout=3s \
    CMD curl --fail http://localhost:${PORT}/health || exit 1

# Use JSON format for CMD as recommended
CMD ["gunicorn", "--bind", ":8080", "--workers", "1", "--threads", "8", "--timeout", "0", "main:app"]