"""图件交付包样例：同一田野报告下两个章节的校核、绘图和领取状态。

- FIEL-0101 地层章：二十页图件，第 9 页仍在补传；章内已有旧交付包和旧信封。
- FIEL-0201 陶器章：图件齐备，另一枚旧信封仍然保留。
示例只补样例章节和绘图页；已存在的记录不覆盖，交付包由领取接口按批次追加。
"""
from __future__ import annotations

from typing import Any

from app.seed import SEED_ROWS

STRATUM_CHAPTER = {
    "id": 21,
    "status": "待审定",
    "pending": False,
    "abnormal": False,
    "报告编号": "FIEL-0101",
    "所属遗址": "李家山遗址",
    "报告章节": "地层章",
    "编写人": "陈石",
    "校核人": "周岚",
    "审定人": "赵朴",
    "报告状态": "待审定",
    "备注说明": "二十页图件，第九页剖面图补传中",
    "章节版本": "V2",
    "核定版本": "V2",
    "版本状态": "已核定",
    "页数": 20,
}

CERAMIC_CHAPTER = {
    "id": 22,
    "status": "已发布",
    "pending": False,
    "abnormal": False,
    "报告编号": "FIEL-0201",
    "所属遗址": "李家山遗址",
    "报告章节": "陶器章",
    "编写人": "苏禾",
    "校核人": "周岚",
    "审定人": "赵朴",
    "报告状态": "已发布",
    "备注说明": "二十四页图件已随上一批交付包验收",
    "章节版本": "V1",
    "核定版本": "V1",
    "版本状态": "已核定",
    "页数": 24,
}

STRATUM_PAGES = list(range(1, 21))
CERAMIC_PAGES = list(range(1, 25))


def _page(
    *,
    row_id: int,
    report: str,
    chapter: str,
    page: int,
    object_name: str,
    scale: str,
    version: str,
    status: str,
    upload_state: str,
    archive_suffix: str,
    style: str,
) -> dict[str, Any]:
    return {
        "id": row_id,
        "status": status,
        "pending": status != "已归档",
        "abnormal": False,
        "绘图编号": f"DRAW-{report[-4:]}-{page:02d}{archive_suffix}",
        "绘图对象": object_name,
        "绘图类型": style,
        "绘图比例": scale,
        "绘图材料": "硫酸纸",
        "绘图人": "钱塘测绘组",
        "绘图日期": "2026-10-20",
        "备注说明": f"{chapter}第{page}页",
        "报告编号": report,
        "所属章节": chapter,
        "页码": str(page),
        "图件版本": version,
        "上传状态": upload_state,
        "归档编号": f"ARC-{report[-4:]}-{page:02d}-{version}",
        "文件名": f"{chapter}-p{page:02d}-{version.lower()}.tif",
    }


def _stratum_pages() -> list[dict[str, Any]]:
    rows = []
    for row_id, page in enumerate(STRATUM_PAGES, start=201):
        state = "已扫描" if page < 10 else "已归档"
        upload_state = "已上传"
        if page == 9:
            # 第九页仍在补传：档案里有页码，但不能凭同名旧页补缺。
            state = "已完成"
            upload_state = "补传中"
        rows.append(_page(
            row_id=row_id, report="FIEL-0101", chapter="地层章", page=page,
            object_name=f"地层章第 {page} 页剖面图", scale="1:20",
            version="V2", status=state, upload_state=upload_state,
            archive_suffix="", style="剖面图",
        ))
    return rows


def _ceramic_pages() -> list[dict[str, Any]]:
    rows = []
    for offset, page in enumerate(CERAMIC_PAGES):
        row_id = 221 + offset
        rows.append(_page(
            row_id=row_id, report="FIEL-0201", chapter="陶器章", page=page,
            object_name=f"陶器章第 {page} 页器物图", scale="1:4",
            version="V1", status="已归档" if page % 3 else "已扫描",
            upload_state="已上传", archive_suffix="", style="器物图",
        ))
    return rows


