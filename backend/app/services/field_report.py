"""田野报告领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。

除通用动作外，还提供章节版本核验：交付包只能引用已完成校核的章节版本。
"""
from __future__ import annotations

from typing import Any

from app import package_rules as rules
from app.services.base import BaseModuleService


class FieldReportService(BaseModuleService):
    MODULE = "field_report"
    ENTITY = "报告档案"
    OPERATION_TERM = "提交校核"
    ACTION_HOLD = None
    LIST_FIELDS = ["报告编号", "所属遗址", "报告章节", "编写人", "校核人", "审定人", "报告状态", "备注说明"]
    REQUIRED_FIELDS = ["报告编号", "所属遗址", "报告章节"]
    STATUS_ORDER = ["编写中", "待校核", "待审定", "已发布"]
    ACTION_RULES = {"提交校核": "待校核", "审定通过": "待审定", "批准发布": "已发布"}
    NEGATIVE_ACTIONS = []
    EXTRA_FIELDS = ["章节版本", "版本号", "版次", "核定版本", "已核版本", "版本状态", "核定状态", "页数", "应有页数"]
    PRESERVE_EXTRA = True

    def _create_entry(self, values: dict[str, Any]):
        entry, missing = super()._create_entry(values)
        if entry is not None and not rules.text(entry.get("报告状态")):
            entry["报告状态"] = entry.get("status")
        return entry, missing

    def _run_action(self, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str]:
        entry = store_entry(self, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        target = self.ACTION_RULES.get(action)
        if target is None:
            return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        # 校核通过时，把当前章节版本记为核定版本；后续图件只能引用这个版本。
        if action == "审定通过":
            current = rules.text(rules.pick(entry, ("章节版本", "版本号", "版次"))) or "V1"
            entry.setdefault("核定版本", current)
            entry["版本状态"] = "已核定"
        entry["status"] = target
        entry["pending"] = target != self.STATUS_ORDER[-1]
        entry["abnormal"] = action in self.NEGATIVE_ACTIONS
        return entry, f"{self.ENTITY}已{action}"

    def version_info(self, chapter_id: int) -> dict[str, Any] | None:
        chapter = self.get_entry(chapter_id)
        if chapter is None:
            return None
        approved, error = rules.chapter_version(chapter)
        return {
            "报告档案id": chapter.get("id"),
            "报告编号": rules.text(rules.pick(chapter, ("报告编号", "报告号"))),
            "报告章节": rules.text(rules.pick(chapter, ("报告章节", "章节名称"))),
            "报告状态": chapter.get("status"),
            "章节版本": rules.text(rules.pick(chapter, ("章节版本", "版本号", "版次"))) or "V1",
            "核定版本": approved,
            "版本已核": bool(approved),
            "校验说明": error,
        }


def store_entry(service: BaseModuleService, entry_id: int) -> dict[str, Any] | None:
    from app.store import store
    return store.find(service.MODULE, entry_id)
