# 后端镜像：FastAPI + Playwright（含 Chromium）
# 基础镜像用 Playwright 官方镜像，已预装与 playwright==1.65.2 匹配的浏览器及全部系统依赖
FROM mcr.microsoft.com/playwright/python:v1.65.2-noble

# 以 root 构建（官方镜像默认用户可能非 root，显式切换保证 pip 安装与 COPY 有权限）
USER root

WORKDIR /app

# 先装依赖，利用 Docker 层缓存
COPY requirements-prod.txt ./
RUN pip install --no-cache-dir -r requirements-prod.txt

# 拷贝应用代码
COPY app/ ./app/
COPY main.py ./

# Docker 容器内以 root 运行 Chromium 需 --no-sandbox，通过环境变量让 browser.py 追加启动参数
ENV PW_NO_SANDBOX=1

EXPOSE 8000

# 生产启动：绑定 0.0.0.0 供 nginx 反向代理访问（本地开发才用 127.0.0.1）
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
