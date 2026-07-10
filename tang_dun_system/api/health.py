# -*- coding: utf-8 -*-
# api/health.py
from datetime import datetime
from flask import request, jsonify, session
from app import db
from models.health import HealthData
from utils.auth_decorator import login_required, check_user_ownership
from . import health_bp


@health_bp.route("/submit", methods=["POST"])
@login_required
def submit_health():
    """提交健康数据 - 只能提交自己的"""
    try:
        data = request.json
        user_id = data.get("user_id")
        current_user_id = session.get('user_id')

        # 验证用户只能提交自己的数据
        if user_id != current_user_id:
            return jsonify({
                "code": 403,
                "msg": "无权为其他用户提交数据"
            }), 403

        health_data = HealthData(
            user_id=user_id,
            age_code=data.get("Age"),
            bmi=data.get("BMI"),
            high_bp=data.get("HighBP"),
            high_chol=data.get("HighChol"),
            smoker=data.get("Smoker"),
            phys_activity=data.get("PhysActivity"),
            input_time=datetime.now()
        )

        db.session.add(health_data)
        db.session.commit()

        return jsonify({
            "code": 200,
            "msg": "提交成功",
            "data": {"health_id": health_data.data_id}
        })
    except Exception as e:
        db.session.rollback()
        print(f"❌ 健康数据提交失败: {e}")
        return jsonify({"code": 500, "msg": f"提交失败：{str(e)}"}), 500


@health_bp.route("/list", methods=["GET"])
@login_required
def get_health_list():
    """查询用户健康数据 - 只能查询自己的"""
    try:
        user_id = request.args.get("user_id", type=int)
        current_user_id = session.get('user_id')

        # 验证用户只能查询自己的数据
        if user_id != current_user_id:
            return jsonify({
                "code": 403,
                "msg": "无权查看其他用户的数据"
            }), 403

        health_list = HealthData.query.filter_by(user_id=user_id).order_by(
            HealthData.input_time.desc()
        ).all()

        data = []
        for item in health_list:
            data.append({
                "id": item.data_id,
                "user_id": item.user_id,
                "HighBP": item.high_bp,
                "HighChol": item.high_chol,
                "BMI": float(item.bmi),
                "Smoker": item.smoker,
                "PhysActivity": item.phys_activity,
                "Age": item.age_code,
                "record_time": item.input_time.strftime("%Y-%m-%d %H:%M")
            })

        return jsonify({"code": 200, "msg": "查询成功", "data": data})
    except Exception as e:
        print(f"❌ 查询失败: {e}")
        return jsonify({"code": 500, "msg": f"查询失败：{str(e)}"}), 500