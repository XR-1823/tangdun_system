# app/utils/db_utils.py
import pymysql
import redis

def init_mysql(mysql_config):
    """初始化MySQL连接"""
    try:
        conn = pymysql.connect(
            host=mysql_config["host"],
            port=mysql_config["port"],
            user=mysql_config["user"],
            password=mysql_config["password"],
            database=mysql_config["database"],
            charset=mysql_config["charset"],
            autocommit=False  # 手动控制事务
        )
        return conn
    except Exception as e:
        print(f"MySQL连接失败：{e}")
        return None

def init_redis(redis_config):
    """初始化Redis连接（用于缓存验证码/Token）"""
    try:
        r = redis.Redis(
            host=redis_config["host"],
            port=redis_config["port"],
            password=redis_config["password"],
            db=redis_config["db"],
            decode_responses=True
        )
        r.ping()  # 测试连接
        return r
    except Exception as e:
        print(f"Redis连接失败：{e}")
        return None