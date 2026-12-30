# TickrPilot 배포용 (Render 등). 화면을 만든 뒤, 파이썬 서버 하나가 화면과 API를 함께 보낸다.

# 1) 화면 만들기
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2) 서버
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Seoul \
    FRONTEND_DIST=/app/frontend/dist \
    DB_PATH=/app/data/ticker.db
WORKDIR /app/backend
COPY backend/requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock
COPY backend/app ./app
COPY --from=web /web/dist /app/frontend/dist
RUN useradd --create-home app && mkdir -p /app/data && chown app /app/data
USER app
# Render는 PORT를 알려 준다. 앞단 프록시가 넘겨준 진짜 접속 IP를 쓴다 (로그인 잠금이 사람마다 따로 되도록).
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
