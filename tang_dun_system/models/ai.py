# -*- coding: utf-8 -*-
# models/ai.py
from app import db
from datetime import datetime


class AiDiagnosisLog(db.Model):
    __tablename__ = "ai_diagnosis_log"

    log_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="日志ID")
    user_id = db.Column(db.Integer, db.ForeignKey("sys_user.user_id"), nullable=False, comment="提问用户ID")
    doctor_id = db.Column(db.Integer, db.ForeignKey("sys_user.user_id"), comment="接诊医生ID")

    user_question = db.Column(db.Text, nullable=False, comment="用户提问内容")
    ai_answer = db.Column(db.Text, nullable=False, comment="AI回答内容")
    doctor_reply = db.Column(db.Text, comment="医生补充回复")

    dialog_time = db.Column(db.DateTime, default=datetime.now, comment="对话时间")
    is_read = db.Column(db.SmallInteger, default=0, comment="是否已读：0否/1是")

    # 新增字段
    risk_level_tag = db.Column(db.String(10), default="未知")  # 本次问诊用户风险等级
    feedback = db.Column(db.String(20), default="")  # 用户反馈：有用/一般/无效
    feedback_note = db.Column(db.Text, default="")  # 反馈补充说明

    # 关系定义
    patient = db.relationship("User", foreign_keys=[user_id], back_populates="ai_questions")
    doctor = db.relationship("User", foreign_keys=[doctor_id], back_populates="ai_replies")

    def __repr__(self):
        return f"<AiDiagnosisLog {self.log_id} - 用户:{self.user_id}>"


class AiModelConfig(db.Model):
    __tablename__ = "ai_model_config"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="配置ID")
    model_name = db.Column(db.String(50), unique=True, nullable=False, comment="模型名称")
    model_api = db.Column(db.String(200), comment="模型API地址")
    api_key = db.Column(db.String(100), comment="API密钥")
    is_active = db.Column(db.SmallInteger, default=1, comment="是否启用：1启用/0禁用")
    create_time = db.Column(db.DateTime, default=datetime.now, comment="创建时间")
    update_time = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    def __repr__(self):
        return f"<AiModelConfig {self.model_name}>"
