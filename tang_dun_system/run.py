# -*- coding: utf-8 -*-
# run.py - 最终完整版：自动建表，表存在则跳过
import sys
import os
import traceback
from datetime import timedelta

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

print("🚀 正在加载项目基础配置...")
try:
    import pymysql
    from app.config import MYSQL_CONFIG
    conn = pymysql.connect(
        host=MYSQL_CONFIG['host'],
        port=MYSQL_CONFIG['port'],
        user=MYSQL_CONFIG['user'],
        password=MYSQL_CONFIG['password'],
        charset=MYSQL_CONFIG['charset']
    )
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_CONFIG['database']} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    conn.commit()
    cursor.close()
    conn.close()
    print(f"✅ 数据库 {MYSQL_CONFIG['database']} 检查/创建完成")
except Exception as e:
    print(f"❌ 创建数据库失败: {e}")

from flask_cors import CORS
from flask import send_from_directory, jsonify, request

try:
    from app import app, db
    print("✅ 成功导入app和db")
except Exception as e:
    print(f"❌ 导入app失败: {e}")
    traceback.print_exc()
    sys.exit(1)

# ===================== 全局数据库初始化（核心改动，不受 __main__ 限制） =====================
with app.app_context():
    print("\n🔍 全局初始化：检查并创建数据表（已有表自动跳过）")
    try:
        # 导入全部数据模型（必须先导入，db才能识别表结构）
        from models.user import User, Role, UserRole, PkiCertificate
        from models.health import HealthData, PredictResult, HealthTracking
        from models.ai import AiDiagnosisLog, AiModelConfig
        from models.advice import AdviceTemplate, InterventionPlan
        print("✅ 全部业务模型导入完成")

        # SQLAlchemy原生逻辑：表不存在则创建，已存在直接跳过
        db.create_all()
        print("✅ 数据表校验完成，缺失表已自动创建")

        # 初始化角色数据：无数据才插入
        if Role.query.count() == 0:
            print("🔍 角色表为空，初始化基础角色")
            roles = [
                Role(role_id=1, role_name='个人用户',
                     role_desc='普通用户，可进行风险筛查、健康管理'),
                Role(role_id=2, role_name='医生',
                     role_desc='基层医生，可查看患者档案、AI辅助诊断'),
                Role(role_id=3, role_name='管理员',
                     role_desc='系统管理员，管理用户、角色、配置')
            ]
            db.session.add_all(roles)
            db.session.commit()
            print("✅ 角色数据初始化成功！")
        else:
            print("ℹ️ 角色数据已存在，跳过初始化")

        # 初始化建议模板：无数据才插入
        if AdviceTemplate.query.count() == 0:
            print("🔍 建议模板表为空，初始化风险模板")
            templates = [
                AdviceTemplate(prob_min=0.0000, prob_max=0.1000,
                               advice_title='极低风险（0~10%）',
                               advice_content='您的糖尿病风险概率为{prob}%（极低风险）！',
                               is_valid=1),
                AdviceTemplate(prob_min=0.1000, prob_max=0.1500,
                               advice_title='低风险（10~15%）',
                               advice_content='您的糖尿病风险概率为{prob}%（低风险）。',
                               is_valid=1),
                AdviceTemplate(prob_min=0.1500, prob_max=0.2000,
                               advice_title='低风险（15~20%）',
                               advice_content='您的糖尿病风险概率为{prob}%（低风险）。',
                               is_valid=1),
                AdviceTemplate(prob_min=0.2000, prob_max=0.4000,
                               advice_title='中风险（20~40%）',
                               advice_content='您的糖尿病风险概率为{prob}%（中风险）。',
                               is_valid=1),
                AdviceTemplate(prob_min=0.4000, prob_max=0.6000,
                               advice_title='中风险（40~60%）',
                               advice_content='您的糖尿病风险概率为{prob}%（中风险）。',
                               is_valid=1),
                AdviceTemplate(prob_min=0.6000, prob_max=0.7500,
                               advice_title='中风险（60~75%）',
                               advice_content='您的糖尿病风险概率为{prob}%（中风险）。',
                               is_valid=1),
                AdviceTemplate(prob_min=0.7500, prob_max=0.9000,
                               advice_title='高风险（75~90%）',
                               advice_content='您的糖尿病风险概率为{prob}%（高风险）。',
                               is_valid=1),
                AdviceTemplate(prob_min=0.9000, prob_max=1.0000,
                               advice_title='极高风险（90~100%）',
                               advice_content='您的糖尿病风险概率为{prob}%（极高风险）！',
                               is_valid=1)
            ]
            db.session.add_all(templates)
            db.session.commit()
            print("✅ 建议模板初始化成功！")
        else:
            print("ℹ️ 建议模板数据已存在，跳过初始化")

        # 统一修改sys_user密码字段长度，已修改则自动捕获异常跳过
        from sqlalchemy import text
        try:
            db.session.execute(
                text("ALTER TABLE sys_user MODIFY password VARCHAR(255) NOT NULL COMMENT '密码（哈希加密）'"))
            db.session.commit()
            print("✅ sys_user表password字段长度修改为255")
        except Exception as e:
            print(f"ℹ️ 字段无需修改：{e}")
            db.session.rollback()

        print("\n🎉 全局数据库初始化全部完成！")
    except Exception as e:
        db.session.rollback()
        print(f"❌ 全局数据库初始化失败：{e}")
        traceback.print_exc()

