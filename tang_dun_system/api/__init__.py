# -*- coding: utf-8 -*-
# api/__init__.py
from flask import Blueprint

print("🔄 正在初始化api包...")

# 创建各模块蓝图
auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")
health_bp = Blueprint("health", __name__, url_prefix="/api/health")
predict_bp = Blueprint("predict", __name__, url_prefix="/api/predict")
ai_dialog_bp = Blueprint("ai_dialog", __name__, url_prefix="/api/ai")
tracking_bp = Blueprint("tracking", __name__, url_prefix="/api/tracking")

print(f"✅ 蓝图创建成功: {auth_bp.name}, {health_bp.name}, {predict_bp.name}, {ai_dialog_bp.name}, {tracking_bp.name}")

# 延迟导入视图函数
try:
    from . import auth
    from . import health
    from . import predict
    from . import ai_dialog
    from . import tracking
    print("✅ 所有视图导入成功")
except Exception as e:
    print(f"❌ 导入视图失败: {e}")
    raise e

# 导出蓝图
__all__ = ["auth_bp", "health_bp", "predict_bp", "ai_dialog_bp", "tracking_bp"]

print("✅ api包初始化完成")