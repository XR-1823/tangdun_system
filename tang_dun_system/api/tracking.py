# -*- coding: utf-8 -*-
# api/tracking.py
from flask import request, jsonify, session
from services import TrackingService
from models.health import HealthData
from utils.auth_decorator import login_required
from . import tracking_bp


@tracking_bp.route("/add", methods=["POST"])
@login_required
def add_tracking():
    """添加健康追踪记录"""
    data = request.json
    user_id = data.get("user_id")
    health_id = data.get("health_id")  # 获取健康数据ID
    current_user_id = session.get('user_id')

    # 验证用户只能操作自己的数据
    if user_id != current_user_id:
        return jsonify({
            "code": 403,
            "msg": "无权为其他用户添加追踪记录"
        }), 403

    # ============= 新增：验证健康数据ID是否属于该用户 =============
    if health_id:
        health_data = HealthData.query.filter_by(
            data_id=health_id,
            user_id=user_id
        ).first()

        if not health_data:
            return jsonify({
                "code": 400,
                "msg": "健康数据不存在或不属于该用户"
            }), 400
    # ============= 验证结束 =============

    result = TrackingService.add_tracking_record(
        user_id=user_id,
        health_id=health_id,  # 传入health_id
        tracking_content=data.get("tracking_content"),
        track_type=data.get("track_type", 1),
        track_value=data.get("track_value"),
        remark=data.get("remark"),
        next_tracking_time=data.get("next_tracking_time")
    )
    return jsonify(result), result["code"]


@tracking_bp.route("/checkin", methods=["POST"])
@login_required
def health_checkin():
    """健康打卡 - 每天只能一次"""
    data = request.json
    user_id = data.get("user_id")
    current_user_id = session.get('user_id')

    if user_id != current_user_id:
        return jsonify({
            "code": 403,
            "msg": "无权为其他用户打卡"
        }), 403

    result = TrackingService.health_checkin(
        user_id=user_id,
        checkin_content=data.get("checkin_content", "今日已完成健康监测")
    )
    return jsonify(result), result["code"]


@tracking_bp.route("/list", methods=["GET"])
@login_required
def get_tracking_list():
    """查询追踪记录"""
    user_id = request.args.get("user_id", type=int)
    current_user_id = session.get('user_id')

    if user_id != current_user_id:
        return jsonify({
            "code": 403,
            "msg": "无权查看其他用户的追踪记录"
        }), 403

    result = TrackingService.get_tracking_records(user_id=user_id)
    return jsonify(result), result["code"]


@tracking_bp.route("/check-today/<int:user_id>", methods=["GET"])
@login_required
def check_today_checkin(user_id):
    """检查用户今天是否已打卡"""
    current_user_id = session.get('user_id')
    if user_id != current_user_id:
        return jsonify({
            "code": 403,
            "msg": "无权查看其他用户的打卡状态"
        }), 403

    result = TrackingService.check_today_checkin(user_id)
    return jsonify(result), result["code"]