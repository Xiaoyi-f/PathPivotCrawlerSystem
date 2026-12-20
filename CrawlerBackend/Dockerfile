# 后端镜像：Python 3.12-slim + Playwright Chromium
# 说明：mcr.microsoft.com 的 playwright 官方镜像在本机 Docker Desktop 代理链路上拉取极慢，
# 改用 python:3.12-slim + 构建期 playwright install chromium（浏览器包走 npmmirror 镜像加速）
FROM python:3.12-slim

# 以 root 构建（保证 apt / pip 安装与 COPY 有权限）
USER root

WORKDIR /app

# 系统源切阿里云镜像（加速 apt）+ 时区数据 + 中文字体（Chromium 渲染中文页面）
RUN sed -i 's|http://deb.debian.org|https://mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends tzdata fonts-wqy-zenhei \
    && rm -rf /var/lib/apt/lists/*

ENV TZ=Asia/Shanghai

# 先装依赖，利用 Docker 层缓存（阿里云 PyPI 镜像）
COPY requirements-prod.txt ./
RUN pip install --no-cache-dir -i https://mirrors.aliyun.com/pypi/simple/ -r requirements-prod.txt

# Playwright 的 node driver 依赖 libatomic.so.1（slim 镜像默认缺失，单独成层以保留 pip 缓存）
RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 \
    && rm -rf /var/lib/apt/lists/*

# 安装 Chromium 及系统依赖（浏览器包走 npmmirror 镜像，系统依赖走已切换的阿里云 apt 源）
ENV PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright
RUN playwright install --with-deps chromium

# 拷贝应用代码
COPY app/ ./app/
COPY main.py ./

# Docker 容器内以 root 运行 Chromium 需 --no-sandbox，通过环境变量让 browser.py 追加启动参数
ENV PW_NO_SANDBOX=1

EXPOSE 8000

# 生产启动：绑定 0.0.0.0 供 nginx 反向代理访问（本地开发才用 127.0.0.1）
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
