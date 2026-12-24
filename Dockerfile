FROM node:24-bookworm-slim AS assets
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/manage.py ./
COPY backend/config/ config/
COPY backend/apps/ apps/
COPY backend/core/ core/
COPY --from=assets /app/backend/apps/static/dashboard/ apps/static/dashboard/
COPY --from=assets /app/backend/apps/static/roster/site.css apps/static/roster/site.css
RUN python manage.py collectstatic --noinput
ENV DEBUG=false PYTHONDONTWRITEBYTECODE=1
USER 10001
CMD ["sh","-c","python manage.py migrate --noinput && exec uvicorn config.asgi:application --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --lifespan off"]
