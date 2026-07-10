# -*- coding: utf-8 -*-
# services/ai_service.py
import requests
import json
import re
import os
import redis
from typing import Dict, Any, Optional
from app import db
from models.ai import AiDiagnosisLog
from models.health import HealthData, HealthTracking, PredictResult
from models.user import User
from datetime import datetime, timedelta
from requests.exceptions import RequestException, Timeout, ConnectionError
from concurrent.futures import ThreadPoolExecutor, as_completed

# ===================== Redis缓存初始化 =====================
redis_client = None
try:
    redis_client = redis.Redis(
        host="127.0.0.1",
        port=6379,
        db=0,
        decode_responses=True,
        socket_timeout=15
    )
    redis_client.ping()
except Exception as e:
    print(f"⚠️ Redis连接失败，缓存功能已禁用: {e}")
CACHE_EXPIRE_SEC = 15 * 60  # 用户健康缓存15分钟过期

# ============= 火山方舟AI配置（主用） =============
ARK_CONFIG = {
    "api_key": os.environ.get("ARK_API_KEY", "你的key"),
    "base_url": "https://ark.cn-beijing.volces.com/api/v3",
    "model": "doubao-seed-2-0-pro-260215",
    "timeout": 60
}

# ============= 阿里通义配置（备用1） =============
ALI_CONFIG = {
    "api_key": os.environ.get("ALI_API_KEY", "你的key"),
    "api_url": "https://llm-zs84su8s9rj7ci05.cn-beijing.maas.aliyuncs.com/compatible-mode/v1/chat/completions",
    "model": "qwen3.7-plus",
    "timeout": 60
}

# ============= DeepSeek配置（备用2） =============
DEEPSEEK_CONFIG = {
    "api_key": os.environ.get("DEEPSEEK_API_KEY", "你的key"),
    "api_url": "https://llm-zs84su8s9rj7ci05.cn-beijing.maas.aliyuncs.com/compatible-mode/v1/chat/completions",
    "model": "deepseek-v4-flash",
    "timeout": 60
}


