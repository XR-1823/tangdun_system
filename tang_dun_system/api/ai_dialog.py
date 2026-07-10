# -*- coding: utf-8 -*-
# api/ai_dialog.py
import uuid
import random
import traceback
from datetime import datetime
import concurrent.futures

# 替换flask-executor为原生线程池（彻底脱离Flask上下文）
executor = concurrent.futures.ThreadPoolExecutor(max_workers=5)

from flask import request, jsonify, session
from services import AIService
from utils.auth_decorator import login_required
from . import ai_dialog_bp

# 存储任务状态（全局字典，线程安全）
task_status = {}

# ---------------------- 完全独立的异步任务（无任何Flask依赖） ----------------------
def process_ai_dialog_task(task_id, user_id, question, health_id=None):
    """后台处理AI问诊任务 - 完全独立，无Flask依赖"""
    try:
        print(f"🔄 开始处理任务 {task_id}: {question[:50]}...")
        # 注意：这里不能用current_app，也不能碰任何Flask相关对象
        task_status[task_id]["status"] = "processing"
        
        # 1. 完全独立的数据库连接（所有依赖都在内部导入）
        import pymysql
        from app.config import MYSQL_CONFIG
        
        # 创建数据库连接（添加超时和重连机制）
        conn = None
        try:
            conn = pymysql.connect(
                host=MYSQL_CONFIG["host"],
                port=MYSQL_CONFIG["port"],
                user=MYSQL_CONFIG["user"],
                password=MYSQL_CONFIG["password"],
                database=MYSQL_CONFIG["database"],
                charset=MYSQL_CONFIG["charset"],
                cursorclass=pymysql.cursors.DictCursor,
                connect_timeout=10,
                read_timeout=10,
                write_timeout=10
            )
            
            try:
                with conn.cursor() as cursor:
                    cursor.execute("SET SESSION max_allowed_packet = 16777216")
                conn.commit()
            except Exception:
                pass

            # 2. 获取用户最新健康数据
            health_data = None
            with conn.cursor() as cursor:
                sql = """SELECT * FROM health_data 
                        WHERE user_id = %s 
                        ORDER BY input_time DESC LIMIT 1"""
                cursor.execute(sql, (user_id,))
                health_data = cursor.fetchone()
            
            # 3. 获取预测数据
            predict_data = None
            if health_id:
                with conn.cursor() as cursor:
                    sql = """SELECT * FROM predict_result 
                            WHERE data_id = %s"""
                    cursor.execute(sql, (health_id,))
                    predict_data = cursor.fetchone()
            elif user_id and health_data:
                with conn.cursor() as cursor:
                    sql = """SELECT pr.* FROM predict_result pr
                            JOIN health_data hd ON hd.data_id = pr.data_id
                            WHERE hd.user_id = %s
                            ORDER BY pr.predict_time DESC LIMIT 1"""
                    cursor.execute(sql, (user_id,))
                    predict_data = cursor.fetchone()
            
            # 4. 构建用户健康档案
            user_info = []
            if health_data:
                if health_data.get('bmi'):
                    user_info.append(f"BMI {health_data['bmi']}")
                if health_data.get('high_bp') == 1:
                    user_info.append("高血压")
                if health_data.get('high_chol') == 1:
                    user_info.append("高胆固醇")
                if health_data.get('smoker') == 1:
                    user_info.append("吸烟")
                if health_data.get('phys_activity') == 0:
                    user_info.append("缺乏运动")
            user_info_str = "、".join(user_info) if user_info else "暂无健康数据"
            
            # 5. 构建预测信息
            predict_info = []
            if predict_data:
                risk_levels = {0: "极低", 1: "低", 2: "中", 3: "高", 4: "极高"}
                level = risk_levels.get(predict_data.get('risk_level'), "未知")
                predict_info.append(f"风险等级{level}")
                if predict_data.get('stacking_prob'):
                    predict_info.append(f"风险评分{predict_data['stacking_prob']*100:.1f}%")
            predict_info_str = "、".join(predict_info) if predict_info else ""
            
            # 6. 构建提示词（限制长度，防止AI生成过长回答）
            prompt = f"""用户健康档案：{user_info_str}
预测数据：{predict_info_str}
用户问题：{question}

请根据以上信息回答用户的问题。要求：回答简洁明了，不超过500个汉字。"""
            
            if len(prompt) > 2000:
                prompt = prompt[:2000]
                print(f"⚠️ 提示词过长，已截断至2000字符")
            
            # 7. 调用AI服务（确保AI服务也无Flask依赖）
            from services.ai_service import AIService
            result = AIService.call_multi_api(prompt)
            
            if result["code"] == 200:
                ai_answer = result["data"]
                MAX_ANSWER_LENGTH = 4096
                if len(ai_answer) > MAX_ANSWER_LENGTH:
                    ai_answer = ai_answer[:MAX_ANSWER_LENGTH]
                    print(f"⚠️ AI回答内容过长，已截断至{MAX_ANSWER_LENGTH}字符")
                
                if len(question) > 500:
                    question = question[:500]
                    print(f"⚠️ 用户提问过长，已截断至500字符")
                
                risk_level = predict_data.get('risk_level', 0) if predict_data else 0
                risk_level_map = {0: "极低", 1: "低", 2: "中", 3: "高", 4: "极高"}
                risk_tag = risk_level_map.get(risk_level, "未知")

                try:
                    with conn.cursor() as cursor:
                        sql = """INSERT INTO ai_diagnosis_log 
                                (user_id, user_question, ai_answer, dialog_time, is_read) 
                                VALUES (%s, %s, %s, %s, %s)"""
                        cursor.execute(sql, (
                            user_id, question, ai_answer, 
                            datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 0
                        ))
                        log_id = cursor.lastrowid
                    conn.commit()
                    
                    task_status[task_id]["status"] = "completed"
                    task_status[task_id]["result"] = {
                        "log_id": log_id,
                        "ai_answer": ai_answer,
                        "dialog_time": datetime.now().strftime("%Y-%m-%d %H:%M")
                    }
                    print(f"✅ 任务 {task_id} 完成")
                except pymysql.err.OperationalError as sql_err:
                    if conn:
                        try:
                            conn.rollback()
                        except Exception:
                            pass
                    print(f"❌ SQL操作失败: {sql_err}")
                    raise Exception(f"数据库操作失败: {str(sql_err)}")
            else:
                task_status[task_id]["status"] = "failed"
                task_status[task_id]["error"] = result["msg"]
                
        except Exception as db_e:
            if conn:
                try:
                    conn.rollback()
                except Exception:
                    pass
            raise Exception(f"数据库操作失败: {str(db_e)}")
        finally:
            if conn:
                conn.close()
            
    except Exception as e:
        error_msg = f"❌ 任务 {task_id} 失败: {str(e)}"
        print(error_msg)
        traceback.print_exc()
        # 确保任务状态更新
        task_status[task_id]["status"] = "failed"
        task_status[task_id]["error"] = error_msg

