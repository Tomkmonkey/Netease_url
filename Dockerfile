# ---------- Stage 1: build the Vue frontend ----------
FROM node:22-slim AS frontend-builder
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---------- Stage 2: Flask backend serving the built frontend ----------
FROM python:3.12-alpine3.23
WORKDIR /app
RUN apk add --no-cache ffmpeg
COPY requirements.txt requirements.txt
RUN pip3 config set global.index-url https://mirrors.aliyun.com/pypi/simple/ && \
    pip3 install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=frontend-builder /web/dist ./frontend/dist
RUN mkdir -p /app/data && chmod +x /app/entrypoint.sh
ENV TZ=Asia/Shanghai
EXPOSE 5000
CMD ["/app/entrypoint.sh"]
