"""绘图档案领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。

图件页除通用绘图字段外，还保留章节、页码、图件版本、上传状态和归档编号，
交付包据此核对章节版本并排除重名补件。
"""
from __future__ import annotations

from app.services.base import BaseModuleService


class DrawingArchiveService(BaseModuleService):
    MODULE = "drawing_archive"
    ENTITY = "绘图记录"
    OPERATION_TERM = "完成绘图"
    ACTION_HOLD = None
    LIST_FIELDS = ["绘图编号", "绘图对象", "绘图类型", "绘图比例", "绘图材料", "绘图人", "绘图日期", "备注说明"]
    REQUIRED_FIELDS = ["绘图编号", "绘图对象", "绘图类型"]
    STATUS_ORDER = ["绘制中", "已完成", "已扫描", "已归档"]
    ACTION_RULES = {"完成绘图": "已完成", "扫描归档": "已扫描", "入库保存": "已归档"}
    NEGATIVE_ACTIONS = []
    EXTRA_FIELDS = [
        "报告编号", "所属报告", "所属章节", "报告章节", "页码", "页序", "图件页码",
        "图件版本", "绘图版本", "归档编号", "归档号", "上传状态", "补传状态", "文件名",
        "外借状态", "外借包编号", "外借签收编号", "外借时间",
    ]
    PRESERVE_EXTRA = True
