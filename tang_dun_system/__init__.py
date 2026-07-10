# -*- coding: utf-8 -*-
# @Time: 2026/2/11 19:39
# @Author: XiangRui
# @Email: 2785220052@qq.com
# @File: __init__.py

# app/__init__.py - 项目核心初始化文件
import os
import sys

# 添加项目根目录到Python路径，避免导入报错
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask
# 导入数据库工具（后续会用到）
from app.utils.db_utils import init_mysql, init_redis
# 导入配置文件
from app.config import MYSQL_CONFIG, REDIS_CONFIG

# 全局变量：存储Flask应用实例、数据库连接
app = None
mysql_conn = None
redis_client = None


def create_app():
    """创建并初始化Flask应用"""
    global app, mysql_conn, redis_client

    # 1. 初始化Flask应用
    # static_folder：指定静态文件目录（你的HTML/CSS/JS）
    # template_folder：可选，若用模板则指定
    app = Flask(
        __name__,
        static_folder="static",
        static_url_path="/static"  # 静态文件访问路径：http://localhost:5000/static/xxx
    )

    # 2. 初始化数据库连接（MySQL + Redis）
    try:
        # 初始化MySQL
        mysql_conn = init_mysql(MYSQL_CONFIG)
        print("✅ MySQL连接成功！")

        # 初始化Redis（适配你的7.0.1版本，加decode_responses避免字节类型）
        redis_client = init_redis(REDIS_CONFIG)
        print("✅ Redis连接成功！")
    except Exception as e:
        print(f"❌ 数据库初始化失败：{str(e)}")
        # 数据库连接失败时，仍启动应用（仅影响数据库相关功能）
        pass

    # 3. 注册测试路由（验证应用启动）
    @app.route("/")
    def index():
        return """
        ✅ 糖盾・智医项目启动成功！<br>
        访问静态页：<a href='/static/index.html'>点击进入</a><br>
        当前Flask版本：{}
        """.format(app.__version__)

    # 4. 注册接口蓝图（后续开发接口时启 用）
    # 示例：注册健康数据接口蓝图（先注释，后续开发时取消）
    # from app.api.health import bp as health_bp
    # app.register_blueprint(health_bp, url_prefix="/api/health")

    return app


# 初始化应用（启动时自动执行）
app = create_app()

# 暴露全局变量，方便其他模块调用
__all__ = ["app", "mysql_conn", "redis_client"]