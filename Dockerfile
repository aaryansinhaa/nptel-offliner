FROM node:20-bookworm AS ui-builder
WORKDIR /app/zimui

COPY zimui/package*.json ./
RUN npm install

COPY zimui/ ./
RUN npm run build

FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY scraper ./scraper
COPY --from=ui-builder /app/zimui/dist ./zimui/dist

RUN pip install --upgrade pip \
    && pip install .

ENTRYPOINT ["nptel2zim"]