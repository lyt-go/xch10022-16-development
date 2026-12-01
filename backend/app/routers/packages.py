"""交付包专用接口：打包预览、领取、验收、外借资格和签收。

全部业务判断在服务层完成，路由只负责把查询参数和回执映射为 HTTP 响应。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query

from app.schemas import ActionResult, PackageActionPayload, PackageClaimPayload
from app.services import service_for
from app.services.evidence_package import PACKAGE_ACTIONS, evidence_package_service

router = APIRouter(prefix="/api/evidence-package", tags=["图件交付包"])


def _chapter_id(payload: PackageClaimPayload) -> int:
    value = payload.chapter_id
    if isinstance(value, bool) or not isinstance(value, int):
        raise HTTPException(status_code=422, detail="chapter_id 必须是报告档案的整数 id")
    return value


@router.get("/preview/{chapter_id}")
def preview_package(chapter_id: int) -> dict[str, Any]:
    """打包前预览：校验章节版本，按页码汇总图件，不改动任何凭据。"""
    manifest, error = evidence_package_service.preview(chapter_id)
    if manifest is None:
        return {"ok": False, "message": error, "chapter_id": chapter_id}
    return {"ok": True, "message": "图件清单已生成，尚未生成交付包", **manifest}


@router.post("/preview")
def preview_package_post(payload: PackageClaimPayload) -> dict[str, Any]:
    manifest, error = evidence_package_service.preview(_chapter_id(payload))
    if manifest is None:
        return {"ok": False, "message": error, "chapter_id": payload.chapter_id}
    return {"ok": True, "message": "图件清单已生成，尚未生成交付包", **manifest}


@router.post("/claim")
def claim_package(payload: PackageClaimPayload) -> ActionResult:
    """领取交付包：生成包编号和信封编号，旧包与旧信封原样保留。"""
    entry, message = evidence_package_service.claim(
        _chapter_id(payload), operator=payload.operator or ""
    )
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/{entry_id}/actions", response_model=ActionResult)
def package_action(entry_id: int, payload: PackageActionPayload) -> ActionResult:
    action = payload.requested_action()
    if not action:
        raise HTTPException(status_code=422, detail="缺少动作 action")
    ok, entry, message = evidence_package_service.run_action_result(entry_id, action)
    return ActionResult(ok=ok, message=message, entry=entry)


@router.get("/{entry_id}/eligibility")
def package_eligibility(entry_id: int) -> dict[str, Any]:
    entry = evidence_package_service.get_entry(entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"图件交付包 {entry_id} 不存在或已归档")
    return {"ok": True, **evidence_package_service.eligibility(entry)}


@router.get("/chapter/{chapter_id}/eligibility")
def chapter_eligibility(chapter_id: int, package_id: int | None = Query(default=None)) -> dict[str, Any]:
    chapter = service_for("field_report").get_entry(chapter_id)
    if chapter is None:
        raise HTTPException(status_code=404, detail=f"报告档案 {chapter_id} 不存在或已归档")
    if package_id is not None:
        package = evidence_package_service.get_entry(package_id)
        if package is None:
            raise HTTPException(status_code=404, detail=f"图件交付包 {package_id} 不存在或已归档")
        return {"ok": True, **evidence_package_service.eligibility(package)}
    report_number = str(chapter.get("报告编号") or "")
    chapter_name = str(chapter.get("报告章节") or "")
    old = evidence_package_service.old_packages(report_number, chapter_name) if report_number else []
    latest_row = (
        evidence_package_service.get_entry(old[-1]["包id"]) if old else None
    )
    return {
        "ok": True,
        "报告档案id": chapter_id,
        "报告编号": report_number,
        "报告章节": chapter_name,
        "old_packages": old,
        "latest": old[-1] if old else None,
        "eligibility": evidence_package_service.eligibility(latest_row or {}, chapter=chapter),
    }


@router.get("/actions")
def package_actions() -> dict[str, Any]:
    return {"actions": PACKAGE_ACTIONS}
