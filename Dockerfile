#---------------------------------------------------------------------------------------------------
# Stage 1: Build (构建层 - "厨房")
# 负责：配置内网源、安装编译工具、创建虚拟环境、下载依赖
#---------------------------------------------------------------------------------------------------
# 1. 使用公司内部 Artifactory 的 Python 镜像 (速度快，且安全合规)
FROM artifactory.schaeffler.com/docker/python:3.12-slim-bookworm AS build

# 2. 环境变量设置
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    # 指定证书路径，解决 requests/pip 报 SSL 错误的问题
    REQUESTS_CA_BUNDLE="/etc/ssl/certs/ca-certificates.crt"

WORKDIR /build

# 3. 【核心步骤】配置 Schaeffler 内网证书
# 从 ADP 基础镜像中提取最新的企业根证书
COPY --from=artifactory.schaeffler.com/docker/adp/ca-certificates:latest /usr/local/share/ca-certificates/*.crt /usr/local/share/ca-certificates/

# 4. 【核心步骤】替换 APT 源 & 安装编译工具
# 将 debian 官方源替换为 artifactory 代理源
RUN update-ca-certificates --fresh && \
    sed -i -e 's~http://~https://~gi' /etc/apt/sources.list.d/debian.sources && \
    sed -i -E 's~deb.debian.org/(debian|debian-security)~artifactory.schaeffler.com/artifactory/\1-remote~g' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && \
    apt-get install -y --no-install-recommends gcc build-essential && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# 5. 【核心步骤】配置 Pip 源
# 强制 Pip 使用内部 Artifactory 源，防止连接 pypi.org 超时
RUN pip config set --user global.index-url https://artifactory.schaeffler.com/artifactory/api/pypi/pypi/simple && \
    pip config set --user global.extra-index-url https://artifactory.schaeffler.com/artifactory/api/pypi/pypi-dev/simple && \
    pip config set --user global.cert $REQUESTS_CA_BUNDLE

# 6. 创建虚拟环境并安装依赖
# 使用 venv 而不是 poetry，适配你的 requirements.txt
RUN python -m venv .venv
COPY requirements.txt .
RUN . .venv/bin/activate && pip install --no-cache-dir -r requirements.txt


#---------------------------------------------------------------------------------------------------
# Stage 2: Runtime (运行层 - "餐厅")
# 负责：最小化镜像、权限控制、运行应用
#---------------------------------------------------------------------------------------------------
FROM artifactory.schaeffler.com/docker/python:3.12-slim-bookworm AS runtime

WORKDIR /idocapp

# 1. 再次配置证书和源 (因为这是个新镜像层)
COPY --from=artifactory.schaeffler.com/docker/adp/ca-certificates:latest /usr/local/share/ca-certificates/*.crt /usr/local/share/ca-certificates/
RUN update-ca-certificates --fresh && \
    sed -i -e 's~http://~https://~gi' /etc/apt/sources.list.d/debian.sources && \
    sed -i -E 's~deb.debian.org/(debian|debian-security)~artifactory.schaeffler.com/artifactory/\1-remote~g' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && \
    # 安装运行时必要的工具 (如 curl 用于健康检查)，不需要 gcc
    apt-get install -y --no-install-recommends curl && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# 2. 环境变量
ENV \
    # 解决之前的 Emoji/GBK 报错
    LANG=C.UTF-8 \
    # 自动激活虚拟环境
    PATH="/idocapp/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# 3. 创建非 Root 用户 'app' (UID 1000)
# 符合公司安全审计要求
RUN addgroup --gid 1000 app && \
    adduser --uid 1000 --gid 1000 --no-create-home --system --disabled-password --gecos app app

# 4. 从 Build 层拷贝虚拟环境
COPY --from=build /build/.venv .venv

# 5. 拷贝代码
COPY . .

# 6. 修正权限
RUN chown -R app:app /idocapp

# 7. 切换用户
USER app

# 8. 启动
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]