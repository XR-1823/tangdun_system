# -*- coding: utf-8 -*-
# api/predict.py
from flask import request, jsonify, session
from services import PredictService
from utils.auth_decorator import login_required, check_user_ownership
from . import predict_bp


@predict_bp.route("/risk", methods=["POST"])
@login_required
def risk_predict():
    """风险预测 - 只能为自己预测"""
    data = request.json
    user_id = data.get("user_id")
    current_user_id = session.get('user_id')

    # 验证用户只能为自己预测
    if user_id != current_user_id:
        return jsonify({
            "code": 403,
            "msg": "无权为其他用户进行预测"
        }), 403

    if data.get("direct_predict"):
        required_features = ["HighBP", "HighChol", "BMI", "Smoker", "PhysActivity", "Age"]
        missing_features = [f for f in required_features if f not in data]
        if missing_features:
            return jsonify({
                "code": 400,
                "msg": f"缺少核心特征：{', '.join(missing_features)}",
                "data": None
            }), 400

        result = PredictService.diabetes_risk_predict(
            health_id=None,
            user_id=user_id,
            direct_features={
                "HighBP": data.get("HighBP"),
                "HighChol": data.get("HighChol"),
                "BMI": data.get("BMI"),
                "Smoker": data.get("Smoker"),
                "PhysActivity": data.get("PhysActivity"),
                "Age": data.get("Age")
            }
        )
    else:
        if not data.get("health_id"):
            return jsonify({
                "code": 400,
                "msg": "健康数据ID不能为空",
                "data": None
            }), 400

        result = PredictService.diabetes_risk_predict(
            health_id=data.get("health_id"),
            user_id=user_id,
            direct_features=None
        )

    return jsonify(result), result["code"]


@predict_bp.route("/result", methods=["GET"])
@login_required
def get_predict_result():
    """查询预测结果 - 只能查询自己的"""
    health_id = request.args.get("health_id")
    if not health_id:
        return jsonify({
            "code": 400,
            "msg": "健康数据ID不能为空",
            "data": None
        }), 400

    result = PredictService.get_predict_result(health_id=health_id)
    return jsonify(result), result["code"]