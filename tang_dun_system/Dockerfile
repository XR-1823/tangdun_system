FROM python:3.10-slim

# 时区配置
ENV TZ=Asia/Shanghai
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# 容器工作目录 /app
WORKDIR /app

# 先复制依赖文件，缓存分层
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i  https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com

# 复制项目全部代码、目录（api app models services static utils 等全部打进镜像）
COPY . .

EXPOSE 5000

# 启动入口 run.py
CMD ["python", "run.py"]
