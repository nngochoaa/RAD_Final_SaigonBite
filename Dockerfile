FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src

# 0.0.0.0 so the app is reachable from outside the container.
ENV HOST=0.0.0.0 PORT=8000
EXPOSE 8000
CMD ["python", "src/main.py"]
