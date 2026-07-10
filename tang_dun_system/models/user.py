# -*- coding: utf-8 -*-
# models/user.py
from app import db
from datetime import datetime





class User(db.Model):
    __tablename__ = "sys_user"

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="用户ID")
    username = db.Column(db.String(50), nullable=False, comment="昵称")
    # 关键修复：将password字段长度改为255
    password = db.Column(db.String(255), nullable=False, comment="密码（哈希加密）")  # 原来是100
    real_name = db.Column(db.String(20), nullable=False, comment="真实姓名")
    phone = db.Column(db.String(11), unique=True, comment="手机号")
    email = db.Column(db.String(50), unique=True, nullable=False, comment="邮箱（登录账号）")  # 改为必填
    id_card = db.Column(db.String(18), unique=True, comment="身份证号")
    hospital = db.Column(db.String(100), comment="所属医院")
    title = db.Column(db.String(50), comment="职称")
    status = db.Column(db.SmallInteger, default=1, comment="状态：1正常/0禁用")
    create_time = db.Column(db.DateTime, default=datetime.now, comment="注册时间")
    update_time = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    # 多对多关系
    roles = db.relationship("Role", secondary="sys_user_role", back_populates="users")

    # 一对多关系 - 直接关联的表
    pki_certificates = db.relationship("PkiCertificate", back_populates="user", lazy=True, cascade="all, delete-orphan")
    health_datas = db.relationship("HealthData", back_populates="user", lazy=True, cascade="all, delete-orphan")
    health_trackings = db.relationship("HealthTracking", back_populates="user", lazy=True, cascade="all, delete-orphan")
    intervention_plans = db.relationship("InterventionPlan", back_populates="user", lazy=True,
                                         cascade="all, delete-orphan")

    # 通过 health_data 间接关联，所以这里不能直接定义 predict_results 关系
    # 改为 property 动态获取
    @property
    def predict_results(self):
        """获取用户的所有预测结果"""
        results = []
        for health_data in self.health_datas:
            if health_data.predict_result:
                results.append(health_data.predict_result)
        return results

    # AI问诊日志 - 使用不同的 backref 名称避免冲突
    ai_questions = db.relationship("AiDiagnosisLog",
                                   foreign_keys="AiDiagnosisLog.user_id",
                                   back_populates="patient",
                                   lazy=True,
                                   cascade="all, delete-orphan")

    ai_replies = db.relationship("AiDiagnosisLog",
                                 foreign_keys="AiDiagnosisLog.doctor_id",
                                 back_populates="doctor",
                                 lazy=True)

    def __repr__(self):
        return f"<User {self.email}>"


class Role(db.Model):
    __tablename__ = "sys_role"

    role_id = db.Column(db.SmallInteger, primary_key=True, comment="角色ID")
    role_name = db.Column(db.String(20), nullable=False, comment="角色名称")
    role_desc = db.Column(db.String(100), comment="角色描述")
    create_time = db.Column(db.DateTime, default=datetime.now, comment="创建时间")

    users = db.relationship("User", secondary="sys_user_role", back_populates="roles")

    def __repr__(self):
        return f"<Role {self.role_name}>"


class UserRole(db.Model):
    __tablename__ = "sys_user_role"

    ur_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="关联ID")
    user_id = db.Column(db.Integer, db.ForeignKey("sys_user.user_id"), nullable=False, comment="用户ID")
    role_id = db.Column(db.SmallInteger, db.ForeignKey("sys_role.role_id"), nullable=False, comment="角色ID")
    create_time = db.Column(db.DateTime, default=datetime.now, comment="关联时间")

    __table_args__ = (
        db.UniqueConstraint('user_id', 'role_id', name='idx_user_role'),
    )


class PkiCertificate(db.Model):
    __tablename__ = "sys_pki_certificate"

    cert_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="证书ID")
    user_id = db.Column(db.Integer, db.ForeignKey("sys_user.user_id"), nullable=False, comment="关联用户ID")
    cert_type = db.Column(db.SmallInteger, nullable=False, comment="证书类型")
    cert_content = db.Column(db.Text, nullable=False, comment="证书内容")
    cert_sn = db.Column(db.String(100), unique=True, comment="证书序列号")
    expire_time = db.Column(db.DateTime, nullable=False, comment="过期时间")
    is_valid = db.Column(db.SmallInteger, default=1, comment="是否有效：1有效/0作废")
    create_time = db.Column(db.DateTime, default=datetime.now, comment="证书绑定时间")

    user = db.relationship("User", back_populates="pki_certificates")

    def __repr__(self):
        return f"<PkiCertificate {self.cert_sn}>"