def _old_package_manifest(report: str, chapter: str, version: str, pages: int, scale: str) -> dict:
    page_rows = [
        {
            "绘图记录id": 0,
            "页码": number,
            "归档编号": f"ARC-{report[-4:]}-{number:02d}-{version}",
            "图件版本": version,
            "绘图比例": scale,
            "绘图对象": f"{chapter}第 {number} 页图件",
            "文件名": f"{chapter}-p{number:02d}-{version.lower()}.tif",
            "绘图编号": f"DRAW-{report[-4:]}-{number:02d}",
            "上传状态": "已上传",
        }
        for number in range(1, pages + 1)
    ]
    return {
        "报告编号": report,
        "报告章节": chapter,
        "章节版本": version,
        "应有页数": pages,
        "实收页数": pages,
        "pages": page_rows,
        "missing_pages": [],
        "rejected": [],
        "签名": f"archived-{report}-{version}",
    }


OLD_PACKAGES = [
    {
        "id": 1,
        "status": "已验收",
        "pending": False,
        "abnormal": False,
        "包编号": "PKG-2025-0001",
        "信封编号": "ENV-2025-0001",
        "报告编号": "FIEL-0101",
        "报告章节": "地层章",
        "章节版本": "V1",
        "应有页数": 20,
        "实收页数": 20,
        "缺少页码": "",
        "图件清单": "、".join(f"{n}:ARC-0101-{n:02d}-V1" for n in range(1, 21)),
        "验收状态": "已验收",
        "验收页数": 20,
        "可外借页数": 0,
        "外借状态": "已签出",
        "外借页数": 20,
        "外借页码": "1、2、3、4、5、6、7、8、9、10、11、12、13、14、15、16、17、18、19、20",
        "签收编号": "QS-2025-0001",
        "备注说明": "V1 旧版全章签出，已归还；信封保留",
        "领取时间": "2025-11-03 09:20:00",
        "验收时间": "2025-11-03 10:05:00",
        "外借时间": "2025-11-05 14:10:00",
        "manifest": _old_package_manifest("FIEL-0101", "地层章", "V1", 20, "1:20"),
        "rejected": [],
        "missing_pages": [],
    },
    {
        "id": 2,
        "status": "已验收",
        "pending": False,
        "abnormal": False,
        "包编号": "PKG-2025-0002",
        "信封编号": "ENV-2025-0002",
        "报告编号": "FIEL-0201",
        "报告章节": "陶器章",
        "章节版本": "V1",
        "应有页数": 24,
        "实收页数": 24,
        "缺少页码": "",
        "图件清单": "、".join(f"{n}:ARC-0201-{n:02d}-V1" for n in range(1, 25)),
        "验收状态": "已验收",
        "验收页数": 24,
        "可外借页数": 0,
        "外借状态": "已签出",
        "外借页数": 24,
        "外借页码": "、".join(str(n) for n in range(1, 25)),
        "签收编号": "QS-2025-0002",
        "备注说明": "陶器章整章签出，已归还；信封保留",
        "领取时间": "2025-11-03 09:30:00",
        "验收时间": "2025-11-03 10:20:00",
        "外借时间": "2025-11-05 15:00:00",
        "manifest": _old_package_manifest("FIEL-0201", "陶器章", "V1", 24, "1:4"),
        "rejected": [],
        "missing_pages": [],
    },
]


def install_sample() -> None:
    reports = SEED_ROWS["field_report"]
    existing_reports = {row.get("报告编号") for row in reports}
    for row in (STRATUM_CHAPTER, CERAMIC_CHAPTER):
        if row["报告编号"] not in existing_reports:
            reports.append(dict(row))

    drawings = SEED_ROWS["drawing_archive"]
    existing_drawings = {row.get("id") for row in drawings}
    for row in [*_stratum_pages(), *_ceramic_pages()]:
        if row["id"] not in existing_drawings:
            drawings.append(row)

    packages = SEED_ROWS["evidence_package"]
    existing_packages = {row.get("包编号") for row in packages}
    for row in OLD_PACKAGES:
        if row["包编号"] not in existing_packages:
            packages.append(dict(row))


install_sample()
