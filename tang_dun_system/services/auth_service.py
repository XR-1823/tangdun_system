# -*- coding: utf-8 -*-
# services/auth_service.py
import smtplib
import random
import string
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from models.user import User, UserRole, Role
from models.health import HealthData, PredictResult, HealthTracking
from datetime import datetime, timedelta
from app import redis_client
from app.config import MAIL_CONFIG  # 导入邮件配置


class AuthService:
    """认证服务类 - 邮箱登录版"""

    @staticmethod
    def generate_captcha(length=6):
        """生成数字验证码"""
        return ''.join(random.choices(string.digits, k=length))

    @staticmethod
    def send_email_captcha(email):
        """向用户输入的邮箱发送真实的验证码"""
        try:
            # 1. 生成6位验证码
            captcha = AuthService.generate_captcha(6)

            # 2. 构建邮件内容（使用导入的 MAIL_CONFIG）
            msg = MIMEMultipart()
            msg['From'] = MAIL_CONFIG["from_addr"]
            msg['To'] = email
            msg['Subject'] = Header("糖盾・智医 - 邮箱验证码", 'utf-8')

            # 3. 邮件正文（HTML格式）
            html_content = f"""
            <html>
            <body style="font-family: 'Microsoft YaHei', Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
                <div style="background: linear-gradient(135deg, #2d8cf0, #1c7ed6); padding: 20px; border-radius: 10px 10px 0 0;">
                    <h2 style="color: white; margin: 0;">糖盾・智医 - 邮箱验证</h2>
                </div>
                <div style="background: #f5f7fa; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #e8eef2;">
                    <p style="font-size: 16px; color: #333;">尊敬的用户，您好：</p>
                    <p style="font-size: 16px; color: #333;">您正在进行邮箱验证，验证码为：</p>
                    <div style="background: #fff; padding: 15px; border-radius: 8px; text-align: center; margin: 20px 0; border: 2px dashed #2d8cf0;">
                        <span style="font-size: 32px; font-weight: bold; color: #2d8cf0; letter-spacing: 5px;">{captcha}</span>
                    </div>
                    <p style="font-size: 14px; color: #999;">验证码5分钟内有效，请勿泄露给他人。</p>
                    <p style="font-size: 14px; color: #999;">如果这不是您的操作，请忽略此邮件。</p>
                    <hr style="border: none; border-top: 1px solid #e8eef2; margin: 20px 0;">
                    <p style="font-size: 12px; color: #999;">本邮件由系统自动发送，请勿回复。</p>
                    <p style="font-size: 12px; color: #999;">糖盾・智医 健康管理平台</p>
                </div>
            </body>
            </html>
            """

            msg.attach(MIMEText(html_content, 'html', 'utf-8'))

            # 4. 连接SMTP服务器并发送
            print(f"📧 正在连接邮件服务器 {MAIL_CONFIG['server']}:{MAIL_CONFIG['port']}...")

            # 创建SMTP连接
            if MAIL_CONFIG.get("use_tls", True):
                server = smtplib.SMTP(MAIL_CONFIG["server"], MAIL_CONFIG["port"])
                server.starttls()  # 启用TLS加密
            else:
                server = smtplib.SMTP_SSL(MAIL_CONFIG["server"], MAIL_CONFIG["port"])

            # 登录
            server.login(MAIL_CONFIG["username"], MAIL_CONFIG["password"])

            # 发送邮件
            server.send_message(msg)
            server.quit()

            print(f"✅ 验证码已成功发送至 {email}")

            # 5. 使用 Redis 存储验证码（5分钟过期）
            redis_key = f"captcha:{email}"
            redis_client.setex(redis_key, 300, captcha)  # 300秒 = 5分钟

            # 开发环境可以返回验证码方便测试，生产环境请注释掉
            # return {"code": 200, "msg": "验证码发送成功", "data": captcha}
            return {"code": 200, "msg": "验证码发送成功"}

        except smtplib.SMTPAuthenticationError:
            print(f"❌ SMTP认证失败，请检查邮箱账号和授权码")
            return {"code": 500, "msg": "邮件服务认证失败，请稍后重试"}
        except smtplib.SMTPException as e:
            print(f"❌ SMTP错误: {e}")
            return {"code": 500, "msg": f"邮件发送失败: {str(e)}"}
        except Exception as e:
            print(f"❌ 发送验证码失败: {e}")
            import traceback
            traceback.print_exc()
            return {"code": 500, "msg": f"发送失败：{str(e)}"}

    @staticmethod
    def verify_captcha(email, captcha):
        """验证验证码（使用Redis）"""
        try:
            redis_key = f"captcha:{email}"
            stored_captcha = redis_client.get(redis_key)

            if stored_captcha and stored_captcha == captcha:
                # 验证成功后删除验证码（防止重复使用）
                redis_client.delete(redis_key)
                return True

            return False
        except Exception as e:
            print(f"❌ 验证码验证失败: {e}")
            return False

    @staticmethod
    def register_user(email, password, username=None, phone=None, captcha=None):
        """用户注册 - 使用邮箱"""
        print(f"\n{'=' * 60}")
        print(f"📝 开始注册用户: {email}")
        print(f"{'=' * 60}\n")

        try:
            # 1. 参数校验
            if not email or not password:
                return {"code": 400, "msg": "邮箱和密码不能为空"}

            # 邮箱格式验证
            if '@' not in email or '.' not in email:
                return {"code": 400, "msg": "邮箱格式不正确"}

            if len(password) < 6:
                return {"code": 400, "msg": "密码至少6个字符"}

            # 2. 验证验证码
            if captcha:
                if not AuthService.verify_captcha(email, captcha):
                    return {"code": 400, "msg": "验证码错误或已过期"}

            # 3. 检查邮箱是否已存在
            existing_user = User.query.filter_by(email=email).first()
            if existing_user:
                print(f"❌ 邮箱已注册: {email}")
                return {"code": 400, "msg": "该邮箱已被注册"}

            # 4. 检查手机号
            if phone:
                existing_phone = User.query.filter_by(phone=phone).first()
                if existing_phone:
                    return {"code": 400, "msg": "手机号已注册"}

            # 5. 密码加密
            hashed_pwd = generate_password_hash(password, method='pbkdf2:sha256:600000')

            # 6. 创建用户
            # 如果没有提供用户名，使用邮箱前缀
            if not username:
                username = email.split('@')[0]

            new_user = User(
                username=username,  # 作为昵称
                password=hashed_pwd,
                real_name=username,  # 默认使用昵称
                email=email,  # 邮箱必填
                status=1,
                create_time=datetime.now(),
                update_time=datetime.now()
            )

            # 可选字段
            if phone:
                new_user.phone = phone

            db.session.add(new_user)
            db.session.flush()  # 获取user_id

            print(f"✅ 用户创建成功，ID: {new_user.user_id}")

            # 7. 分配默认角色（个人用户，role_id=1）
            user_role = UserRole(
                user_id=new_user.user_id,
                role_id=1,
                create_time=datetime.now()
            )
            db.session.add(user_role)

            # 8. 提交事务
            db.session.commit()

            # 9. 获取角色名称
            role = Role.query.get(1)
            role_name = role.role_name if role else "个人用户"

            print(f"✅ 注册成功: {email}, 用户ID: {new_user.user_id}")

            return {
                "code": 200,
                "msg": "注册成功",
                "data": {
                    "user_id": new_user.user_id,
                    "email": new_user.email,
                    "username": new_user.username,
                    "real_name": new_user.real_name,
                    "phone": new_user.phone,
                    "role": role_name,
                    "create_time": new_user.create_time.strftime("%Y-%m-%d %H:%M") if new_user.create_time else None
                }
            }

        except Exception as e:
            db.session.rollback()
            print(f"❌ 注册失败: {e}")
            import traceback
            traceback.print_exc()
            return {"code": 500, "msg": f"注册失败：{str(e)}"}

    @staticmethod
    def login_user(email, password):
        """用户登录 - 使用邮箱"""
        try:
            if not email or not password:
                return {"code": 400, "msg": "邮箱和密码不能为空"}

            user = User.query.filter_by(email=email).first()
            if not user:
                print(f"❌ 用户不存在: {email}")
                return {"code": 400, "msg": "邮箱或密码错误"}

            if not check_password_hash(user.password, password):
                print(f"❌ 密码错误: {email}")
                return {"code": 400, "msg": "邮箱或密码错误"}

            if user.status != 1:
                return {"code": 400, "msg": "账号已被禁用"}

            # 获取用户角色
            user_role = UserRole.query.filter_by(user_id=user.user_id).first()
            role_name = "个人用户"
            if user_role:
                role = Role.query.get(user_role.role_id)
                role_name = role.role_name if role else "个人用户"

            print(f"✅ 登录成功: {email}, 用户ID: {user.user_id}")
            return {
                "code": 200,
                "msg": "登录成功",
                "data": {
                    "user_id": user.user_id,
                    "email": user.email,
                    "username": user.username,
                    "real_name": user.real_name,
                    "phone": user.phone,
                    "role": role_name,
                    "create_time": user.create_time.strftime("%Y-%m-%d %H:%M") if user.create_time else None
                }
            }
        except Exception as e:
            print(f"❌ 登录失败: {e}")
            return {"code": 500, "msg": f"登录失败：{str(e)}"}

    # ============= 个人中心相关方法 =============

    @staticmethod
    def get_user_profile(user_id):
        """获取用户个人信息"""
        try:
            print(f"📤 获取用户信息, user_id: {user_id}")

            user = User.query.get(user_id)
            if not user:
                return {"code": 404, "msg": "用户不存在"}

            # 获取用户角色
            user_role = UserRole.query.filter_by(user_id=user.user_id).first()
            role_name = "个人用户"
            if user_role:
                role = Role.query.get(user_role.role_id)
                role_name = role.role_name if role else "个人用户"

            return {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "user_id": user.user_id,
                    "email": user.email,
                    "username": user.username,
                    "real_name": user.real_name,
                    "phone": user.phone,
                    "id_card": user.id_card,
                    "hospital": user.hospital,
                    "title": user.title,
                    "role": role_name,
                    "status": user.status,
                    "create_time": user.create_time.strftime("%Y-%m-%d %H:%M") if user.create_time else None,
                    "update_time": user.update_time.strftime("%Y-%m-%d %H:%M") if user.update_time else None
                }
            }
        except Exception as e:
            print(f"❌ 获取用户信息失败: {e}")
            import traceback
            traceback.print_exc()
            return {"code": 500, "msg": f"获取失败：{str(e)}"}

    @staticmethod
    def update_user_profile(user_id, real_name=None, phone=None, email=None):
        """更新用户个人信息"""
        try:
            print(f"📤 更新用户信息, user_id: {user_id}, real_name: {real_name}, phone: {phone}, email: {email}")

            user = User.query.get(user_id)
            if not user:
                return {"code": 404, "msg": "用户不存在"}

            # 检查手机号唯一性
            if phone and phone != user.phone:
                existing_phone = User.query.filter_by(phone=phone).first()
                if existing_phone:
                    return {"code": 400, "msg": "手机号已被使用"}

            # 检查邮箱唯一性（如果修改邮箱）
            if email and email != user.email:
                existing_email = User.query.filter_by(email=email).first()
                if existing_email:
                    return {"code": 400, "msg": "邮箱已被使用"}

            # 更新字段
            if real_name:
                user.real_name = real_name
            if phone:
                user.phone = phone
            if email:
                user.email = email

            user.update_time = datetime.now()

            db.session.commit()

            print(f"✅ 用户信息更新成功: {user_id}")

            return {
                "code": 200,
                "msg": "更新成功",
                "data": {
                    "user_id": user.user_id,
                    "real_name": user.real_name,
                    "phone": user.phone,
                    "email": user.email
                }
            }
        except Exception as e:
            db.session.rollback()
            print(f"❌ 更新用户信息失败: {e}")
            import traceback
            traceback.print_exc()
            return {"code": 500, "msg": f"更新失败：{str(e)}"}

    @staticmethod
    def get_user_stats(user_id):
        """获取用户统计数据"""
        try:
            print(f"📤 获取用户统计, user_id: {user_id}")

            # 健康记录数
            health_count = HealthData.query.filter_by(user_id=user_id).count()

            # 预测次数（通过健康数据关联）
            predict_count = db.session.query(PredictResult) \
                .join(HealthData, HealthData.data_id == PredictResult.data_id) \
                .filter(HealthData.user_id == user_id) \
                .count()

            # 打卡天数
            checkin_count = HealthTracking.query.filter_by(
                user_id=user_id,
                is_checkin=1
            ).count()

            # 最近的健康记录
            recent_health = HealthData.query.filter_by(user_id=user_id) \
                .order_by(HealthData.input_time.desc()) \
                .first()

            # 最近的预测结果
            recent_predict = db.session.query(PredictResult) \
                .join(HealthData, HealthData.data_id == PredictResult.data_id) \
                .filter(HealthData.user_id == user_id) \
                .order_by(PredictResult.predict_time.desc()) \
                .first()

            return {
                "code": 200,
                "msg": "获取成功",
                "data": {
                    "health_count": health_count,
                    "predict_count": predict_count,
                    "checkin_count": checkin_count,
                    "recent_health_time": recent_health.input_time.strftime(
                        "%Y-%m-%d %H:%M") if recent_health else None,
                    "recent_predict_time": recent_predict.predict_time.strftime(
                        "%Y-%m-%d %H:%M") if recent_predict else None,
                    "recent_risk_level": recent_predict.risk_level if recent_predict else None
                }
            }
        except Exception as e:
            print(f"❌ 获取用户统计失败: {e}")
            import traceback
            traceback.print_exc()
            return {"code": 500, "msg": f"获取失败：{str(e)}"}