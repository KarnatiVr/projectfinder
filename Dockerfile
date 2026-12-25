FROM node:22-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /srv/backend
COPY backend/ ./
RUN pip install --no-cache-dir .
COPY --from=frontend /build/dist /srv/frontend/dist
RUN useradd --system app
USER app
ENV PORT=8000
# Hosts put a proxy in front, so take the visitor's address from its headers.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'"]
