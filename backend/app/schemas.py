"""通用接口契约；模块字段由领域服务持有，不再为每个模块复制一份模型类。"""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageResult(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int = 1
    size: int = 20


class ActionResult(BaseModel):
    ok: bool
    message: str
    entry: dict[str, Any] | None = None


class EntryPayload(BaseModel):
    values: dict[str, Any] = Field(default_factory=dict)
    remark: str | None = None


class ActionPayload(BaseModel):
    action: str
    remark: str | None = None


class PackageClaimPayload(BaseModel):
    """领取交付包：直接指定报告档案 id，不依赖路由层的章节编号猜测。"""
    chapter_id: int
    operator: str | None = None


class PackageActionPayload(BaseModel):
    """交付包动作兼容两种 POST 体：{"action": ...} 或 {"values": {"action": ...}}。"""
    action: str | None = None
    values: dict[str, Any] = Field(default_factory=dict)
    remark: str | None = None

    def requested_action(self) -> str:
        raw = self.action or self.values.get("action") or self.values.get("动作") or ""
        return str(raw).strip()
