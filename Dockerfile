ARG container_registry=adpbaseimages001
FROM ${container_registry}.azurecr.io/python:3.12-bullseye

ARG ARTIFACTORY_SERVER=artifactory.schaeffler.com
ARG PIP_INDEX_URL=https://$ARTIFACTORY_SERVER/artifactory/api/pypi/pypi/simple
ARG PIP_EXTRA_INDEX_URL=https://$ARTIFACTORY_SERVER/artifactory/api/pypi/pypi-dev/simple

USER root
ENV \
    ARTIFACTORY_SERVER=$ARTIFACTORY_SERVER \
    REQUESTS_CA_BUNDLE="/etc/ssl/certs/ca-certificates.crt" \
    CURL_CA_BUNDLE="/etc/ssl/certs/ca-certificates.crt" \
    PIP_DISABLE_PIP_VERSION_CHECK=1\
    HTTP_PROXY="http://sfl-hza-prx-02.schaeffler.com:8080" \
    HTTPS_PROXY="http://sfl-hza-prx-02.schaeffler.com:8080" \
    NO_PROXY="127.0.0.1,localhost,schaeffler.com,.schaeffler.com"

RUN \
    sed -i -e 's~http://~https://~gi' /etc/apt/sources.list && \
    sed -i -E 's~deb.debian.org/(debian|debian-security)~artifactory.schaeffler.com/artifactory/\1-remote~g' /etc/apt/sources.list && \
    apt-get update \


# 🌟【调整点 2】：安装 curl、gnupg（导入微软源用）和 unixodbc-dev（Python 编译 pyodbc 必需）
RUN apt-get install -y --no-install-recommends \
    curl \
    gnupg2 \
    unixodbc-dev \
    && rm -rf /var/lib/apt/lists/*

# 🌟【调整点 3】：下载微软官方证书并添加 Debian 11 (Bullseye) 的微软官方软件源
RUN curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add - && \
    curl https://packages.microsoft.com/config/debian/11/prod.list > /etc/apt/sources.list.d/mssql-release.list

# 🌟【调整点 4】：更新源并静默安装 msodbcsql18 (ACCEPT_EULA=Y 代表自动同意微软最终用户许可协议)
RUN apt-get update && \
    ACCEPT_EULA=Y apt-get install -y msodbcsql18


RUN \
    mkdir $HOME/.pip && \
    echo -e "[global]\nindex-url=$PIP_INDEX_URL\nextra-index-url=$PIP_EXTRA_INDEX_URL\ncert=$REQUESTS_CA_BUNDLE\n" >> $HOME/.pip/pip.conf && \
    pip install --upgrade pip && \
    rm -rf ~/.cache/pip

WORKDIR /app

# 复制依赖并安装
COPY requirements.txt requirements.txt
RUN pip3 install -r requirements.txt

# 创建日志所在的目录（关键：必须先确保 /app/logs 这个文件夹存在）
RUN mkdir -p /app/logs

# 创建软链接（将服务强制要写的日志文件，指向系统的标准输出）
RUN ln -sf /dev/stdout /app/logs/service.log

# 将代码复制进容器，并直接指定所有者为 app 用户
COPY --chown=app:app ./app/ ./

# 修改之前创建的日志目录所有权，确保 app 用户有权限写入
RUN chown -R app:app /app/logs

# 切换到非 root 的 app 用户
USER app

## 代理配置（根据内网需要保留或修改）
#ENV \
#    HTTP_PROXY="http://sfl-hza-prx-02.schaeffler.com:8080" \
#    HTTPS_PROXY="http://sfl-hza-prx-02.schaeffler.com:8080" \
#    NO_PROXY="127.0.0.1,localhost,schaeffler.com,.schaeffler.com"

# 执行主程序运行 asyncio 定时循环（不再使用 uvicorn）
CMD ["python", "main_new.py"]

# 这里考虑加入一个odbc driver的安装


