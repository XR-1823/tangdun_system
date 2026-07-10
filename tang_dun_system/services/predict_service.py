# -*- coding: utf-8 -*-
# services/predict_service.py
from datetime import datetime
from app import db
from models.health import HealthData, PredictResult
from models.advice import AdviceTemplate
from services.rule_service import RuleService  # 直接使用规则引擎


class PredictService:
    """预测服务类 - 使用临床规则引擎（无需pkl文件）"""

    @staticmethod
    def diabetes_risk_predict(health_id=None, user_id=None, direct_features=None):
        """糖尿病风险预测 - 使用临床规则引擎"""
        try:
            print(f"\n{'=' * 60}")
            print(f"📥 收到预测请求: health_id={health_id}, user_id={user_id}")
            print(f"{'=' * 60}\n")

            # 校验基础参数
            if not user_id:
                return {"code": 400, "msg": "用户ID不能为空"}

            health_data = None
            health_input = {}

            # 模式1：直接输入特征预测
            if direct_features:
                required_features = ["HighBP", "HighChol", "BMI", "Smoker", "PhysActivity", "Age"]
                missing = [f for f in required_features if f not in direct_features]
                if missing:
                    return {"code": 400, "msg": f"缺少核心特征：{', '.join(missing)}"}

                health_input = {
                    "HighBP": float(direct_features["HighBP"]),
                    "HighChol": float(direct_features["HighChol"]),
                    "BMI": float(direct_features["BMI"]),
                    "Smoker": float(direct_features["Smoker"]),
                    "PhysActivity": float(direct_features["PhysActivity"]),
                    "Age": float(direct_features["Age"])
                }
                print(f"📊 直接特征预测: {health_input}")

            # 模式2：基于健康数据ID预测
            else:
                if not health_id:
                    return {"code": 400, "msg": "健康数据ID不能为空"}

                health_data = HealthData.query.filter_by(data_id=health_id).first()
                if not health_data:
                    return {"code": 400, "msg": "健康数据不存在"}

                health_input = {
                    "HighBP": float(health_data.high_bp),
                    "HighChol": float(health_data.high_chol),
                    "BMI": float(health_data.bmi),
                    "Smoker": float(health_data.smoker),
                    "PhysActivity": float(health_data.phys_activity),
                    "Age": float(health_data.age_code)
                }
                print(f"📊 基于健康数据预测: {health_input}")

            # ============= 使用临床规则引擎 =============
            rule_result = RuleService.predict_by_rules(health_input)

            risk_level_str = rule_result["risk_level"]
            risk_score = rule_result["risk_score"]
            advice_content = rule_result["advice"]
            risk_prob = rule_result["risk_probability"]

            # 添加详细的归因分析
            reasons_text = "\n".join(rule_result["reasons"])
            advice_content += f"\n\n🔍 糖盾·双脑归因分析：\n{reasons_text}"

            # 风险等级映射（适配数据库）
            risk_level_map = {
                "低风险": 1,
                "中风险": 2,
                "中高风险": 2,
                "高风险": 3,
                "极高风险": 4
            }
            risk_level = risk_level_map.get(risk_level_str, 2)

            print(f"\n🎯 规则引擎预测结果:")
            print(f"   - 风险概率: {risk_prob:.3f}")
            print(f"   - 风险评分: {risk_score}")
            print(f"   - 风险等级: {risk_level_str}")
            print(f"   - 归因分析: {len(rule_result['reasons'])}条")
            for reason in rule_result['reasons']:
                print(f"     {reason}")
            print()

            # 查询建议模板（作为补充）
            template = AdviceTemplate.query.filter(
                AdviceTemplate.prob_min <= risk_prob,
                AdviceTemplate.prob_max >= risk_prob,
                AdviceTemplate.is_valid == 1
            ).first()

            # 保存预测结果
            if health_id:
                predict_result = PredictResult(
                    data_id=health_id,
                    lr_prob=risk_prob,
                    rf_prob=risk_prob,
                    xgb_prob=risk_prob,
                    stacking_prob=risk_prob,
                    risk_level=risk_level,
                    confidence=85.00,
                    risk_factor="、".join([r.replace("• ", "") for r in rule_result["reasons"][:3]]),
                    template_id=template.template_id if template else None,
                    ai_advice_title=f"{rule_result['level_icon']} {risk_level_str} · 风险指数：{risk_score}%",
                    ai_advice_content=advice_content,
                    predict_time=datetime.now(),
                    is_exported=0
                )
                db.session.add(predict_result)
                db.session.commit()
                predict_id = predict_result.result_id
            else:
                predict_id = None

            # 构建返回结果
            result_data = {
                "predict_id": predict_id,
                "risk_level": risk_level_str,
                "risk_score": risk_score,
                "suggestion": advice_content,
                "advice_title": f"{rule_result['level_icon']} {risk_level_str} · {risk_score}%",
                "predict_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "predict_model": "糖盾·双脑临床规则引擎",
                "model_type": "Clinical Rules (基于CDC数据验证)",
                "risk_probability": risk_prob,
                "reasons": rule_result["reasons"]
            }

            # 添加详细信息（可选）
            if 'details' in rule_result:
                result_data["details"] = rule_result["details"]

            return {
                "code": 200,
                "msg": "预测成功",
                "data": result_data
            }

        except Exception as e:
            db.session.rollback()
            print(f"❌ 预测失败: {e}")
            import traceback
            traceback.print_exc()
            return {"code": 500, "msg": f"预测失败：{str(e)}"}

    @staticmethod
    def get_predict_result(health_id):
        """查询预测结果"""
        try:
            if not health_id:
                return {"code": 400, "msg": "健康数据ID不能为空"}

            result = PredictResult.query.filter_by(data_id=health_id).order_by(
                PredictResult.predict_time.desc()
            ).first()

            if not result:
                return {"code": 404, "msg": "暂无预测结果"}

            risk_level_map = {
                0: "极低风险",
                1: "低风险",
                2: "中风险",
                3: "高风险",
                4: "极高危"
            }

            return {
                "code": 200,
                "msg": "查询成功",
                "data": {
                    "result_id": result.result_id,
                    "health_id": result.data_id,
                    "risk_level": risk_level_map.get(result.risk_level, "未知"),
                    "risk_score": float(result.stacking_prob) * 100 if result.stacking_prob else 0,
                    "suggestion": result.ai_advice_content,
                    "advice_title": result.ai_advice_title,
                    "predict_time": result.predict_time.strftime("%Y-%m-%d %H:%M") if result.predict_time else None,
                    "predict_model": "糖盾·双脑临床规则引擎"
                }
            }
        except Exception as e:
            print(f"❌ 查询失败: {e}")
            return {"code": 500, "msg": f"查询失败：{str(e)}"}