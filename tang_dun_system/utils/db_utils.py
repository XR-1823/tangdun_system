# -*- coding: utf-8 -*-
# @Time: 2026/2/13 13:14
# @Author: XiangRui
# @Email: 2785220052@qq.com
# @File: db_utils.py
# 数据库操作工具：MySQL/Redis连接、关闭、通用查询
import pymysql
import redis
from pymysql.cursors import DictCursor
from typing import Optional, Dict, Any

def init_mysql(config: Dict[str, Any]) -> Optional[pymysql.connections.Connection]:
    """
    初始化MySQL连接（增强版：添加重连机制）
    :param config: MySQL配置字典
    :return: MySQL连接对象/None
    """
    try:
        conn = pymysql.connect(
            host=config["host"],
            port=config["port"],
            user=config["user"],
            password=config["password"],
            database=config["database"],
            charset=config["charset"],
            cursorclass=DictCursor if config.get("cursorclass") == "DictCursor" else pymysql.cursors.Cursor,
            autocommit=True,  # 自动提交（小项目简化）
            connect_timeout=10  # 连接超时时间
        )
        # 测试连接
        with conn.cursor():
            conn.ping(reconnect=True)
        print("✅ MySQL连接成功！")
        return conn
    except Exception as e:
        print(f"❌ MySQL连接失败：{str(e)}")
        return None

def init_redis(config: Dict[str, Any]) -> Optional[redis.Redis]:
    """
    初始化Redis连接（增强版：添加重连机制）
    :param config: Redis配置字典
    :return: Redis连接对象/None
    """
    try:
        r = redis.Redis(
            host=config["host"],
            port=config["port"],
            db=config["db"],
            password=config["password"],
            decode_responses=config.get("decode_responses", True),
            socket_timeout=5,  # 超时时间
            retry_on_timeout=True  # 超时重连
        )
        # 测试连接
        r.ping()
        print("✅ Redis连接成功！")
        return r
    except Exception as e:
        print(f"❌ Redis连接失败：{str(e)}")
        return None

def close_db_connection(mysql_conn: Optional[pymysql.connections.Connection] = None,
                        redis_conn: Optional[redis.Redis] = None):
    """
    关闭数据库连接（通用工具）
    :param mysql_conn: MySQL连接对象
    :param redis_conn: Redis连接对象
    """
    try:
        if mysql_conn and mysql_conn.open:
            mysql_conn.close()
            print("✅ MySQL连接已关闭")
        if redis_conn:
            redis_conn.close()
            print("✅ Redis连接已关闭")
    except Exception as e:
        print(f"❌ 关闭数据库连接失败：{str(e)}")

def mysql_query(mysql_conn: pymysql.connections.Connection, sql: str, params: tuple = ()) -> Optional[list]:
    """
    通用MySQL查询工具
    :param mysql_conn: MySQL连接对象
    :param sql: 查询SQL语句
    :param params: SQL参数（防注入）
    :return: 查询结果列表/None
    """
    try:
        with mysql_conn.cursor() as cursor:
            cursor.execute(sql, params)
            result = cursor.fetchall()
            return result
    except Exception as e:
        print(f"❌ MySQL查询失败：{str(e)}")
        return None