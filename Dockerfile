FROM python:3.11-slim

# Prevent Python from writing .pyc files and buffer stdout/stderr for real-time HF logs
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/src/api

WORKDIR /app

# Install system dependencies if needed by scientific/ML packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy required application code, model artifacts, and reference data
COPY src/ ./src/
COPY models/ ./models/
COPY data/phone_specs_data/ ./data/phone_specs_data/

# Create a non-root user (recommended for Hugging Face Spaces) and grant ownership
RUN useradd -m -u 1000 user && chown -R user:user /app
USER user

EXPOSE 7860

# Start FastAPI from project root so relative/package paths stay consistent
CMD ["uvicorn", "src.api.app:app", "--host", "0.0.0.0", "--port", "7860"]