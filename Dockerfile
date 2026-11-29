FROM python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends net-tools \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY app.py storage.py assets.json index.html ./
COPY knowledge/ ./knowledge/
RUN install -d -o 10001 -g 10001 /app/data
USER 10001:10001
EXPOSE 8000
CMD ["python", "-Bu", "app.py", "--host", "0.0.0.0"]