# ---------------------- 接口层（极简，只做参数校验和响应） ----------------------
@ai_dialog_bp.route("/dialog", methods=["POST"])
@login_required
def ai_dialog():
    """异步AI问诊 - 仅做参数校验和返回任务ID，无任何耗时操作"""
    try:
        # 1. 纯参数校验，不碰任何复杂逻辑
        data = request.get_json(silent=True) or {}
        user_id = data.get("user_id")
        question = data.get("question")
        health_id = data.get("health_id")

        current_user_id = session.get('user_id')
        if not user_id or not question or user_id != current_user_id:
            # 提前返回，避免后续操作
            resp = jsonify({
                "code": 403,
                "msg": "参数错误或无权操作",
                "data": None
            })
            return resp, 403

        # 2. 生成任务ID，初始化状态
        task_id = str(uuid.uuid4())
        task_status[task_id] = {
            "status": "pending",
            "user_id": user_id,
            "question": question,
            "health_id": health_id,
            "created_at": datetime.now().isoformat()
        }

        # 3. 提交任务到原生线程池（关键：不绑定Flask上下文）
        executor.submit(process_ai_dialog_task, task_id, user_id, question, health_id)

        # 4. 构建响应（极简，无任何额外操作）
        resp_data = {
            "code": 202,
            "msg": "✨ 您的健康计划正在生成中，请稍等片刻...",
            "data": {
                "task_id": task_id,
                "status": "pending",
                "tip": "大约需要30秒左右，您可以先去喝杯水~ 😊"
            }
        }
        # 关闭Flask的自动Content-Length计算，手动设置（避免冲突）
        resp = jsonify(resp_data)
        resp.direct_passthrough = False  # 禁用流式响应
        return resp
    
    except Exception as e:
        # 异常响应也保持极简
        return jsonify({
            "code": 500,
            "msg": f"服务端错误: {str(e)}",
            "data": None
        }), 500

