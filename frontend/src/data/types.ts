/** 工作台的记录、分页结果与操作回执。 */

export type EntryRow = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  [field: string]: string | number | boolean
}

export type ModuleMeta = {
  key: string
  name: string
  entity: string
  desc: string
  fields: string[]
  statuses: string[]
  actions: string[]
  actionTargets: Record<string, string>
  hold?: { action: string; source: string; match_field: string; source_status: string; message: string } | null
  metrics: string[]
}

export type PageResult = {
  items: EntryRow[]
  total: number
  page: number
  size: number
}

export type ActionResult = {
  ok: boolean
  message: string
}

export type OverviewResult = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}

export type ManifestPage = {
  绘图记录id: number
  页码: number
  归档编号: string
  图件版本: string
  绘图比例: string
  绘图对象: string
  文件名: string
  绘图编号: string
  上传状态: string
  [key: string]: string | number
}

export type RejectedPage = {
  绘图记录id: number
  原因: string
  归档编号: string
  页码: number | null
}

export type PackageManifest = {
  报告编号: string
  报告章节: string
  章节版本: string
  应有页数: number
  实收页数: number
  pages: ManifestPage[]
  missing_pages: number[]
  rejected: RejectedPage[]
  签名: string
}

export type PreviewResult = PackageManifest & {
  ok: boolean
  message: string
  chapter_id?: number
}

export type PackageRow = EntryRow & {
  包编号: string
  信封编号: string
  报告编号: string
  报告章节: string
  章节版本: string
  应有页数: number
  实收页数: number
  缺少页码: string
  验收状态: string
  验收页数: number
  可外借页数: number
  外借状态: string
  外借页数: number
  外借页码: string
  签收编号: string
  manifest: PackageManifest | null
  missing_pages: number[]
  rejected: RejectedPage[]
}

export type Eligibility = {
  包编号: string | null
  包id: number | null
  信封编号: string | null
  报告编号: string | null
  报告章节: string | null
  章节版本: string | null
  应有页数: number
  实收页数: number
  已验收页数: number
  可外借页数: number
  缺少页码: number[]
  缺少页数: number
  整章可外借: boolean
  可办理部分外借: boolean
  原因: string
  签收编号: string
  外借状态: string
}

export type OldPackage = {
  包id: number
  包编号: string
  信封编号: string
  应有页数: number
  实收页数: number
  缺少页码: string
  章节版本: string
  验收状态: string
  验收页数: number
  可外借页数: number
  外借页数: number
  签收编号: string
  外借状态: string
}

export type ChapterEligibility = {
  ok: boolean
  报告档案id: number
  报告编号: string
  报告章节: string
  old_packages: OldPackage[]
  latest: OldPackage | null
  eligibility: Eligibility
}
