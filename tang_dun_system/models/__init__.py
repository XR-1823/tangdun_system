# -*- coding: utf-8 -*-
# models/__init__.py - 延迟导入db
from flask_sqlalchemy import SQLAlchemy

from app import db


# 延迟导入模型类
def init_models():
    from .user import User, Role, UserRole, PkiCertificate
    from .health import HealthData, PredictResult, HealthTracking
    from .advice import AdviceTemplate, InterventionPlan
    from .ai import AiDiagnosisLog, AiModelConfig

    return {
        "User": User, "Role": Role, "UserRole": UserRole,
        "PkiCertificate": PkiCertificate, "HealthData": HealthData,
        "PredictResult": PredictResult, "HealthTracking": HealthTracking,
        "AdviceTemplate": AdviceTemplate, "InterventionPlan": InterventionPlan,
        "AiDiagnosisLog": AiDiagnosisLog, "AiModelConfig": AiModelConfig
    }