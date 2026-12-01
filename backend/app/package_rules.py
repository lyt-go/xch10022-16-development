"""图件证据包规则：章节版本、页码、归档编号和图件比例的纯函数校验。

服务层和示例数据都调用这里，保证“同一内容只对应同一个信封”的判断一致。
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from typing import Any

_MISSING = object()

PAGE_SETTING_STATES = ("补传中", "上传中", "待上传", "未上传", "补传", "作废", "退回")
VERSION_FIELDS = ("图件版本", "绘图版本", "图件版次", "版本号")
ARCHIVE_FIELDS = ("归档编号", "绘图归档编号", "归档号")
PAGE_FIELDS = ("页码", "页序", "图件页码", "图版页码")
SCALE_FIELDS = ("绘图比例", "原稿比例", "比例")
EXPECTED_FIELDS = ("页数", "应有页数", "总页数", "图件页数", "图版页数")


def text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def pick(row: dict[str, Any], fields: tuple[str, ...] | list[str]) -> Any:
    for field in fields:
        if field in row and row.get(field) not in (None, ""):
            return row.get(field)
    return None


def as_page_number(value: Any) -> int | None:
    """页码支持 9、'9'、'第9页'、'P9' 等写法，避免把年份误当页码。"""
    raw = text(value)
    if not raw:
        return None
    if raw.isdigit():
        number = int(raw)
        return number if number > 0 else None
    matched = re.search(r"(?:第\s*(\d+)\s*页|页\s*(\d+)|P\s*(\d+))", raw, re.IGNORECASE)
    if matched:
        number = int(next(group for group in matched.groups() if group))
        return number if number > 0 else None
    return None


def as_count(value: Any) -> int | None:
    raw = text(value)
    if not raw:
        return None
    if raw.isdigit():
        return int(raw)
    matched = re.search(r"(\d+)", raw)
    return int(matched.group(1)) if matched else None


def _same(left: Any, right: Any) -> bool:
    return text(left).casefold() == text(right).casefold()


def chapter_version(chapter: dict[str, Any]) -> tuple[str, str]:
    """返回 (已核版本, 错误原因)。没有可核对的版本时拒绝打包。"""
    declared = text(pick(chapter, ("章节版本", "版本号", "版次")))
    approved = text(pick(chapter, ("核定版本", "已核版本")))
    state = text(pick(chapter, ("版本状态", "核定状态")))
    status = text(chapter.get("status"))

    if approved:
        if declared and not _same(approved, declared):
            return "", f"核定版本 {approved} 与当前章节版本 {declared} 不一致"
        return approved, ""
    if state and any(word in state for word in ("未核", "待核", "退回", "作废")):
        return "", f"章节版本状态为{state}，不能打包"
    if state and any(word in state for word in ("已核", "核定", "已审定")):
        return declared or "V1", ""
    report_state = text(pick(chapter, ("报告状态",)))
    if status in ("待审定", "已发布") or report_state in ("待审定", "已发布"):
        # 校核流程已走到审定的章节，视为当前章节版本已核。
        return declared or "V1", ""
    if declared:
        return "", f"章节版本 {declared} 尚未核定"
    return "", "缺少章节版本与核定结果，无法校验交付包"


def _chapter_name(chapter: dict[str, Any]) -> str:
    return text(pick(chapter, ("报告章节", "章节名称", "章节")))


def _report_number(chapter: dict[str, Any]) -> str:
    return text(pick(chapter, ("报告编号", "报告号")))


def _page_number(row: dict[str, Any]) -> int | None:
    number = as_page_number(pick(row, PAGE_FIELDS))
    if number:
        return number
    for field in ("备注说明", "文件名", "绘图对象", "绘图编号"):
        number = as_page_number(row.get(field))
        if number:
            return number
    return None


def _archive_number(row: dict[str, Any]) -> str:
    archive = text(pick(row, ARCHIVE_FIELDS))
    if archive:
        return archive
    # 旧绘图记录没有“归档编号”字段时，绘图编号就是可核对的归档号。
    return text(pick(row, ("绘图编号",)))


def _page_version(row: dict[str, Any]) -> str:
    return text(pick(row, VERSION_FIELDS))


def _scale(row: dict[str, Any]) -> str:
    return text(pick(row, SCALE_FIELDS))


def _filename_page(name: str) -> int | None:
    matched = re.search(r"(?:第\s*(\d+)\s*页|p\s*0?\d+|页\s*(\d+))", name, re.IGNORECASE)
    if not matched:
        return None
    token = re.search(r"\d+", matched.group(0))
    return int(token.group(0)) if token else None


def _is_still_uploading(row: dict[str, Any]) -> bool:
    state = text(pick(row, ("上传状态", "补传状态", "图件状态")))
    if not state:
        return False
    return any(word in state for word in PAGE_SETTING_STATES)


def _belongs_to_chapter(row: dict[str, Any], chapter: dict[str, Any]) -> tuple[bool, str]:
    chapter_name = _chapter_name(chapter)
    report_number = _report_number(chapter)
    row_report = text(pick(row, ("所属报告", "报告编号")))
    if row_report and report_number and not _same(row_report, report_number):
        return False, f"所属报告 {row_report} 与章节报告 {report_number} 不符"

    row_chapter = text(pick(row, ("所属章节", "报告章节", "章节名称")))
    if row_chapter:
        if not _same(row_chapter, chapter_name):
            return False, f"所属章节 {row_chapter} 与 {chapter_name} 不符"
        return True, ""
    # 兼容旧绘图记录：没有章节字段时，只在绘图对象/文件名/备注中明确写出章节才关联。
    haystack = " ".join(
        text(row.get(field)) for field in ("绘图对象", "文件名", "备注说明")
    )
    if chapter_name and chapter_name in haystack:
        return True, ""
    return False, f"图件未关联{chapter_name}"


def _expected_pages(chapter: dict[str, Any], candidates: list[dict[str, Any]]) -> int:
    declared = as_count(pick(chapter, EXPECTED_FIELDS))
    if declared and declared > 0:
        return declared
    numbers = [page["页码"] for page in candidates if page.get("页码")]
    return max(numbers, default=0)


def build_manifest(
    chapter: dict[str, Any], drawing_rows: list[dict[str, Any]]
) -> tuple[dict[str, Any] | None, str]:
    """按章节与已核版本挑出图件页，并按页码去重、核对归档编号。"""
    approved, error = chapter_version(chapter)
    if not approved:
        return None, error
    chapter_name = _chapter_name(chapter)
    report_number = _report_number(chapter)
    if not chapter_name:
        return None, "章节缺少报告章节字段"

    rows: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for row in drawing_rows:
        belongs, reason = _belongs_to_chapter(row, chapter)
        if not belongs:
            rejected.append({"绘图记录id": row.get("id"), "原因": reason,
                             "归档编号": _archive_number(row), "页码": _page_number(row)})
            continue
        if _is_still_uploading(row):
            rejected.append({"绘图记录id": row.get("id"), "原因": "图件仍在补传",
                             "归档编号": _archive_number(row), "页码": _page_number(row)})
            continue
        version = _page_version(row)
        if not version:
            rejected.append({"绘图记录id": row.get("id"), "原因": "图件缺少版本，无法核对已核版本",
                             "归档编号": _archive_number(row), "页码": _page_number(row)})
            continue
        if not _same(version, approved):
            rejected.append({"绘图记录id": row.get("id"),
                             "原因": f"图件版本 {version} 与已核版本 {approved} 不符",
                             "归档编号": _archive_number(row), "页码": _page_number(row)})
            continue
        page_number = _page_number(row)
        if not page_number:
            rejected.append({"绘图记录id": row.get("id"), "原因": "图件缺少页码",
                             "归档编号": _archive_number(row), "页码": ""})
            continue
        archive = _archive_number(row)
        if not archive:
            rejected.append({"绘图记录id": row.get("id"), "原因": "图件缺少归档编号",
                             "归档编号": "", "页码": page_number})
            continue
        # 文件名写了别的页码却不改图件页码，视为拿重名页补缺件，不予采用。
        name = text(row.get("文件名"))
        named = _filename_page(name) if name else None
        if named and named != page_number:
            rejected.append({"绘图记录id": row.get("id"),
                             "原因": f"文件名页码 {named} 与图件页码 {page_number} 不符",
                             "归档编号": archive, "页码": page_number})
            continue
        upload_state = text(pick(row, ("上传状态", "补传状态", "图件状态")))
        if not upload_state and text(row.get("status")) == "绘制中":
            rejected.append({"绘图记录id": row.get("id"), "原因": "图件尚未绘制完成",
                             "归档编号": archive, "页码": page_number})
            continue
        rows.append({
            "row": row, "row_id": int(row.get("id") or 0), "页码": page_number,
            "归档编号": archive, "图件版本": approved,
            "绘图比例": _scale(row),
            "绘图对象": text(row.get("绘图对象")), "文件名": text(row.get("文件名")),
            "绘图编号": text(row.get("绘图编号")), "上传状态": text(row.get("上传状态")),
        })

    expected = _expected_pages(chapter, rows)
    if expected <= 0:
        chapter_rejects = [
            item for item in rejected
            if "未关联" not in item["原因"] and "所属报告" not in item["原因"]
        ]
        if chapter_rejects:
            return None, (
                "没有可用图件：" + chapter_rejects[0]["原因"]
            )
        return None, "章节缺少页数，且没有可核对页码的图件"

    selected: dict[int, dict[str, Any]] = {}
    for page in rows:
        if page["页码"] > expected:
            rejected.append({"绘图记录id": page["row_id"], "原因": "页码超出章节页数",
                             "归档编号": page["归档编号"], "页码": page["页码"]})
            continue
        current = selected.get(page["页码"])
        if current is None or page["row_id"] > current["row_id"]:
            if current is not None:
                rejected.append({"绘图记录id": current["row_id"], "原因": "同页存在多条图件，采用最后上传的一条",
                                 "归档编号": current["归档编号"], "页码": current["页码"]})
            selected[page["页码"]] = page
        else:
            rejected.append({"绘图记录id": page["row_id"], "原因": "同页存在多条图件，采用最后上传的一条",
                             "归档编号": page["归档编号"], "页码": page["页码"]})

    # 归档编号必须能唯一定位一页；重复编号不能拿来补另一页。
    seen: dict[str, int] = {}
    for page_number in sorted(selected):
        page = selected[page_number]
        archive = page["归档编号"].casefold()
        if archive in seen:
            rejected.append({"绘图记录id": page["row_id"], "原因": f"归档编号 {page['归档编号']} 与其他页重复",
                             "归档编号": page["归档编号"], "页码": page_number})
            del selected[page_number]
        else:
            seen[archive] = page_number

    pages = [
        {
            "绘图记录id": page["row_id"],
            "页码": page_number,
            "归档编号": page["归档编号"],
            "图件版本": approved,
            "绘图比例": page["绘图比例"],
            "绘图对象": page["绘图对象"],
            "文件名": page["文件名"],
            "绘图编号": page["绘图编号"],
            "上传状态": page["上传状态"],
        }
        for page_number, page in sorted(selected.items())
    ]
    missing = [number for number in range(1, expected + 1) if number not in selected]
    manifest = {
        "报告编号": report_number,
        "报告章节": chapter_name,
        "章节版本": approved,
        "应有页数": expected,
        "实收页数": len(pages),
        "pages": pages,
        "missing_pages": missing,
        "rejected": rejected,
        "签名": "",
    }
    manifest["签名"] = manifest_signature(manifest)
    return manifest, ""


def manifest_signature(manifest: dict[str, Any]) -> str:
    payload = {
        "报告编号": text(manifest.get("报告编号")),
        "报告章节": text(manifest.get("报告章节")),
        "章节版本": text(manifest.get("章节版本")),
        "应有页数": int(manifest.get("应有页数") or 0),
        "missing_pages": list(manifest.get("missing_pages") or []),
        "pages": [
            [page.get("页码"), text(page.get("归档编号")), text(page.get("图件版本")),
             page.get("绘图记录id")]
            for page in manifest.get("pages") or []
        ],
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def next_code(rows: list[dict[str, Any]], field: str, prefix: str) -> str:
    """信封、包号和签收号只增不减；旧凭据存在时顺延，不覆盖。"""
    largest = 0
    for row in rows:
        matched = re.search(r"(\d+)\s*$", text(row.get(field)))
        if matched:
            largest = max(largest, int(matched.group(1)))
    year = date.today().year
    return f"{prefix}-{year}-{largest + 1:04d}"