# ---------------------- 查询结果接口（无修改） ----------------------
@ai_dialog_bp.route("/logs", methods=["GET"])
@login_required
def get_dialog_logs():
    """查询用户全部历史问诊记录"""
    try:
        user_id = request.args.get("user_id", type=int)
        current_user_id = session.get('user_id')

        if not user_id or user_id != current_user_id:
            return jsonify({"code": 403, "msg": "无权查看", "data": None}), 403

        from services.ai_service import AIService
        result = AIService.get_dialog_logs(user_id)
        return jsonify(result)
    except Exception as e:
        return jsonify({"code": 500,
            "msg": f"查询失败: {str(e)}",
            "data": None
        }), 500


@ai_dialog_bp.route("/feedback", methods=["POST"])
@login_required
def save_feedback():
    """提交问诊反馈"""
    try:
        data = request.get_json(silent=True) or {}
        log_id = data.get("log_id")
        feedback = data.get("feedback")
        feedback_note = data.get("feedback_note", "")

        if not log_id or not feedback:
            return jsonify({"code": 400, "msg": "参数错误", "data": None}), 400

        from services.ai_service import AIService
        result = AIService.save_dialog_feedback(log_id, feedback, feedback_note)
        return jsonify(result)
    except Exception as e:
        return jsonify({
            "code": 500,
            "msg": f"提交反馈失败: {str(e)}",
            "data": None
        }), 500


@ai_dialog_bp.route("/result/<task_id>", methods=["GET"])
@login_required
def get_ai_result(task_id):
    """查询AI问诊结果"""
    try:
        user_id = request.args.get("user_id", type=int)
        current_user_id = session.get('user_id')

        if not user_id or user_id != current_user_id:
            return jsonify({"code": 403, "msg": "无权查看", "data": None}), 403

        if task_id in task_status:
            task = task_status[task_id]
            if task["status"] == "completed":
                return jsonify({
                    "code": 200,
                    "msg": "获取成功",
                    "data": {
                        "task_id": task_id,
                        "status": "completed",
                        "result": task["result"]
                    }
                })
            elif task["status"] == "failed":
                return jsonify({
                    "code": 500,
                    "msg": task.get("error", "生成失败"),
                    "data": {"task_id": task_id, "status": "failed"}
                })
            else:
                return jsonify({
                    "code": 202,
                    "msg": "⏳ 您的专属健康计划正在精心制作中，请稍候...",
                    "data": {
                        "task_id": task_id,
                        "status": "pending",
                        "progress": f"大概还需要{random.randint(10, 30)}秒"
                    }
                })

        # 兼容数据库查询
        import pymysql
        from app.config import MYSQL_CONFIG
        conn = pymysql.connect(**MYSQL_CONFIG)
        try:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                sql = """SELECT * FROM ai_diagnosis_log 
                        WHERE user_id = %s AND user_question = %s
                        ORDER BY dialog_time DESC LIMIT 1"""
                cursor.execute(sql, (user_id, request.args.get("question")))
                log = cursor.fetchone()
            
            if log:
                return jsonify({
                    "code": 200,
                    "msg": "获取成功",
                    "data": {
                        "log_id": log["log_id"],
                        "ai_answer": log["ai_answer"],
                        "dialog_time": log["dialog_time"],
                        "status": "completed"
                    }
                })
            else:
                return jsonify({"code": 404, "msg": "任务不存在", "data": None})
        finally:
            conn.close()

    except Exception as e:
        return jsonify({
            "code": 500,
            "msg": f"查询失败: {str(e)}",
            "data": {"task_id": task_id, "status": "error"}
        }), 500

