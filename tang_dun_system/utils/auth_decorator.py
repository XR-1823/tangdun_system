# -*- coding: utf-8 -*-
# @Time: 2026/2/14 11:20
# @Author: XiangRui
# @Email: 2785220052@qq.com
# @File: auth_decorator.py
# -*- coding: utf-8 -*-
# utils/auth_decorator.py
from functools import wraps
from flask import session, jsonify, request
from models.user import User


def login_required(f):
    """验证用户是否登录"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 检查session中是否有user_id
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                "code": 401,
                "msg": "未登录，请先登录"
            }), 401

        # 验证用户是否存在
        user = User.query.get(user_id)
        if not user:
            session.clear()
            return jsonify({
                "code": 401,
                "msg": "用户不存在，请重新登录"
            }), 401

        return f(*args, **kwargs)

    return decorated_function


def check_user_ownership(f):
    """检查用户是否有权限操作该资源（验证user_id参数）"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 获取当前登录用户ID
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({
                "code": 401,
                "msg": "未登录，请先登录"
            }), 401

        # 从请求中获取目标用户ID
        target_user_id = None

        # 从URL参数中获取
        if request.view_args and 'user_id' in request.view_args:
            target_user_id = request.view_args.get('user_id')

        # 从查询参数中获取
        if not target_user_id and request.args.get('user_id'):
            target_user_id = request.args.get('user_id')

        # 从JSON body中获取
        if not target_user_id and request.is_json:
            target_user_id = request.json.get('user_id')

        # 如果都没有找到user_id，说明这个接口不需要用户ID验证
        if not target_user_id:
            return f(*args, **kwargs)

        # 转换为整数进行比较
        try:
            target_user_id = int(target_user_id)
        except (ValueError, TypeError):
            return jsonify({
                "code": 400,
                "msg": "无效的用户ID"
            }), 400

        # 验证权限：只有用户自己才能操作自己的数据
        if current_user_id != target_user_id:
            return jsonify({
                "code": 403,
                "msg": "无权操作其他用户的数据"
            }), 403

        return f(*args, **kwargs)

    return decorated_function