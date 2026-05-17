# Base Image
FROM python:3.10-slim

WORKDIR /app

# 1. Install System Deps (for GEE/Numpy)
RUN apt-get update && apt-get install -y --no-install-recommends gcc g++ libffi-dev

# 2. Install Python Deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 3. Copy EVERYTHING from the current folder
# This includes main.py, .env, service_account_key.json, AND static_ui/
COPY . .

# 4. Run
ENV PORT=8080
EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]