# ============= 添加Session配置 =============
app.config['SECRET_KEY'] = 'your-secret-key-here-change-this-in-production'  # 生产环境要改
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_PERMANENT'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)
app.config['SESSION_COOKIE_SECURE'] = False  # 开发环境设为False，生产环境要设为True（HTTPS）
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# ============= CORS配置（修改以支持session）=============
CORS(app,
     resources={
         r"/*": {
             "origins": ["http://127.0.0.1:5000", "http://localhost:5000", "http://192.168.31.176:5000"],
             "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
             "allow_headers": ["Content-Type", "Authorization", "X-Requested-With", "Accept", "Origin"],
             "expose_headers": ["Content-Range", "X-Content-Range", "X-Total-Count"],
             "supports_credentials": True,  # 允许携带凭证
             "max_age": 3600
         }
     })

@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', request.headers.get('Origin', '*'))
    response.headers.add('Access-Control-Allow-Headers',
                        'Content-Type,Authorization,X-Requested-With,Accept,Origin')
    response.headers.add('Access-Control-Allow-Methods',
                        'GET,PUT,POST,DELETE,OPTIONS,PATCH')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    response.headers.add('Access-Control-Max-Age', '3600')
    return response

# ============= 首页路由 =============
@app.route("/")
def index():
    """返回静态首页"""
    try:
        return send_from_directory(app.static_folder, 'index.html')
    except Exception as e:
        print(f"❌ 首页加载失败: {e}")
        return jsonify({"code": 500, "msg": f"首页加载失败: {str(e)}"}), 500

# ============= favicon.ico处理 =============
@app.route('/favicon.ico')
def favicon():
    """返回网站图标"""
    try:
        return send_from_directory(app.static_folder, 'favicon.ico')
    except:
        return '', 204

# ============= OPTIONS请求处理 =============
@app.route('/', defaults={'path': ''}, methods=['OPTIONS'])
@app.route('/<path:path>', methods=['OPTIONS'])
def handle_options(path):
    """处理所有OPTIONS请求"""
    response = jsonify({'code': 200, 'msg': 'OK'})
    response.headers.add('Access-Control-Allow-Origin', request.headers.get('Origin', '*'))
    response.headers.add('Access-Control-Allow-Headers',
                         'Content-Type,Authorization,X-Requested-With,Accept,Origin')
    response.headers.add('Access-Control-Allow-Methods',
                         'GET,PUT,POST,DELETE,OPTIONS,PATCH')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    response.headers.add('Access-Control-Max-Age', '3600')
    return response, 200

