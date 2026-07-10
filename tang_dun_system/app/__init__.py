# -*- coding: utf-8 -*-
# app/__init__.py
import os
import sys
# 添加项目根目录到Python搜索路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from flask import Flask, send_from_directory
from flask_sqlalchemy import SQLAlchemy

# 初始化扩展（不绑定app）
db = SQLAlchemy()

# 全局变量声明，但不立即赋值
mysql_conn = None
redis_client = None


def create_app():
    """创建并初始化Flask应用"""
    app = Flask(
        __name__,
        static_folder=os.path.join(PROJECT_ROOT, "static"),
        static_url_path="/static"
    )

    # 配置数据库
    from app.config import MYSQL_CONFIG
    DB_URI = f"mysql+pymysql://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}/{MYSQL_CONFIG['database']}?charset={MYSQL_CONFIG['charset']}"
    app.config['SQLALCHEMY_DATABASE_URI'] = DB_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_pre_ping': True,
        'pool_recycle': 3600,
    }

    # 初始化db（绑定app）
    db.init_app(app)

    # 初始化数据库连接（但不导出到全局）
    global mysql_conn, redis_client
    try:
        from app.utils.db_utils import init_mysql, init_redis
        from app.config import REDIS_CONFIG
        mysql_conn = init_mysql(MYSQL_CONFIG)
        redis_client = init_redis(REDIS_CONFIG)
        print("✅ 数据库连接成功！")
    except Exception as e:
        print(f"⚠️ 数据库连接初始化失败：{str(e)}")

    # 注册蓝图
    print("🔄 开始注册蓝图...")

    try:
        from api import auth_bp, health_bp, predict_bp, ai_dialog_bp, tracking_bp
        app.register_blueprint(auth_bp)
        app.register_blueprint(health_bp)
        app.register_blueprint(predict_bp)
        app.register_blueprint(ai_dialog_bp)
        app.register_blueprint(tracking_bp)
        print("✅ API蓝图注册成功！")
    except Exception as e:
        print(f"❌ 注册蓝图失败: {e}")
        raise e

    return app, mysql_conn, redis_client


# 创建应用实例
app, mysql_conn, redis_client = create_app()

# 只导出必要的对象
__all__ = ["app", "db","redis_client"]
