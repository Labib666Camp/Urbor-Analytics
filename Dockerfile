# Stage 1: Build Frontend
FROM node:22 AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend .
RUN npm run build

# Stage 2: Setup Backend & Serve
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies (if any)
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Backend Code
COPY backend /app/backend
WORKDIR /app/backend

# Copy Frontend Build to Backend Static Folder
# We'll serve these from FastAPI
COPY --from=frontend-builder /app/frontend/build /app/backend/static_ui

# Expose Port (Cloud Run uses 8080 default, but we can config)
EXPOSE 8080

# Run Application
# Using '0.0.0.0' to allow external access
# Port 8080 matches Cloud Run expectation
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]