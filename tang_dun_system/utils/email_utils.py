# -*- coding: utf-8 -*-
# @Time: 2026/2/13 13:15
# @Author: XiangRui
# @Email: 2785220052@qq.com
# @File: email_utils.py
# 邮箱验证码发送工具（学生版：模拟发送，可替换为真实邮箱服务）
import smtplib
import random
import string
from email.mime.text import MIMEText
from email.header import Header
from typing import Optional

# 模拟邮箱验证码缓存（实际项目用Redis）
EMAIL_CAPTCHA_CACHE = {}


def generate_email_captcha(length: int = 6) -> str:
    """
    生成邮箱验证码（数字+字母混合）
    :param length: 验证码长度
    :return: 验证码字符串
    """
    captcha = ''.join(random.choices(string.digits + string.ascii_uppercase, k=length))
    print(f"✅ 生成邮箱验证码：{captcha}")
    return captcha


def send_email_captcha(to_email: str, subject: str = "糖盾・智医 - 邮箱验证码") -> Optional[str]:
    """
    发送邮箱验证码（学生版：模拟发送，实际项目替换为真实SMTP）
    :param to_email: 接收邮箱
    :param subject: 邮件标题
    :return: 验证码/None
    """
    try:
        # 1. 生成验证码
        captcha = generate_email_captcha()

        # 2. 模拟SMTP发送（实际项目替换为以下代码）
        """
        # 配置SMTP服务器（以QQ邮箱为例）
        smtp_server = "smtp.qq.com"
        smtp_port = 465
        sender_email = "你的邮箱@qq.com"
        sender_pwd = "你的邮箱授权码"

        # 构建邮件内容
        msg = MIMEText(f"你的验证码是：{captcha}，5分钟内有效。", 'plain', 'utf-8')
        msg['From'] = Header("糖盾・智医", 'utf-8')
        msg['To'] = Header(to_email, 'utf-8')
        msg['Subject'] = Header(subject, 'utf-8')

        # 发送邮件
        with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
            server.login(sender_email, sender_pwd)
            server.sendmail(sender_email, [to_email], msg.as_string())
        """

        # 3. 缓存验证码（5分钟有效期）
        EMAIL_CAPTCHA_CACHE[to_email] = {
            "captcha": captcha,
            "expire_time": random.randint(1, 5) * 60  # 模拟过期时间（秒）
        }

        print(f"✅ 验证码已发送至邮箱：{to_email}（模拟）")
        return captcha
    except Exception as e:
        print(f"❌ 发送邮箱验证码失败：{str(e)}")
        return None


def verify_email_captcha(to_email: str, captcha: str) -> bool:
    """
    验证邮箱验证码（学生版）
    :param to_email: 邮箱地址
    :param captcha: 用户输入的验证码
    :return: 验证结果
    """
    try:
        if to_email not in EMAIL_CAPTCHA_CACHE:
            return False
        cache_info = EMAIL_CAPTCHA_CACHE[to_email]
        # 模拟验证（实际项目需检查过期时间）
        if cache_info["captcha"] == captcha:
            # 验证成功后删除缓存
            del EMAIL_CAPTCHA_CACHE[to_email]
            return True
        return False
    except Exception as e:
        print(f"❌ 验证验证码失败：{str(e)}")
        return False