# -*- coding: utf-8 -*-
# @Time: 2026/2/11 20:33
# @Author: XiangRui
# @Email: 2785220052@qq.com
# @File: config.py
# app/config.py - 适配你的MySQL/Redis信息
from redis import Redis
from redis.exceptions import AuthenticationError, ConnectionError
import os
MYSQL_CONFIG = {
    "host": "tangdun-mysql",
    "port": 3306,
    "user": "app_user",  # 替换为你的MySQL用户名
    "password": "123456",  # 替换为实际密码
    "database": "tangdun_zhiyi",  # 你的数据库名
    "charset": "utf8mb4",
    "cursorclass": "DictCursor"
}

REDIS_CONFIG = {
    "host": "tangdun-redis",
    "port": 6379,
    "db": 0,
    "password": "Redis@123456",  # 无密码填None，有则填实际密码
    "decode_responses": True  # 避免字节类型问题
}
ARK_CONFIG = {
    # 注意：火山方舟使用的是 Access Key 和 Secret Key，不是 Bearer Token
    "access_key": os.getenv('ARK_ACCESS_KEY', 'your_actual_access_key'),
    "secret_key": os.getenv('ARK_SECRET_KEY', 'your_actual_secret_key'),
    # API 端点通常是固定的，不需要修改
    "api_url": "https://ark.cn-beijing.volces.com/api/v3/",
    # 注意：这里是接入点 ID (Endpoint ID)，不是模型名称！
    "model": "ep-2024xxxx-xxxxx-xxxxx",
    "timeout": 60  # 增加到60秒，避免超时
}
# ============= 邮件服务配置 =============
MAIL_CONFIG = {
    "server": "smtp.qq.com",  # SMTP服务器地址
    "port": 587,  # 端口（TLS）
    "use_tls": True,
    "username": "你的邮箱",  # 你的邮箱
    "password": "邮箱授权码",  # 邮箱授权码，不是登录密码！
    "from_addr": "你的邮箱"  # 发件人地址
}
