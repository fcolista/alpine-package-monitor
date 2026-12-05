FROM python:3.12-alpine

WORKDIR /app

# System dependencies: git for aports operations
RUN apk add --no-cache git

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install the package itself
COPY pyproject.toml .
COPY README.md .
COPY alpine_package_monitor/ ./alpine_package_monitor/
RUN pip install --no-cache-dir -e .

ENV XDG_CONFIG_HOME=/app/config
ENV APM_APORTS_DIR=/home/appuser/aports
ENV APM_VERSION_HISTORY_FILE=/home/appuser/version_history.yaml

RUN mkdir -p /app/config /home/appuser && \
    adduser -D -u 1000 appuser && \
    chown -R appuser:appuser /home/appuser

# Run as non-root user
USER appuser

WORKDIR /home/appuser

CMD ["python3", "-m", "alpine_package_monitor.cli"]
