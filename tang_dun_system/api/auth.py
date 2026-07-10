# -*- coding: utf-8 -*-
# api/auth.py
from flask import request, jsonify, session
from services import AuthService
from utils.auth_decorator import login_required, check_user_ownership
from . import auth_bp

print("🔄 加载auth视图模块...")


@auth_bp.route("/register", methods=["POST"])
def register():
    """用户注册 - 使用邮箱"""
    print("📝 收到注册请求")
    data = request.json
    result = AuthService.register_user(
        email=data.get("email"),
        password=data.get("password"),
        username=data.get("username"),  # 可选昵称
        phone=data.get("phone"),
        captcha=data.get("captcha")
    )
    return jsonify(result), result["code"]


@auth_bp.route("/login", methods=["POST"])
def login():
    """用户登录 - 使用邮箱"""
    print("📝 收到登录请求")
    data = request.json
    result = AuthService.login_user(
        email=data.get("email"),
        password=data.get("password")
    )

    # 登录成功时保存用户信息到session
    if result["code"] == 200 and result.get("data"):
        session['user_id'] = result["data"]["user_id"]
        session['email'] = result["data"]["email"]
        session['username'] = result["data"]["username"]
        session.permanent = True
        print(f"✅ 用户登录，session已设置: user_id={session['user_id']}, email={session['email']}")

    return jsonify(result), result["code"]


@auth_bp.route("/send-captcha", methods=["POST"])
def send_captcha():
    """发送邮箱验证码"""
    data = request.json
    email = data.get("email")
    if not email:
        return jsonify({"code": 400, "msg": "邮箱不能为空"})

    result = AuthService.send_email_captcha(email)
    return jsonify(result), result["code"]


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """用户退出登录"""
    session.clear()
    return jsonify({
        "code": 200,
        "msg": "退出成功"
    })


@auth_bp.route("/captcha", methods=["GET"])
def get_captcha():
    """获取验证码 - 不需要登录"""
    length = request.args.get("length", 4)
    result = AuthService.generate_captcha(length=int(length))
    return jsonify(result), result["code"]


# ============= 个人中心相关接口（需要登录和权限验证）=============

@auth_bp.route("/profile/<int:user_id>", methods=["GET"])
@login_required
@check_user_ownership
def get_user_profile(user_id):
    """获取用户个人信息 - 只能查看自己的"""
    print(f"📤 获取用户信息, 当前登录用户: {session.get('user_id')}, 请求用户: {user_id}")
    result = AuthService.get_user_profile(user_id)
    return jsonify(result), result["code"]


@auth_bp.route("/profile/update", methods=["POST"])
@login_required
@check_user_ownership
def update_user_profile():
    """更新用户个人信息 - 只能更新自己的"""
    data = request.json
    print(f"📤 更新用户信息, 当前登录用户: {session.get('user_id')}, 请求数据: {data}")
    result = AuthService.update_user_profile(
        user_id=data.get("user_id"),
        real_name=data.get("real_name"),
        phone=data.get("phone"),
        email=data.get("email")
    )
    return jsonify(result), result["code"]


@auth_bp.route("/profile/stats/<int:user_id>", methods=["GET"])
@login_required
@check_user_ownership
def get_user_stats(user_id):
    """获取用户统计数据 - 只能获取自己的"""
    result = AuthService.get_user_stats(user_id)
    return jsonify(result), result["code"]


# ============= 获取当前登录用户信息 =============
@auth_bp.route("/current-user", methods=["GET"])
@login_required
def get_current_user():
    """获取当前登录用户信息"""
    user_id = session.get('user_id')
    result = AuthService.get_user_profile(user_id)
    return jsonify(result), result["code"]


print("✅ auth视图模块加载完成")