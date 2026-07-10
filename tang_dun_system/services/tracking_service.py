# -*- coding: utf-8 -*-
# services/tracking_service.py
from app import db
from models.health import HealthTracking, HealthData
from models.user import User
from datetime import datetime, timedelta


class TrackingService:
    """追踪服务类：封装健康追踪和打卡逻辑"""

    @staticmethod
    def add_tracking_record(user_id, health_id=None, tracking_content=None, track_type=1, track_value=None,
                            remark=None, next_tracking_time=None):
        """
        添加健康追踪记录
        :param user_id: 用户ID
        :param health_id: 关联的健康数据ID（可选）
        :param tracking_content: 追踪内容
        :param track_type: 追踪类型（1=血糖,2=血压,3=运动,4=饮食,5=体重,6=睡眠,7=用药,8=其他）
        :param track_value: 追踪数值
        :param remark: 备注
        :param next_tracking_time: 下次追踪时间
        """
        try:
            if not user_id:
                return {"code": 400, "msg": "用户ID不能为空"}

            if not tracking_content and not track_value:
                return {"code": 400, "msg": "追踪内容不能为空"}

            # 验证用户存在
            user = User.query.get(user_id)
            if not user:
                return {"code": 400, "msg": "用户不存在"}

            # 如果提供了health_id，验证它是否属于该用户
            if health_id:
                health_data = HealthData.query.filter_by(
                    data_id=health_id,
                    user_id=user_id
                ).first()

                if not health_data:
                    return {
                        "code": 400,
                        "msg": f"健康数据ID {health_id} 不存在或不属于该用户"
                    }

            # ============= 处理下次追踪时间 =============
            next_time = None
            if next_tracking_time:
                try:
                    if isinstance(next_tracking_time, str):
                        # 处理 datetime-local 格式 (YYYY-MM-DDTHH:MM)
                        next_time = datetime.strptime(next_tracking_time, "%Y-%m-%dT%H:%M")
                    else:
                        next_time = next_tracking_time
                    print(f"📅 下次追踪时间: {next_time}")
                except Exception as e:
                    print(f"⚠️ 下次追踪时间格式错误: {e}")
            # ============= 处理结束 =============

            # 构建追踪值
            display_value = track_value or tracking_content
            if display_value and len(display_value) > 50:
                display_value = display_value[:50]

            # 类型名称映射（用于日志）
            type_names = {
                1: "血糖", 2: "血压", 3: "运动", 4: "饮食",
                5: "体重", 6: "睡眠", 7: "用药", 8: "其他"
            }
            type_name = type_names.get(track_type, "其他")

            # ============= 构建最终备注（包含下次追踪时间） =============
            final_remark = remark or tracking_content
            if next_time:
                next_time_str = next_time.strftime("%Y-%m-%d %H:%M")
                if final_remark:
                    final_remark += f" [下次追踪: {next_time_str}]"
                else:
                    final_remark = f"下次追踪时间: {next_time_str}"
            # ============= 构建结束 =============

            tracking = HealthTracking(
                user_id=user_id,
                track_type=track_type,
                track_value=display_value,
                track_time=datetime.now(),
                remark=final_remark,  # 使用包含下次追踪时间的备注
                is_checkin=0
            )
            db.session.add(tracking)
            db.session.commit()

            return {
                "code": 200,
                "msg": f"{type_name}记录添加成功",
                "data": {
                    "tracking_id": tracking.track_id,
                    "tracking_time": tracking.track_time.strftime("%Y-%m-%d %H:%M"),
                    "track_type": track_type,
                    "track_type_name": type_name,
                    "health_id": health_id,
                    "next_tracking_time": next_time.strftime("%Y-%m-%d %H:%M") if next_time else None
                }
            }
        except Exception as e:
            db.session.rollback()
            print(f"❌ 添加追踪记录失败: {e}")
            import traceback
            traceback.print_exc()
            return {"code": 500, "msg": f"添加失败：{str(e)}"}

    @staticmethod
    def health_checkin(user_id, checkin_content="今日已完成健康打卡，血糖监测正常"):
        """健康打卡 - 每天只能打卡一次"""
        try:
            if not user_id:
                return {"code": 400, "msg": "用户ID不能为空"}

            user = User.query.get(user_id)
            if not user:
                return {"code": 400, "msg": "用户不存在"}

            # 获取今天的开始和结束时间
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_end = today_start + timedelta(days=1)

            # 查询今天是否已有打卡记录
            existing_checkin = HealthTracking.query.filter(
                HealthTracking.user_id == user_id,
                HealthTracking.is_checkin == 1,
                HealthTracking.track_time >= today_start,
                HealthTracking.track_time < today_end
            ).first()

            if existing_checkin:
                return {
                    "code": 400,
                    "msg": "今天已经打卡过了，每天只能打卡一次",
                    "data": {
                        "existing_checkin": {
                            "time": existing_checkin.track_time.strftime("%H:%M"),
                            "content": existing_checkin.remark or existing_checkin.track_value
                        }
                    }
                }

            checkin = HealthTracking(
                user_id=user_id,
                track_type=1,
                track_value=checkin_content[:50],
                track_time=datetime.now(),
                remark=checkin_content,
                is_checkin=1
            )
            db.session.add(checkin)
            db.session.commit()

            return {
                "code": 200,
                "msg": "打卡成功",
                "data": {
                    "checkin_id": checkin.track_id,
                    "checkin_time": checkin.track_time.strftime("%Y-%m-%d %H:%M"),
                    "message": "今日打卡完成，明天再来吧！"
                }
            }
        except Exception as e:
            db.session.rollback()
            print(f"❌ 打卡失败: {e}")
            return {"code": 500, "msg": f"打卡失败：{str(e)}"}

    @staticmethod
    def get_tracking_records(user_id=None):
        """查询追踪记录"""
        try:
            if not user_id:
                return {"code": 400, "msg": "用户ID不能为空"}

            records = HealthTracking.query.filter_by(user_id=user_id).order_by(
                HealthTracking.track_time.desc()
            ).all()

            record_list = []
            for record in records:
                record_list.append({
                    "track_id": record.track_id,
                    "user_id": record.user_id,
                    "track_type": record.track_type,
                    "track_value": record.track_value,
                    "track_time": record.track_time.strftime("%Y-%m-%d %H:%M"),
                    "remark": record.remark,
                    "is_checkin": record.is_checkin == 1
                })

            return {"code": 200, "msg": "查询成功", "data": record_list}
        except Exception as e:
            print(f"❌ 查询追踪记录失败: {e}")
            return {"code": 500, "msg": f"查询失败：{str(e)}"}

    @staticmethod
    def check_today_checkin(user_id):
        """检查用户今天是否已经打卡"""
        try:
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_end = today_start + timedelta(days=1)

            checkin = HealthTracking.query.filter(
                HealthTracking.user_id == user_id,
                HealthTracking.is_checkin == 1,
                HealthTracking.track_time >= today_start,
                HealthTracking.track_time < today_end
            ).first()

            if checkin:
                return {
                    "code": 200,
                    "msg": "今日已打卡",
                    "data": {
                        "has_checkin": True,
                        "checkin_time": checkin.track_time.strftime("%H:%M"),
                        "content": checkin.remark or checkin.track_value
                    }
                }
            else:
                return {
                    "code": 200,
                    "msg": "今日未打卡",
                    "data": {
                        "has_checkin": False
                    }
                }
        except Exception as e:
            print(f"❌ 检查打卡状态失败: {e}")
            return {"code": 500, "msg": f"检查失败：{str(e)}"}