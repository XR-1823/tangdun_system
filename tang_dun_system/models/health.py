# -*- coding: utf-8 -*-
# models/health.py
from app import db
from datetime import datetime


class HealthData(db.Model):
    __tablename__ = "health_data"

    data_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="数据ID")
    user_id = db.Column(db.Integer, db.ForeignKey("sys_user.user_id"), nullable=False, comment="关联用户ID")

    age_code = db.Column(db.SmallInteger, nullable=False, comment="年龄组编码")
    bmi = db.Column(db.DECIMAL(5, 1), nullable=False, comment="BMI值")
    high_bp = db.Column(db.SmallInteger, nullable=False, comment="高血压：0否/1是")
    high_chol = db.Column(db.SmallInteger, nullable=False, comment="高胆固醇：0否/1是")
    smoker = db.Column(db.SmallInteger, nullable=False, comment="吸烟：0否/1是")
    phys_activity = db.Column(db.SmallInteger, nullable=False, comment="规律运动：0否/1是")

    input_time = db.Column(db.DateTime, default=datetime.now, comment="录入时间")

    # 关系定义
    user = db.relationship("User", back_populates="health_datas")

    # 预测结果的一对一关系
    predict_result = db.relationship("PredictResult",
                                     back_populates="health_data",
                                     uselist=False,
                                     cascade="all, delete-orphan")

    def __repr__(self):
        return f"<HealthData {self.data_id} - 用户:{self.user_id}>"


class PredictResult(db.Model):
    __tablename__ = "predict_result"

    result_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="结果ID")
    data_id = db.Column(db.Integer, db.ForeignKey("health_data.data_id"), nullable=False, comment="关联健康数据ID")

    # 模型预测结果
    lr_prob = db.Column(db.DECIMAL(6, 4), nullable=False, comment="逻辑回归概率")
    rf_prob = db.Column(db.DECIMAL(6, 4), nullable=False, comment="随机森林概率")
    xgb_prob = db.Column(db.DECIMAL(6, 4), nullable=False, comment="XGBoost概率")
    stacking_prob = db.Column(db.DECIMAL(6, 4), nullable=False, comment="融合模型概率")
    risk_level = db.Column(db.SmallInteger, nullable=False, comment="风险分层")
    confidence = db.Column(db.DECIMAL(5, 2), nullable=False, comment="模型置信度（%）")
    risk_factor = db.Column(db.Text, comment="关键风险因子排序")

    # AI建议
    template_id = db.Column(db.Integer, db.ForeignKey("advice_template.template_id"), comment="关联建议模板ID")
    ai_advice_title = db.Column(db.String(100), comment="建议标题")
    ai_advice_content = db.Column(db.Text, comment="AI个性化建议")
    doctor_advice = db.Column(db.Text, comment="医生补充建议")

    predict_time = db.Column(db.DateTime, default=datetime.now, comment="预测时间")
    is_exported = db.Column(db.SmallInteger, default=0, comment="是否导出报告：0否/1是")

    # 关系定义
    health_data = db.relationship("HealthData", back_populates="predict_result")
    advice_template = db.relationship("AdviceTemplate", backref=db.backref("predict_results", lazy=True))

    # 通过 health_data 关联到 user，不需要直接在 PredictResult 中定义 user 关系
    @property
    def user_id(self):
        """获取关联的用户ID"""
        return self.health_data.user_id if self.health_data else None

    @property
    def user(self):
        """获取关联的用户对象"""
        return self.health_data.user if self.health_data else None

    def __repr__(self):
        return f"<PredictResult {self.result_id} - 风险:{self.risk_level}>"


class HealthTracking(db.Model):
    __tablename__ = "health_tracking"

    track_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="追踪ID")
    user_id = db.Column(db.Integer, db.ForeignKey("sys_user.user_id"), nullable=False, comment="关联用户ID")

    track_type = db.Column(db.SmallInteger, nullable=False, comment="追踪类型")
    track_value = db.Column(db.String(50), nullable=False, comment="追踪值")
    track_time = db.Column(db.DateTime, nullable=False, comment="记录时间")
    remark = db.Column(db.String(200), comment="备注")
    is_checkin = db.Column(db.SmallInteger, default=0, comment="是否打卡完成：0否/1是")

    # 关系定义
    user = db.relationship("User", back_populates="health_trackings")

    def __repr__(self):
        return f"<HealthTracking {self.track_id} - 用户:{self.user_id}>"