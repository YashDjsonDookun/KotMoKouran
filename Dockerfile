FROM python:3.11-slim AS python-base

WORKDIR /app

COPY pyproject.toml README.md ./
RUN pip install --no-cache-dir -e .

COPY app/ ./app/
COPY configs/ ./configs/

RUN mkdir -p data/raw data/normalized data/curated data/exports state logs

FROM node:20-alpine AS pwa-builder

# run-with-node.sh and npm scripts expect bash (not in Alpine by default)
RUN apk add --no-cache bash

ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}

WORKDIR /ui-pwa
COPY ui-pwa/package*.json ./
RUN npm ci
COPY ui-pwa/ ./
RUN npm run build

FROM python-base AS api

EXPOSE 8000
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM python-base AS scheduler

CMD ["python", "-m", "app.scheduler.runner"]

FROM node:20-alpine AS pwa

RUN apk add --no-cache bash

WORKDIR /ui-pwa
COPY --from=pwa-builder /ui-pwa/.next ./.next
COPY --from=pwa-builder /ui-pwa/node_modules ./node_modules
COPY --from=pwa-builder /ui-pwa/package.json ./
COPY --from=pwa-builder /ui-pwa/public ./public
COPY --from=pwa-builder /ui-pwa/scripts ./scripts

EXPOSE 3000
CMD ["npm", "start"]

FROM python-base AS admin

RUN pip install --no-cache-dir streamlit
COPY ui-admin/ ./ui-admin/

EXPOSE 8501
CMD ["streamlit", "run", "ui-admin/streamlit_app/main.py", "--server.port=8501", "--server.headless=true", "--server.address=0.0.0.0"]
