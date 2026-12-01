"""图件交付包领域服务：按章节生成、归档验收与外借签出。

交付包是“领取即追加”的凭据：每次打包生成新的包编号和信封编号，旧包和旧信封
原样保留。生成失败、重复领取或补传同名图件都不会改写已经验收的凭据。
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app import package_rules as rules
from app.services.base import BaseModuleService
from app.store import store


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")


CLASS_STATUS = ["待验收", "部分验收", "已验收"]
PACKAGE_ACTIONS = ["验收证据包", "整章外借", "分页外借", "签收外借"]
ACTION_ALIASES = {
    "验收": "验收证据包",
    "受理": "验收证据包",
    "受理证据页": "验收证据包",
    "验收证据页": "验收证据包",
    "整章外借": "整章外借",
    "整章签出": "整章外借",
    "外借": "整章外借",
    "外借请求": "整章外借",
    "申请外借": "整章外借",
    "办理外借": "整章外借",
    "分页外借": "分页外借",
    "部分外借": "分页外借",
    "分页签出": "分页外借",
    "签收": "签收外借",
    "签收外借": "签收外借",
    "签收回执": "签收外借",
}

PACKAGE_LIST_FIELDS = [
    "包编号", "报告编号", "报告章节", "章节版本", "信封编号", "应有页数", "实收页数",
    "缺少页码", "图件清单", "验收状态", "验收页数", "可外借页数", "外借状态",
    "外借页数", "外借页码", "签收编号", "备注说明",
]

PACKAGE_REQUIRED_FIELDS = ["报告编号", "报告章节", "章节版本"]


def _pages_label(pages: list[dict[str, Any]] | None) -> str:
    return "、".join(str(page.get("页码")) for page in pages or [])


def _manifest_for(package: dict[str, Any]) -> dict[str, Any] | None:
    manifest = package.get("manifest")
    return manifest if isinstance(manifest, dict) else None


def _accepted(package: dict[str, Any]) -> bool:
    return bool(package.get("验收页数")) and package.get("status") in ("已验收", "部分验收")


class EvidencePackageService(BaseModuleService):
    MODULE = "evidence_package"
    ENTITY = "图件交付包"
    OPERATION_TERM = "领取交付包"
    ACTION_HOLD = None
    LIST_FIELDS = PACKAGE_LIST_FIELDS
    REQUIRED_FIELDS = PACKAGE_REQUIRED_FIELDS
    STATUS_ORDER = CLASS_STATUS
    ACTION_RULES = {action: "已验收" for action in PACKAGE_ACTIONS}
    NEGATIVE_ACTIONS: list[str] = []

    # ---- 打包 ---------------------------------------------------------
    def create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        # 交付包必须由领取接口生成，避免绕过章节版本和图件清单直接登记半成品。
        return None, ["交付包需通过领取接口生成，不能直接登记"]

    def preview(self, chapter_id: int) -> tuple[dict[str, Any] | None, str]:
        chapter = store.find("field_report", chapter_id)
        if chapter is None:
            return None, f"报告档案 {chapter_id} 不存在或已归档"
        manifest, error = rules.build_manifest(chapter, store.rows("drawing_archive"))
        if manifest is None:
            return None, error
        return manifest, ""

    def claim(self, chapter_id: int, *, operator: str = "") -> tuple[dict[str, Any] | None, str]:
        chapter = store.find("field_report", chapter_id)
        if chapter is None:
            return None, f"报告档案 {chapter_id} 不存在或已归档"
        report_number = rules.text(rules.pick(chapter, ("报告编号", "报告号")))
        chapter_name = rules.text(rules.pick(chapter, ("报告章节", "章节名称")))
        with store.edit("evidence_package"):
            rows = store.rows("evidence_package")
            # 事务内重新读取章节与绘图档案，避免打包时用到过期的章节版本。
            chapter = store.find("field_report", chapter_id) or chapter
            manifest, error = rules.build_manifest(chapter, store.rows("drawing_archive"))
            if manifest is None:
                # 打包失败只回执错误，不追加半成品包，也不改动任何旧信封。
                return None, error

            entry = {
                "id": max((int(row.get("id", 0)) for row in rows), default=0) + 1,
                "包编号": rules.next_code(rows, "包编号", "PKG"),
                "信封编号": rules.next_code(rows, "信封编号", "ENV"),
                "报告编号": report_number,
                "报告章节": chapter_name,
                "章节版本": manifest["章节版本"],
                "应有页数": manifest["应有页数"],
                "实收页数": manifest["实收页数"],
                "缺少页码": "、".join(str(number) for number in manifest["missing_pages"]),
                "图件清单": "、".join(
                    f"{page['页码']}:{page['归档编号']}" for page in manifest["pages"]
                ),
                "验收状态": "待验收",
                "验收页数": 0,
                "可外借页数": 0,
                "外借状态": "未申请",
                "外借页数": 0,
                "外借页码": "",
                "签收编号": "",
                "备注说明": rules.text(operator) or rules.text(chapter.get("校核人")),
                "status": "待验收",
                "pending": True,
                "abnormal": False,
                "领取时间": _now(),
                "验收时间": "",
                "外借时间": "",
                "manifest": manifest,
                "rejected": manifest.get("rejected") or [],
                "missing_pages": list(manifest.get("missing_pages") or []),
            }
            rows.append(entry)
            if manifest["missing_pages"]:
                message = (
                    f"已领取 {entry['包编号']}（信封 {entry['信封编号']}）："
                    f"应有 {manifest['应有页数']} 页，实收 {manifest['实收页数']} 页，"
                    f"缺第{'、'.join(str(n) for n in manifest['missing_pages'])}页"
                )
            else:
                message = (
                    f"已领取 {entry['包编号']}（信封 {entry['信封编号']}）："
                    f"{manifest['应有页数']} 页图件齐备"
                )
            return entry, message

    # ---- 动作 ---------------------------------------------------------
    def run_action_result(
        self, entry_id: int, action: str
    ) -> tuple[bool, dict[str, Any] | None, str]:
        """动作回执：第三个值区分“已办理”和“按规则拒绝”，拒绝时仍带回凭据。"""
        canonical = ACTION_ALIASES.get(action.strip(), action.strip())
        # 外借同时写回绘图档案页，签出范围内的页带包号和签收号，缺页保持原状。
        with store.edit_many(["evidence_package", "drawing_archive"]):
            entry, message, ok = self._run_action(entry_id, canonical)
            if entry is not None:
                return ok, entry, message
            return False, store.find(self.MODULE, entry_id), message

    def run_action(self, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str]:
        ok, entry, message = self.run_action_result(entry_id, action)
        return (entry if ok else None), message

    def _run_action(self, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str, bool]:
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档", False
        if action == "验收证据包":
            ok, message = self._accept(entry)
            return entry, message, ok
        if action in ("整章外借", "签收外借", "分页外借"):
            return self._lend(entry, action)
        return None, f"动作「{action}」不属于{self.MODULE}可执行范围", False

    def _accept(self, entry: dict[str, Any]) -> tuple[bool, str]:
        if entry.get("验收状态") in ("已验收", "部分验收"):
            return False, (
                f"交付包 {entry.get('包编号')} 已验收，信封 {entry.get('信封编号')} 保留，"
                "不重复覆盖；如需新图件请重新领取交付包"
            )
        manifest = _manifest_for(entry) or {}
        accepted_pages = list(manifest.get("pages") or [])
        if not accepted_pages:
            return False, "包内没有可验收的图件页，不能受理"
        missing = list(entry.get("missing_pages") or [])
        entry["验收页数"] = len(accepted_pages)
        entry["可外借页数"] = len(accepted_pages)
        entry["验收状态"] = "部分验收" if missing else "已验收"
        entry["status"] = entry["验收状态"]
        entry["验收时间"] = _now()
        entry["pending"] = bool(missing)
        if missing:
            message = (
                f"已验收 {len(accepted_pages)} 页，可办理这部分的证据页外借；"
                f"缺第{'、'.join(str(number) for number in missing)}页，补齐后才能办完整章外借"
            )
        else:
            message = f"交付包 {entry.get('包编号')} 已验收，共 {len(accepted_pages)} 页，可办理外借"
        return True, message

    def _lend(self, entry: dict[str, Any], action: str) -> tuple[dict[str, Any] | None, str, bool]:
        if not _accepted(entry):
            return None, f"交付包 {entry.get('包编号')} 尚未验收，不能办理外借", False
        manifest = _manifest_for(entry) or {}
        pages = list(manifest.get("pages") or [])
        accepted = int(entry.get("验收页数") or 0)
        if accepted <= 0 or not pages:
            return None, "验收范围内没有图件页，不能签出", False
        missing = list(entry.get("missing_pages") or [])
        expected = int(entry.get("应有页数") or len(pages))

        if action in ("整章外借", "签收外借"):
            if missing:
                # 未齐章节不能签出整章：记录待补页状态，但不签发签收编号。
                entry["外借状态"] = "待补页"
                entry["外借页数"] = 0
                entry["外借页码"] = ""
                return None, (
                    f"章节未齐：应有 {expected} 页，已验收 {accepted} 页，"
                    f"缺第{'、'.join(str(number) for number in missing)}页，"
                    "不能整章外借；可先办理已验收页的部分外借，补齐后再签整章"
                ), False
            entry["外借状态"] = "已签出"
            entry["外借页数"] = accepted
            entry["外借页码"] = _pages_label(pages)
            entry["签收编号"] = rules.next_code(store.rows(self.MODULE), "签收编号", "QS")
            entry["外借时间"] = _now()
            self._mark_drawings(entry, pages)
            return entry, (
                f"整章外借已签出：{entry.get('报告章节')} 第 {entry.get('章节版本')} 版，"
                f"{accepted} 页，签收编号 {entry['签收编号']}"
            ), True

        # 分页外借只看实际验收范围，不要求章节齐备。
        entry["外借状态"] = "部分签出" if missing else "已签出"
        entry["外借页数"] = accepted
        entry["外借页码"] = _pages_label(pages)
        entry["签收编号"] = rules.next_code(store.rows(self.MODULE), "签收编号", "QS")
        entry["外借时间"] = _now()
        self._mark_drawings(entry, pages)
        scope = (
            f"第{'、'.join(str(number) for number in missing)}页尚未验收，不在外借范围；"
            if missing else ""
        )
        return entry, (
            f"已按验收范围签出 {accepted} 页（{entry.get('外借页码')}），"
            f"{scope}签收编号 {entry['签收编号']}"
        ), True

    def _mark_drawings(self, entry: dict[str, Any], pages: list[dict[str, Any]]) -> None:
        """签出后把包号和签收号写到对应的绘图页，未验收页不标记。"""
        page_ids = {int(page.get("绘图记录id") or 0) for page in pages}
        for row in store.rows("drawing_archive"):
            if int(row.get("id") or 0) in page_ids:
                row["外借状态"] = "外借中"
                row["外借包编号"] = entry.get("包编号")
                row["外借签收编号"] = entry.get("签收编号")
                row["外借时间"] = entry.get("外借时间")

    # ---- 外借资格 -----------------------------------------------------
    def eligibility(self, package_or_chapter: dict[str, Any], *, chapter: dict[str, Any] | None = None) -> dict[str, Any]:
        manifest = _manifest_for(package_or_chapter)
        if manifest is None and chapter is not None:
            manifest, _ = rules.build_manifest(chapter, store.rows("drawing_archive"))
        manifest = manifest or {}
        pages = list(manifest.get("pages") or [])
        missing = list(manifest.get("missing_pages") or [])
        accepted = int(package_or_chapter.get("验收页数") or 0)
        complete = not missing
        accepted_ok = package_or_chapter.get("status") in ("已验收", "部分验收")
        whole = bool(accepted_ok and complete and accepted == len(pages) and accepted > 0)
        reason = ""
        if not accepted_ok:
            reason = "交付包尚未验收，不能办理外借"
        elif missing:
            reason = (
                f"缺第{'、'.join(str(number) for number in missing)}页，"
                "章节未齐，不能整章外借"
            )
        elif accepted <= 0:
            reason = "验收范围内没有可外借页"
        return {
            "包编号": package_or_chapter.get("包编号"),
            "包id": package_or_chapter.get("id"),
            "信封编号": package_or_chapter.get("信封编号"),
            "报告编号": package_or_chapter.get("报告编号") or rules.text(chapter and chapter.get("报告编号")),
            "报告章节": package_or_chapter.get("报告章节") or rules.text(chapter and chapter.get("报告章节")),
            "章节版本": package_or_chapter.get("章节版本") or manifest.get("章节版本"),
            "应有页数": int(package_or_chapter.get("应有页数") or manifest.get("应有页数") or 0),
            "实收页数": int(package_or_chapter.get("实收页数") or len(pages)),
            "已验收页数": accepted,
            "可外借页数": int(package_or_chapter.get("可外借页数") or 0),
            "缺少页码": list(missing),
            "缺少页数": len(missing),
            "整章可外借": whole,
            "可办理部分外借": bool(accepted_ok and accepted > 0),
            "原因": reason,
            "签收编号": package_or_chapter.get("签收编号") or "",
            "外借状态": package_or_chapter.get("外借状态") or "未申请",
        }

    def old_packages(self, report_number: str, chapter_name: str) -> list[dict[str, Any]]:
        return [
            {
                "包id": row.get("id"),
                "包编号": row.get("包编号"),
                "信封编号": row.get("信封编号"),
                "应有页数": row.get("应有页数"),
                "实收页数": row.get("实收页数"),
                "缺少页码": row.get("缺少页码"),
                "章节版本": row.get("章节版本"),
                "验收状态": row.get("验收状态"),
                "验收页数": row.get("验收页数"),
                "可外借页数": row.get("可外借页数"),
                "外借页数": row.get("外借页数"),
                "签收编号": row.get("签收编号"),
                "外借状态": row.get("外借状态"),
            }
            for row in store.rows(self.MODULE)
            if rules.text(row.get("报告编号")) == report_number
            and rules.text(row.get("报告章节")) == chapter_name
        ]


evidence_package_service = EvidencePackageService()
