# ---------- 前端构建阶段 ----------
FROM node:20-alpine AS web
WORKDIR /app/web
COPY web/package.json web/package-lock.json* ./
RUN npm ci || npm install
COPY web/ ./
RUN npm run build            # 产出 web/dist-app（在线 SPA）与 web/dist（离线单文件）

# ---------- 运行时阶段 ----------
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    BILLKIT_HOST=0.0.0.0 \
    BILLKIT_PORT=8787
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
COPY --from=web /app/web/dist-app ./web/dist-app
COPY --from=web /app/web/dist ./web/dist
COPY migrations ./migrations
COPY sample ./sample
VOLUME ["/data"]
EXPOSE 8787
# 数据库落在挂载卷 /data；无 Flyway 时用内置纯 SQLite 幂等建表
CMD ["billkit", "serve", "--host", "0.0.0.0", "--port", "8787", "--db", "/data/billkit.db"]
