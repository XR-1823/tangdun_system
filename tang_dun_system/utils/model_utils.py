# -*- coding: utf-8 -*-
# utils/model_utils.py - 完全移除pkl依赖，仅保留兼容接口
"""
注意：此文件仅保留兼容性，实际预测使用临床规则引擎
"""

def load_diabetes_model(model_type="xgb"):
    """兼容性接口 - 返回None，表示使用规则引擎"""
    print("ℹ️ 使用临床规则引擎替代模型文件")
    return None

def predict_diabetes_risk(model, features):
    """兼容性接口 - 直接返回None，实际使用规则引擎"""
    return "规则引擎", 0.0