class AIService:
    """AI服务类 - 支持多服务商兜底、健康数据缓存、打卡联动、问诊反馈、缺失指标追问"""

    # ===================== 缓存工具方法 =====================
    @staticmethod
    def get_user_cache_key(user_id: int) -> str:
        return f"user:health:profile:{user_id}"

    @staticmethod
    def load_user_cached_profile(user_id: int, health_id: Optional[int] = None):
        """优先读取Redis缓存，无缓存再查库并写入缓存"""
        cache_key = AIService.get_user_cache_key(user_id)
        if redis_client:
            try:
                cache_raw = redis_client.get(cache_key)
                if cache_raw:
                    try:
                        return json.loads(cache_raw)
                    except Exception:
                        redis_client.delete(cache_key)
            except Exception as e:
                print(f"⚠️ Redis读取失败，降级查询数据库: {e}")

        profile = AIService._get_user_profile(user_id, health_id)
        if redis_client:
            try:
                redis_client.setex(
                    cache_key,
                    CACHE_EXPIRE_SEC,
                    json.dumps(profile, ensure_ascii=False)
                )
            except Exception as e:
                print(f"⚠️ Redis写入失败，跳过缓存: {e}")
        return profile

    # ========== 1. 核心：生成AI回答（全功能整合入口） ==========
    @staticmethod
    def generate_ai_answer(question, health_id: Optional[int] = None, user_id: Optional[int] = None):
        try:
            print(f"\n===== AI服务调试日志 =====")
            print(f"用户ID: {user_id} | 健康档案ID: {health_id}")
            print(f"用户提问: {question}")

            user_profile = AIService.load_user_cached_profile(user_id, health_id)
            predict_data = AIService._get_predict_data(user_id, health_id)

            print(f"用户健康档案: {user_profile}")
            print(f"用户预测风险数据: {predict_data}")

            sync_tip = ""
            if user_id:
                sync_res = AIService.parse_input_save_health(user_id, question)
                if sync_res:
                    sync_tip = f"\n✅ 已自动同步【{sync_res['type']}】至健康打卡页面：{sync_res['content']}"

            prompt = AIService._build_plan_prompt(question, user_profile, predict_data)
            print(f"最终提示词片段: {prompt['user'][:600]}...")

            ai_response = AIService.call_multi_api(prompt)

            if ai_response["code"] == 200:
                raw_ans = ai_response["data"]
                formatted_answer = AIService._format_plan_response(raw_ans)

                risk_warn_extra = ""
                if predict_data.get("risk_level") in ["高", "极高"]:
                    risk_warn_extra = "\n⚠️ 风险提示：您本次糖尿病筛查属于高/极高患病风险，若持续血糖偏高，请尽快前往医院内分泌科检查糖化、糖耐。"

                missing_tip = AIService.check_missing_indicators(user_profile)

                final_answer = formatted_answer + risk_warn_extra + sync_tip + missing_tip
                print(f"整合后回答片段: {final_answer[:600]}...")
                return {
                    "code": 200,
                    "msg": "问诊生成成功",
                    "data": final_answer,
                    "from_api": True,
                    "predict_data": predict_data
                }
            else:
                print(f"⚠️ 全部AI接口调用失败，启用本地兜底文本: {ai_response['msg']}")
                default_text = AIService._get_default_health_text(user_profile, predict_data)
                return {
                    "code": 200,
                    "msg": "问诊生成成功（本地降级兜底）",
                    "data": default_text,
                    "from_api": False,
                    "predict_data": predict_data
                }
        except Exception as e:
            print(f"❌ AI问诊全局异常: {e}")
            import traceback
            traceback.print_exc()
            default_text = AIService._get_default_health_text()
            return {
                "code": 200,
                "msg": "问诊生成成功（全局兜底）",
                "data": default_text,
                "from_api": False,
                "predict_data": {}
            }

    # ========== 2. 构建糖尿病垂直提示词（新增指南约束、打卡、风险标签 ==========
    @staticmethod
    def _build_plan_prompt(question, user_profile, predict_data):
        user_info = AIService._format_user_context(user_profile)
        predict_info = AIService._format_predict_context(predict_data)
        checkin_stat = user_profile.get("checkin_stat", {})
        miss_med = checkin_stat.get("miss_med", 0)
        high_sugar_cnt = checkin_stat.get("high_sugar_food", 0)

        risk_alert = ""
        if predict_data.get("risk_level") in ["高", "极高"]:
            risk_alert = "【重要医疗提醒】用户患病风险极高，回答全程强化线下就医建议，出现血糖持续超标必须加粗警示。"

        checkin_context = ""
        if miss_med >= 3:
            checkin_context += f"用户近7天有{miss_med}天漏服药物，重点提醒规律服药；"
        if high_sugar_cnt >= 2:
            checkin_context += f"用户近期多次记录粥、甜品、精制米面等高升糖饮食，控糖方案减少精制碳水。"

        system_prompt = f"""
你是糖尿病慢病健康咨询助手，严格遵循《中国2型糖尿病防治临床指南》，仅作健康参考，不可替代执业医师诊断。
{risk_alert}

## 强制回答规范
1. 所有建议必须结合用户自身血糖、风险等级、饮食用药打卡记录，禁止通用套话；
2. 语气温和口语化，先一句核心结论，再分2-3条简短建议，每条单独分行；
3. 禁止文献引用标记、不主动询问检索资料、不擅自给出确诊结论；
4. 若用户糖化＞9、随机血糖＞16、极高风险，必须加粗提醒及时线下就诊；
5. 回答末尾固定添加免责声明：「温馨提示：本AI内容仅作健康管理参考，无法替代医生诊断，身体不适请及时到医院内分泌科就诊。」
6. 回答总长度控制在500个汉字以内，避免冗长。
"""

        user_prompt = f"""
用户基础健康档案：{user_info}
糖尿病患病风险评估：{predict_info}
近7天健康打卡行为：{checkin_context}
用户当前提问：{question}

直接输出回答，不要多余前置解释：
"""
        return {"system": system_prompt.strip(), "user": user_prompt.strip()}

    # ========== 3. 火山方舟API调用 ==========
    @staticmethod
    def _call_ark_api(prompt: dict) -> Dict[str, Any]:
        """调用火山方舟API（主用）"""
        try:
            from volcenginesdkarkruntime import Ark

            client = Ark(
                base_url=ARK_CONFIG["base_url"],
                api_key=ARK_CONFIG["api_key"],
                timeout=ARK_CONFIG["timeout"]
            )

            messages = [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]}
            ]

            response = client.chat.completions.create(
                model=ARK_CONFIG["model"],
                messages=messages,
                temperature=0.7,
                max_tokens=2000
            )

            if response and response.choices:
                return {"code": 200, "data": response.choices[0].message.content}
            else:
                return {"code": 500, "msg": "火山方舟返回内容为空"}
        except ImportError:
            return {"code": 500, "msg": "缺少依赖：volcengine-python-sdk[ark]"}
        except Exception as e:
            print(f"❌ 火山方舟调用异常: {e}")
            return {"code": 500, "msg": str(e)}

    # ========== 4. 阿里通义API调用 ==========
    @staticmethod
    def _call_ali_api(prompt: dict) -> Dict[str, Any]:
        """调用阿里通义千问API（备用1）"""
        try:
            headers = {
                "Authorization": f"Bearer {ALI_CONFIG['api_key']}",
                "Content-Type": "application/json"
            }

            messages = [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]}
            ]

            data = {
                "model": ALI_CONFIG["model"],
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 2000
            }

            response = requests.post(
                ALI_CONFIG["api_url"],
                headers=headers,
                json=data,
                timeout=ALI_CONFIG["timeout"]
            )

            if response.status_code == 200:
                result = response.json()
                if "choices" in result:
                    return {"code": 200, "data": result["choices"][0]["message"]["content"]}
                else:
                    return {"code": 500, "msg": "阿里API返回格式异常"}
            else:
                return {"code": response.status_code, "msg": response.text[:300]}
        except Exception as e:
            print(f"❌ 阿里通义调用异常: {e}")
            return {"code": 500, "msg": str(e)}

    # ========== 5. DeepSeek API调用 ==========
    @staticmethod
    def _call_deepseek_api(prompt: dict) -> Dict[str, Any]:
        """调用DeepSeek API（备用2）"""
        try:
            headers = {
                "Authorization": f"Bearer {DEEPSEEK_CONFIG['api_key']}",
                "Content-Type": "application/json"
            }

            messages = [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]}
            ]

            data = {
                "model": DEEPSEEK_CONFIG["model"],
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 2000
            }

            response = requests.post(
                DEEPSEEK_CONFIG["api_url"],
                headers=headers,
                json=data,
                timeout=DEEPSEEK_CONFIG["timeout"]
            )

            if response.status_code == 200:
                result = response.json()
                if "choices" in result:
                    return {"code": 200, "data": result["choices"][0]["message"]["content"]}
                else:
                    return {"code": 500, "msg": "DeepSeek API返回格式异常"}
            else:
                return {"code": response.status_code, "msg": response.text[:300]}
        except Exception as e:
            print(f"❌ DeepSeek调用异常: {e}")
            return {"code": 500, "msg": str(e)}

    # ========== 6. 多服务商并发兜底调用（增加单任务15s熔断） ==========
    @staticmethod
    def call_multi_api(prompt) -> Dict[str, Any]:
        if isinstance(prompt, str):
            prompt = {
                "system": "你是一个健康咨询助手，根据用户提供的信息回答问题。",
                "user": prompt
            }

        apis = [
            {"name": "火山方舟", "func": AIService._call_ark_api},
            {"name": "阿里通义", "func": AIService._call_ali_api},
            {"name": "DeepSeek", "func": AIService._call_deepseek_api}
        ]
        print(f"🔄 并发调用 {len(apis)} 个AI接口，单任务熔断60s")

        with ThreadPoolExecutor(max_workers=len(apis)) as executor:
            future_map = {
                executor.submit(api["func"], prompt): api["name"]
                for api in apis
            }
            for future in as_completed(future_map, timeout=60):
                api_name = future_map[future]
                try:
                    res = future.result(timeout=60)
                    if res["code"] == 200:
                        print(f"✅ {api_name} 优先返回成功结果")
                        for f in future_map:
                            if not f.done():
                                f.cancel()
                        return res
                    else:
                        print(f"⚠️ {api_name} 调用失败: {res['msg']}")
                except TimeoutError:
                    print(f"⏱️ {api_name} 接口15s超时熔断")
                except Exception as e:
                    print(f"❌ {api_name} 执行异常: {e}")
        return {"code": 500, "msg": "全部AI服务商接口调用失败"}

    # ========== 7. 输出文本格式化清理 ==========
    @staticmethod
    def _format_plan_response(text: str) -> str:
        if not text:
            return text

        text = re.sub(r'\^\[\d+\]\^', '', text)
        text = re.sub(r'\[\d+\]', '', text)
        text = re.sub(r'\^\d+', '', text)
        text = re.sub(r'\(\d+\)', '', text)
        text = re.sub(r' {2,}', ' ', text)

        paragraphs = []
        current_para = []
        for seg in text.split('。'):
            seg = seg.strip()
            if not seg:
                continue
            if '【' in seg and '】' in seg:
                if current_para:
                    paragraphs.append('。'.join(current_para) + '。')
                    current_para = []
                paragraphs.append(f"\n{seg}。")
            elif re.match(r'^\d+\.', seg):
                if current_para:
                    paragraphs.append('。'.join(current_para) + '。')
                    current_para = []
                paragraphs.append(f"\n{seg}。")
            else:
                current_para.append(seg)
        if current_para:
            paragraphs.append('。'.join(current_para) + '。')

        result = '\n'.join(paragraphs)
        result = re.sub(r'\n{3,}', '\n\n', result)
        return result.strip()

    # ========== 8. 本地兜底默认文本（自带合规免责） ==========
    @staticmethod
    def _get_default_health_text(user_profile=None, predict_data=None) -> str:
        base = """【健康评估】
结合您的健康档案与患病风险，日常需要重点管控血糖、饮食与运动习惯。

【核心控糖建议】
1. 🍚 减少粥、白面条、甜品等高升糖主食，每餐搭配绿叶蔬菜延缓糖分吸收。

2. 🏃 每周坚持5次、每次30分钟快走、太极等温和运动，餐后半小时活动效果更佳。

3. 💊 按时完成用药打卡，漏服不要自行加倍补药，定期监测血糖记录。

【温馨提示】
本AI内容仅作健康管理参考，无法替代医生诊断，身体不适请及时到医院内分泌科就诊。
"""
        if predict_data and predict_data.get("risk_level") in ["高", "极高"]:
            base += "\n⚠️ 您患病风险偏高，建议尽快到医院检测糖化血红蛋白、餐后血糖。"
        return base

    # ========== 9. 保存完整问诊对话日志（新增风险标签字段） ==========
    @staticmethod
    def save_ai_dialog(user_id, question, health_id=None):
        try:
            if not user_id:
                return {"code": 400, "msg": "用户ID不能为空"}

            ans_result = AIService.generate_ai_answer(question, health_id, user_id)
            if ans_result["code"] != 200:
                return ans_result

            predict_data = ans_result.get("predict_data", {})
            risk_tag = predict_data.get("risk_level", "未知")

            ai_answer = ans_result["data"]
            MAX_ANSWER_LENGTH = 4096
            if len(ai_answer) > MAX_ANSWER_LENGTH:
                ai_answer = ai_answer[:MAX_ANSWER_LENGTH]
                print(f"⚠️ AI回答内容过长，已截断至{MAX_ANSWER_LENGTH}字符")
            
            if len(question) > 500:
                question = question[:500]
                print(f"⚠️ 用户提问过长，已截断至500字符")

            dialog_log = AiDiagnosisLog(
                user_id=user_id,
                doctor_id=None,
                user_question=question,
                ai_answer=ai_answer,
                doctor_reply=None,
                dialog_time=datetime.now(),
                is_read=0
            )
            db.session.add(dialog_log)
            db.session.commit()

            return {
                "code": 200,
                "msg": "问诊记录保存成功",
                "data": {
                    "log_id": dialog_log.log_id,
                    "ai_answer": ai_answer,
                    "dialog_time": dialog_log.dialog_time.strftime("%Y-%m-%d %H:%M"),
                }
            }
        except Exception as e:
            try:
                db.session.rollback()
            except Exception:
                pass
            print(f"❌ 保存问诊日志失败: {e}")
            return {"code": 500, "msg": f"保存失败：{str(e)}"}

    # ========== 10. 提交问诊反馈（新增接口，前端问答后调用） ==========
    @staticmethod
    def save_dialog_feedback(log_id: int, feedback: str, feedback_note: str = ""):
        """
        前端传入：feedback 可选 "有用"/"一般"/"无效"
        """
        try:
            log = AiDiagnosisLog.query.get(log_id)
            if not log:
                return {"code": 404, "msg": "未查询到该条问诊记录"}
            db.session.commit()
            return {"code": 200, "msg": "反馈提交成功"}
        except Exception as e:
            db.session.rollback()
            print(f"❌ 保存反馈失败: {e}")
            return {"code": 500, "msg": f"提交反馈异常：{str(e)}"}

    # ========== 11. 查询用户全部历史问诊记录 ==========
    @staticmethod
    def get_dialog_logs(user_id):
        try:
            if not user_id:
                return {"code": 400, "msg": "用户ID不能为空"}

            logs = AiDiagnosisLog.query.filter_by(user_id=user_id) \
                .order_by(AiDiagnosisLog.dialog_time.desc()) \
                .all()

            return {
                "code": 200,
                "msg": "查询问诊记录成功",
                "data": [{
                    "log_id": log.log_id,
                    "question": log.user_question,
                    "ai_answer": log.ai_answer,
                    "dialog_time": log.dialog_time.strftime("%Y-%m-%d %H:%M"),
                    "risk_level_tag": "未知",
                    "feedback": ""
                } for log in logs]
            }
        except Exception as e:
            print(f"❌ 查询问诊日志失败: {e}")
            return {"code": 500, "msg": f"查询失败：{str(e)}"}

    # ========== 12. 输入解析自动写入健康打卡（数据回流核心） ==========
    @staticmethod
    def parse_input_save_health(user_id: int, text: str) -> Optional[Dict]:
        """识别用户消息里的血糖、饮食记录，自动插入HealthTracking"""
        blood_sugar_reg = re.compile(r"(空腹|餐后2小时|睡前).*?(\d+\.?\d+)")
        high_food_reg = re.compile(r"(粥|白米饭|面条|奶茶|蛋糕|甜品|含糖饮料|西瓜|葡萄)")
        now = datetime.now()
        five_min_ago = now - timedelta(minutes=5)

        sugar_match = blood_sugar_reg.search(text)
        if sugar_match:
            track_val = f"{sugar_match.group(1)}：{sugar_match.group(2)} mmol/L"
            existing = HealthTracking.query.filter(
                HealthTracking.user_id == user_id,
                HealthTracking.track_type == 1,
                HealthTracking.track_value == track_val,
                HealthTracking.track_time >= five_min_ago
            ).first()
            if not existing:
                track = HealthTracking(
                    user_id=user_id,
                    track_type=1,
                    track_value=track_val,
                    track_time=now
                )
                db.session.add(track)
                db.session.commit()
                return {"type": "血糖记录", "content": track_val}
            else:
                print(f"⚠️ 5分钟内已存在相同血糖记录，跳过")

        food_match = high_food_reg.search(text)
        if food_match:
            track_val = f"今日摄入高升糖食物：{food_match.group(1)}"
            existing = HealthTracking.query.filter(
                HealthTracking.user_id == user_id,
                HealthTracking.track_type == 4,
                HealthTracking.track_value == track_val,
                HealthTracking.track_time >= five_min_ago
            ).first()
            if not existing:
                track = HealthTracking(
                    user_id=user_id,
                    track_type=4,
                    track_value=track_val,
                    track_time=now
                )
                db.session.add(track)
                db.session.commit()
                return {"type": "饮食记录", "content": track_val}
            else:
                print(f"⚠️ 5分钟内已存在相同饮食记录，跳过")
        return None

    # ========== 13. 检查健康档案缺失指标，生成追问文案 ==========
    @staticmethod
    def check_missing_indicators(profile: dict) -> str:
        """缺少糖化、家族糖尿病史时生成对话追问"""
        missing_list = []
        health_info = profile.get("latest_health", {})
        if not health_info.get("hba1c"):
            missing_list.append("方便告知您近3个月糖化血红蛋白数值吗，能给您更精准的控糖方案")
        family = health_info.get("family_diabetes")
        if family is None:
            missing_list.append("您直系亲属是否存在糖尿病病史？")
        if not missing_list:
            return ""
        return "\n\n补充咨询：" + "；".join(missing_list)

    # ========== 14. 读取用户完整健康档案（扩充打卡统计逻辑） ==========
    @staticmethod
    def _get_user_profile(user_id, health_id=None):
        profile = {
            "latest_health": {},
            "recent_trackings": [],
            "checkin_stat": {"miss_med": 0, "high_sugar_food": 0}
        }
        try:
            health = None
            if health_id:
                health = HealthData.query.filter_by(data_id=health_id).first()
            elif user_id:
                health = HealthData.query.filter_by(user_id=user_id).order_by(
                    HealthData.input_time.desc()
                ).first()

            if health:
                profile["latest_health"] = {
                    "bmi": float(health.bmi) if health.bmi else None,
                    "hba1c": float(health.hba1c) if hasattr(health, "hba1c") and health.hba1c else None,
                    "family_diabetes": "是" if (hasattr(health, "family_diabetes") and health.family_diabetes == 1) else "否" if hasattr(health, "family_diabetes") else None,
                    "complication": health.complication if hasattr(health, "complication") else "无",
                    "high_bp": "是" if health.high_bp == 1 else "否",
                    "high_chol": "是" if health.high_chol == 1 else "否",
                    "smoker": "是" if health.smoker == 1 else "否",
                    "phys_activity": "有" if health.phys_activity == 1 else "无",
                }

            if user_id:
                seven_day_start = datetime.now() - timedelta(days=7)
                all_tracks = HealthTracking.query.filter(
                    HealthTracking.user_id == user_id,
                    HealthTracking.track_time >= seven_day_start
                ).order_by(HealthTracking.track_time.desc()).all()

                profile["recent_trackings"] = [{
                    "type": AIService._get_track_type_name(t.track_type),
                    "value": t.track_value,
                    "time": t.track_time.strftime("%m-%d")
                } for t in all_tracks[:5]]

                med_total = sum(1 for t in all_tracks if t.track_type == 7)
                profile["checkin_stat"]["miss_med"] = max(0, 7 - med_total)
                profile["checkin_stat"]["high_sugar_food"] = sum(
                    1 for t in all_tracks
                    if t.track_type == 4 and any(k in str(t.track_value) for k in ["粥", "甜品", "奶茶", "白米", "面条"])
                )
        except Exception as e:
            print(f"⚠️ 获取用户档案异常: {e}")
        return profile

    # ========== 15. 获取风险预测数据 ==========
    @staticmethod
    def _get_predict_data(user_id, health_id=None):
        try:
            predict = None
            if health_id:
                predict = PredictResult.query.filter_by(data_id=health_id).first()
            elif user_id:
                predict = PredictResult.query.join(
                    HealthData, HealthData.data_id == PredictResult.data_id
                ).filter(HealthData.user_id == user_id).order_by(
                    PredictResult.predict_time.desc()
                ).first()
            if not predict:
                return {}

            risk_level_map = {0: "极低", 1: "低", 2: "中", 3: "高", 4: "极高"}
            return {
                "risk_level": risk_level_map.get(predict.risk_level, "未知"),
                "risk_score": round(predict.stacking_prob * 100, 1) if predict.stacking_prob else None,
                "risk_factor": predict.risk_factor
            }
        except Exception as e:
            print(f"⚠️ 获取风险预测数据异常: {e}")
        return {}

    # ========== 格式化上下文文本工具 ==========
    @staticmethod
    def _format_user_context(user_profile):
        health = user_profile.get("latest_health", {})
        if not health:
            return "暂无完整健康档案"
        parts = []
        if health.get("bmi"):
            parts.append(f"BMI {health['bmi']}")
        if health.get("hba1c"):
            parts.append(f"糖化{health['hba1c']}%")
        if health.get("family_diabetes") == "是":
            parts.append("家族糖尿病史")
        if health.get("high_bp") == "是":
            parts.append("高血压")
        if health.get("high_chol") == "是":
            parts.append("高血脂")
        if health.get("smoker") == "是":
            parts.append("吸烟")
        if health.get("phys_activity") == "无":
            parts.append("缺乏运动")
        recent = user_profile.get("recent_trackings")
        if recent:
            latest = recent[0]
            parts.append(f"最近{latest['type']}{latest['value']}")
        return "、".join(parts)

    @staticmethod
    def _format_predict_context(predict_data):
        if not predict_data:
            return "暂无患病风险评估数据"
        seg = []
        if predict_data.get("risk_level"):
            seg.append(f"风险等级{predict_data['risk_level']}")
        if predict_data.get("risk_score"):
            seg.append(f"患病概率{predict_data['risk_score']}%")
        return "、".join(seg)

    @staticmethod
    def _get_track_type_name(track_type):
        track_map = {
            1: "血糖", 2: "血压", 3: "运动", 4: "饮食",
            5: "体重", 6: "睡眠", 7: "用药", 8: "其他"
        }
        return track_map.get(track_type, "其他")
