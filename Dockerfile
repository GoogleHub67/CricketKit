# Reproducible headless environment for CricketKit's Python and Scala checks.
# Desktop GUI applications are run on the host, not inside this container.
FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/workspace

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       openjdk-17-jdk-headless ca-certificates curl gzip git make \
    && rm -rf /var/lib/apt/lists/*

# Install the official Scala CLI binary. The exact release is resolved at image build time.
RUN curl -fsSL https://github.com/VirtusLab/scala-cli/releases/latest/download/scala-cli-x86_64-pc-linux.gz \
    | gzip -d > /usr/local/bin/scala-cli \
    && chmod +x /usr/local/bin/scala-cli

WORKDIR /workspace
COPY . /workspace

RUN python -m pip install --no-cache-dir pytest ruff

CMD ["make", "test-python", "test-scala"]
