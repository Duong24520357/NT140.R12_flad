FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    tshark \
    iptables \
    iproute2 \
    iputils-ping \
    hping3 \
    tcpdump \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Cài tối thiểu để chạy demo nhẹ và nhanh
RUN pip install --no-cache-dir \
    numpy>=1.26.0 \
    tensorflow-cpu>=2.18.0 \
    flask>=3.0.0 \
    requests>=2.31.0

COPY models/ ./models/
COPY deploy/ ./deploy/

CMD ["bash"]