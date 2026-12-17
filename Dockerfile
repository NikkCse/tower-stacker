# 1. Start from a small official Python image
FROM python:3.12-slim

# 2. Work inside /app in the container
WORKDIR /app

# 3. Install libraries first (Docker caches this layer if requirements.txt doesn't change)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy the app code
COPY . .

# 5. Run as a normal user, not root (security best practice)
RUN useradd --create-home appuser
USER appuser

# 6. Document the port the app listens on
EXPOSE 8080

# 7. Start Gunicorn: 1 worker process with 4 threads, so the request counter stays in one place
CMD ["gunicorn", "--bind", "0.0.0.0:9090", "--workers", "1", "--threads", "4", "app:app"]
