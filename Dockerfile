# NEX.IA v2 · imagen única: API FastAPI + interfaz web compilada
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 NEXIA_FRONTEND_DIST=/app/web
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist /app/web
RUN useradd --system --uid 10001 nexia && chown -R nexia /app
USER nexia
EXPOSE 8000
# Con DATABASE_URL o NEXIA_MIGRACION_URL migra, prepara y mantiene el padrón de SUNAT; sin ellas solo levanta la API
CMD ["python", "scripts/arranque_nube.py"]
