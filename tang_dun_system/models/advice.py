# -*- coding: utf-8 -*-
# models/advice.py
from app import db
from datetime import datetime


class AdviceTemplate(db.Model):
    __tablename__ = "advice_template"

    template_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="建议模板ID")
    prob_min = db.Column(db.DECIMAL(6, 4), nullable=False, comment="概率区间最小值")
    prob_max = db.Column(db.DECIMAL(6, 4), nullable=False, comment="概率区间最大值")
    advice_title = db.Column(db.String(100), nullable=False, comment="建议标题")
    advice_content = db.Column(db.Text, nullable=False, comment="建议模板")
    is_valid = db.Column(db.SmallInteger, default=1, comment="是否有效：1有效/0作废")
    create_time = db.Column(db.DateTime, default=datetime.now, comment="创建时间")

    __table_args__ = (
        db.UniqueConstraint('prob_min', 'prob_max', name='idx_prob_range'),
    )

    def __repr__(self):
        return f"<AdviceTemplate {self.template_id} - {self.advice_title}>"


class InterventionPlan(db.Model):
    __tablename__ = "intervention_plan"

    plan_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="计划ID")
    user_id = db.Column(db.Integer, db.ForeignKey("sys_user.user_id"), nullable=False, comment="关联用户ID")

    plan_type = db.Column(db.SmallInteger, nullable=False, comment="计划类型")
    plan_content = db.Column(db.Text, nullable=False, comment="计划内容")
    start_time = db.Column(db.DateTime, nullable=False, comment="计划开始时间")
    end_time = db.Column(db.DateTime, nullable=False, comment="计划结束时间")
    completion_rate = db.Column(db.DECIMAL(5, 2), default=0, comment="完成率（%）")
    ai_review = db.Column(db.Text, comment="AI复盘结果")

    # 关系定义
    user = db.relationship("User", back_populates="intervention_plans")

    def __repr__(self):
        return f"<InterventionPlan {self.plan_id} - 用户:{self.user_id}>"