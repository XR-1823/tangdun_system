# -*- coding: utf-8 -*-
# services/rule_service.py
"""
糖盾·双脑 - 临床规则引擎
基于CDC BRFSS数据 + 逻辑回归系数 + 随机森林规则
"""


class RuleService:
    """临床规则驱动预测服务"""

    @staticmethod
    def predict_by_rules(features):
        """
        基于临床规则预测糖尿病风险
        :param features: 包含 HighBP, HighChol, BMI, Smoker, PhysActivity, Age
        :return: (风险等级, 风险概率, 归因分析, 建议)
        """

        # ============= 1. 基础风险 =============
        risk = 0.15  # 基础风险

        # ============= 2. 逻辑回归系数 =============
        # 高血压 - OR=2.57, 对应系数0.944
        if features.get("HighBP", 0) == 1:
            risk += 0.25
            bp_risk = "高血压"
        else:
            bp_risk = None

        # 高胆固醇 - OR=1.85
        if features.get("HighChol", 0) == 1:
            risk += 0.18
            chol_risk = "高胆固醇"
        else:
            chol_risk = None

        # 吸烟 - OR=1.65
        if features.get("Smoker", 0) == 1:
            risk += 0.16
            smoke_risk = "吸烟"
        else:
            smoke_risk = None

        # ============= 3. BMI分层风险（修正版）==============
        bmi = features.get("BMI", 24)

        # 正确的BMI分类标准：
        # 过瘦：<18.5
        # 正常：18.5-24.9
        # 超重：25-29.9
        # 肥胖：≥30

        if bmi >= 30:
            risk += 0.28
            bmi_risk = f"肥胖(BMI={bmi})"
            bmi_level = "肥胖"
            bmi_desc = "肥胖显著增加胰岛素抵抗"
        elif bmi >= 25:
            risk += 0.15
            bmi_risk = f"超重(BMI={bmi})"
            bmi_level = "超重"
            bmi_desc = "超重增加糖尿病风险"
        elif bmi < 18.5:
            risk += 0.05  # 过瘦也有风险
            bmi_risk = f"体重过低(BMI={bmi})"
            bmi_level = "体重过低"
            bmi_desc = "体重过低可能影响代谢健康"
        else:
            # BMI在18.5-24.9之间，正常范围，不加风险
            bmi_risk = None
            bmi_level = "正常"
            bmi_desc = None

        # ============= 4. 年龄风险 =============
        age = features.get("Age", 5)
        if age >= 13:  # 80+
            risk += 0.35
            age_risk = "年龄≥80岁"
            age_level = "极高龄"
        elif age >= 11:  # 70-79
            risk += 0.28
            age_risk = "年龄70-79岁"
            age_level = "高龄"
        elif age >= 9:  # 60-69
            risk += 0.22
            age_risk = "年龄60-69岁"
            age_level = "中老年"
        elif age >= 7:  # 50-59
            risk += 0.15
            age_risk = "年龄50-59岁"
            age_level = "中高龄"
        elif age >= 5:  # 40-49
            risk += 0.08
            age_risk = "年龄40-49岁"
            age_level = "中年"
        else:
            age_risk = None
            age_level = "青年"

        # ============= 5. 运动保护因素 =============
        if features.get("PhysActivity", 1) == 1:
            risk -= 0.12  # 运动降低风险
            activity_risk = "规律运动(保护因素)"
        else:
            activity_risk = "缺乏运动"

        # ============= 6. 高危组合直接提升（XGB召回率保障）=============
        # 规则1: 高龄 + 肥胖
        if (age >= 9 and bmi >= 30):
            risk = max(risk, 0.80)
            combo_risk = "高危组合:高龄+肥胖"
        # 规则2: 高血压 + 缺乏运动
        elif (features.get("HighBP", 0) == 1 and features.get("PhysActivity", 1) == 0):
            risk = max(risk, 0.70)
            combo_risk = "高危组合:高血压+缺乏运动"
        # 规则3: 高胆固醇 + 吸烟
        elif (features.get("HighChol", 0) == 1 and features.get("Smoker", 0) == 1):
            risk = max(risk, 0.65)
            combo_risk = "高危组合:高胆固醇+吸烟"
        # 规则4: 超重 + 缺乏运动 + 年龄
        elif (bmi >= 25 and age >= 7 and features.get("PhysActivity", 1) == 0):
            risk = max(risk, 0.60)
            combo_risk = "风险组合:超重+缺乏运动+中高龄"
        else:
            combo_risk = None

        # ============= 7. 风险范围限制 =============
        risk = max(0.01, min(0.99, risk))
        risk_score = round(risk * 100, 1)

        # ============= 8. 风险等级划分 =============
        if risk >= 0.75:
            risk_level = "高风险"
            level_icon = "🔴"
            level_class = "high"
            advice = "🔴 立即前往社区卫生服务中心进行空腹血糖与糖化血红蛋白检测，并预约家庭医生随访。建议进行24小时动态心电图监测与心脏功能评估。"
        elif risk >= 0.5:
            risk_level = "中高风险"
            level_icon = "🟠"
            level_class = "mid"
            advice = "🟠 建议1个月内进行空腹血糖检测，启动生活方式干预：每周至少150分钟中等强度运动，控制饮食，监测血压。"
        elif risk >= 0.2:
            risk_level = "中风险"
            level_icon = "🟡"
            level_class = "mid"
            advice = "🟡 启动'21天健康计划'：每周3次快走（30分钟/次）、每日1份蔬菜+1份水果、监测血压。建议每半年进行一次血糖检测。"
        else:
            risk_level = "低风险"
            level_icon = "🟢"
            level_class = "low"
            advice = "🟢 恭喜！您当前风险较低，请继续保持健康生活方式。建议每年进行一次常规体检，维持当前健康指标。"

        # ============= 9. 归因分析（修正版）=============
        reasons = []

        # 主要风险因素（按权重排序）- 只添加确实存在的风险
        if features.get("HighBP", 0) == 1:
            reasons.append("• 高血压是首要风险因素（医学证据：OR=2.57）")

        if bmi >= 30:
            reasons.append(f"• 肥胖显著增加胰岛素抵抗（BMI={bmi}）")
        elif bmi >= 25:
            reasons.append(f"• 超重增加糖尿病风险（BMI={bmi}），建议控制体重")

        if age >= 9:
            reasons.append("• 高龄导致β细胞功能自然衰退，是不可逆基础风险")
        elif age >= 7:
            reasons.append("• 年龄增长是糖尿病的重要风险因素")

        if features.get("HighChol", 0) == 1:
            reasons.append("• 高胆固醇与胰岛素抵抗密切相关")
        if features.get("Smoker", 0) == 1:
            reasons.append("• 吸烟损伤血管内皮，加重代谢紊乱")
        if features.get("PhysActivity", 1) == 0:
            reasons.append("• 缺乏运动削弱葡萄糖利用能力")

        if combo_risk:
            reasons.append(f"• {combo_risk}")

        # 如果没有明显风险因素，给出正面评价
        if len(reasons) == 0:
            reasons.append("• 各项指标均在健康范围内，继续保持")
            # 额外检查BMI是否正常
            if 18.5 <= bmi <= 24.9:
                reasons.append(f"• BMI={bmi}处于理想范围（18.5-24.9）")
            if features.get("PhysActivity", 1) == 1:
                reasons.append("• 保持规律运动是重要的保护因素")

        # ============= 10. 返回结果 =============
        result = {
            "risk_level": risk_level,
            "risk_score": risk_score,
            "risk_probability": round(risk, 3),
            "advice": advice,
            "level_icon": level_icon,
            "level_class": level_class,
            "reasons": reasons,
            "details": {
                "bmi_level": bmi_level,
                "bmi_desc": bmi_desc,
                "age_level": age_level,
                "bp_risk": bp_risk,
                "chol_risk": chol_risk,
                "smoke_risk": smoke_risk,
                "activity_risk": activity_risk,
                "combo_risk": combo_risk,
                "bmi_value": bmi,
                "bmi_category": "正常" if 18.5 <= bmi <= 24.9 else
                "过瘦" if bmi < 18.5 else
                "超重" if bmi < 30 else "肥胖"
            }
        }

        return result

    @staticmethod
    def get_bmi_category(bmi):
        """获取BMI分类"""
        if bmi < 18.5:
            return "体重过低"
        elif bmi < 25:
            return "正常"
        elif bmi < 30:
            return "超重"
        else:
            return "肥胖"

    @staticmethod
    def get_risk_factor_explanation():
        """返回风险因子解释"""
        return {
            "高血压": "OR=2.57，是最强的独立风险因子，会损害胰岛素敏感性",
            "高胆固醇": "OR=1.85，血脂异常与糖尿病密切相关",
            "吸烟": "OR=1.65，吸烟导致氧化应激和胰岛素抵抗",
            "肥胖": "BMI≥30时风险显著升高，OR=3.0+",
            "超重": "BMI 25-29.9，风险增加约50%",
            "缺乏运动": "保护因素缺失，风险增加约30%",
            "高龄": "年龄每增加10岁，风险增加约20%"
        }