# ============= 请求日志中间件 =============
@app.before_request
def log_request_info():
    """记录所有请求信息"""
    if not request.path.startswith('/static') and request.path != '/favicon.ico':
        print(f"\n{'=' * 60}")
        print(f"📩 {request.method} {request.path}")
        print(f"🌐 Headers: Origin={request.headers.get('Origin', 'None')}")
        if request.method in ['POST', 'PUT', 'PATCH'] and request.is_json:
            try:
                print(f"📦 Body: {request.get_json()}")
            except:
                print(f"📦 Body: [无法解析JSON]")
        elif request.method == 'GET' and request.args:
            print(f"🔍 Query Params: {dict(request.args)}")
        print(f"{'=' * 60}\n")

# ============= 测试路由 =============
@app.route("/test")
def test_db():
    """测试数据库连接"""
    try:
        from sqlalchemy import text
        db.session.execute(text('SELECT 1'))
        return jsonify({
            "code": 200,
            "msg": "✅ 项目运行正常！",
            "data": {
                "db_connected": True,
                "static_folder": app.static_folder,
                "cors_enabled": True
            }
        })
    except Exception as e:
        return jsonify({
            "code": 500,
            "msg": f"❌ 数据库连接失败：{str(e)}"
        }), 500

# ============= 调试路由 =============
@app.route("/debug")
def debug_info():
    """调试信息"""
    return jsonify({
        "code": 200,
        "data": {
            "project_root": PROJECT_ROOT,
            "static_folder": app.static_folder,
            "registered_routes": [str(rule) for rule in app.url_map.iter_rules()],
            "cors_headers": {
                "allow_origin": request.headers.get('Origin', 'None'),
                "request_headers": dict(request.headers)
            }
        }
    })

@app.route("/debug/routes")
def debug_routes():
    """列出所有注册的路由"""
    routes = []
    for rule in app.url_map.iter_rules():
        if not str(rule).startswith('/static') and not str(rule).startswith('/debug'):
            routes.append({
                'endpoint': rule.endpoint,
                'methods': [m for m in rule.methods if m not in ['HEAD', 'OPTIONS']],
                'path': str(rule)
            })
    return jsonify({
        "code": 200,
        "msg": f"共注册 {len(routes)} 个路由",
        "data": routes
    })

# ============= 全局错误处理器 =============
@app.errorhandler(404)
def not_found_error(e):
    """404错误处理"""
    return jsonify({
        "code": 404,
        "msg": f"请求的资源不存在: {request.path}",
        "detail": str(e)
    }), 404

@app.errorhandler(500)
def internal_error(e):
    """500错误处理"""
    print(f"❌ 500错误: {e}")
    traceback.print_exc()
    return jsonify({
        "code": 500,
        "msg": f"服务器内部错误: {str(e)}",
        "detail": traceback.format_exc()
    }), 500

@app.errorhandler(Exception)
def handle_all_errors(e):
    """捕获所有未处理的异常"""
    print(f"❌ 未处理的异常: {e}")
    traceback.print_exc()
    return jsonify({
        "code": 500,
        "msg": f"系统错误: {str(e)}",
        "error_type": type(e).__name__,
        "detail": traceback.format_exc()
    }), 500

# ============= 处理405错误 =============
@app.errorhandler(405)
def handle_405_error(e):
    """处理405 Method Not Allowed错误"""
    print(f"⚠️ 405错误: {request.method} {request.path}")
    if request.path.startswith('/.well-known/'):
        return '', 204
    return jsonify({
        "code": 405,
        "msg": f"方法 {request.method} 不被允许",
        "path": request.path
    }), 405

# ============= 应用启动 =============
if __name__ == "__main__":
    # 已移除重复的建表、初始化代码，顶层已全局执行
    print("\n" + "=" * 60)
    print("✅ 糖盾·智医 启动成功！")
    print("=" * 60)
    print(f"📂 项目根目录: {PROJECT_ROOT}")
    print(f"📁 静态文件目录: {app.static_folder}")
    print(f"🌐 访问地址: http://127.0.0.1:5000")
    print(f"🛠️ 调试模式: 开启")
    print(f"🔓 CORS: 已启用")
    print("=" * 60 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=True)
