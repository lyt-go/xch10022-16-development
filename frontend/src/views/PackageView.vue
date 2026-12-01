<template>
  <section class="page package-page" data-module="evidence_package">
    <header class="page-head">
      <div>
        <h2>图件交付包</h2>
        <p class="page-desc">
          校核员按章节领取图件证据包，归档员验收合格页并办理外借。包内图件只认章节已核版本和归档编号，
          重名页不能补缺；旧包、旧信封和已签收凭据只增不改。
        </p>
      </div>
    </header>

    <div class="stat-row">
      <article class="stat-card"><span class="stat-label">交付包总数</span><strong class="stat-value">{{ rows.length }}</strong></article>
      <article class="stat-card"><span class="stat-label">已验收交付包</span><strong class="stat-value">{{ statusCount('已验收') }}</strong></article>
      <article class="stat-card"><span class="stat-label">部分验收交付包</span><strong class="stat-value">{{ statusCount('部分验收') }}</strong></article>
      <article class="stat-card"><span class="stat-label">已签出外借</span><strong class="stat-value">{{ signedCount }}</strong></article>
    </div>

    <p v-if="errorMessage" class="error-text" role="alert">{{ errorMessage }}</p>
    <p v-if="notice" class="notice-text" role="status" data-testid="notice">{{ notice }}</p>

    <form class="filter-bar" @submit.prevent="reload">
      <label class="filter-item">
        <span>按报告编号检索</span>
        <input v-model="keyword" data-testid="filter-报告编号" placeholder="如 FIEL-0101" />
      </label>
      <button class="btn" data-testid="query" type="submit">查询</button>
      <button class="btn ghost" data-testid="reset" type="button" @click="resetFilters">重置条件</button>
    </form>

    <div class="package-columns">
      <div class="package-panel">
        <h3>章节打包</h3>
        <table class="data-table compact-table">
          <thead>
            <tr><th>报告章节</th><th>报告编号</th><th>版本</th><th>状态</th><th>打包</th></tr>
          </thead>
          <tbody>
            <tr v-for="chapter in chapters" :key="chapter.id" :data-testid="`chapter-${chapter.编号}`">
              <td>{{ chapter.名称 }}</td>
              <td>{{ chapter.编号 }}</td>
              <td>{{ chapter.版本 }}</td>
              <td>{{ chapter.status }}</td>
              <td class="row-actions">
                <button
                  class="link"
                  type="button"
                  :data-testid="`preview-${chapter.编号}`"
                  @click="preview(chapter)"
                >预览图件</button>
                <button
                  class="link"
                  type="button"
                  :data-testid="`claim-${chapter.编号}`"
                  @click="claim(chapter)"
                >领取交付包</button>
              </td>
            </tr>
            <tr v-if="!chapters.length">
              <td colspan="5" class="empty-state">暂无报告章节</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="package-panel">
        <h3>外借核对</h3>
        <label class="filter-item compare-field">
          <span>选择报告档案</span>
          <select v-model.number="compareChapterId" data-testid="compare-chapter" @change="compare">
            <option :value="0">请选择章节</option>
            <option v-for="chapter in chapters" :key="chapter.id" :value="chapter.id">
              {{ chapter.名称 }}（{{ chapter.编号 }}）
            </option>
          </select>
        </label>
        <p v-if="compareError" class="error-text">{{ compareError }}</p>
        <div v-if="compareResult" class="compare-card" data-testid="compare-result">
          <p class="compare-head">{{ compareResult.报告章节 }} · {{ compareResult.报告编号 }}</p>
          <dl class="compare-grid">
            <div><dt>最新包</dt><dd>{{ compareResult.latest?.包编号 ?? '—' }}</dd></div>
            <div><dt>信封编号</dt><dd>{{ compareResult.latest?.信封编号 ?? '—' }}</dd></div>
            <div><dt>章节版本</dt><dd>{{ compareResult.eligibility.章节版本 ?? '—' }}</dd></div>
            <div><dt>应有 / 实收页数</dt><dd>{{ compareResult.eligibility.应有页数 }} / {{ compareResult.eligibility.实收页数 }}</dd></div>
            <div><dt>已验收 / 可外借页数</dt><dd>{{ compareResult.eligibility.已验收页数 }} / {{ compareResult.eligibility.可外借页数 }}</dd></div>
            <div><dt>缺少页码</dt><dd data-testid="missing-pages">{{ missingText(compareResult.eligibility.缺少页码) }}</dd></div>
            <div><dt>整章可外借</dt><dd data-testid="whole-ok">{{ compareResult.eligibility.整章可外借 ? '可以' : '不可以' }}</dd></div>
            <div><dt>可办理部分外借</dt><dd>{{ compareResult.eligibility.可办理部分外借 ? '可以' : '不可以' }}</dd></div>
            <div><dt>签收编号</dt><dd data-testid="sign-no">{{ compareResult.eligibility.签收编号 || '—' }}</dd></div>
            <div class="wide"><dt>结论</dt><dd data-testid="verdict">{{ compareResult.eligibility.原因 || '图件齐备，可按验收范围办理外借' }}</dd></div>
          </dl>
          <h4>旧包与旧信封</h4>
          <table class="data-table compact-table">
            <thead>
              <tr><th>包编号</th><th>信封编号</th><th>版本</th><th>验收</th><th>页数</th><th>签收编号</th></tr>
            </thead>
            <tbody>
              <tr v-for="pkg in compareResult.old_packages" :key="pkg.包编号">
                <td>{{ pkg.包编号 }}</td>
                <td>{{ pkg.信封编号 }}</td>
                <td>{{ pkg.章节版本 }}</td>
                <td>{{ pkg.验收状态 }}</td>
                <td>{{ pkg.验收页数 }}/{{ pkg.应有页数 }}</td>
                <td>{{ pkg.签收编号 || '—' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <section v-if="previewResult" class="preview-card" data-testid="preview-result">
      <header class="preview-head">
        <h3>{{ previewResult.报告章节 }} · {{ previewResult.报告编号 }}（{{ previewResult.章节版本 }}）</h3>
        <button class="btn ghost" type="button" @click="previewResult = null">收起</button>
      </header>
      <p v-if="!previewResult.ok" class="error-text">{{ previewResult.message }}</p>
      <template v-else>
        <p class="preview-summary">
          应有 {{ previewResult.应有页数 }} 页，实收 {{ previewResult.实收页数 }} 页；
          缺少页码：<span data-testid="preview-missing">{{ missingText(previewResult.missing_pages) }}</span>
        </p>
        <table class="data-table">
          <thead>
            <tr><th>页码</th><th>归档编号</th><th>图件版本</th><th>绘图比例</th><th>绘图对象</th><th>文件名</th></tr>
          </thead>
          <tbody>
            <tr v-for="page in previewResult.pages" :key="page.归档编号">
              <td>{{ page.页码 }}</td>
              <td>{{ page.归档编号 }}</td>
              <td>{{ page.图件版本 }}</td>
              <td>{{ page.绘图比例 }}</td>
              <td>{{ page.绘图对象 }}</td>
              <td>{{ page.文件名 }}</td>
            </tr>
          </tbody>
        </table>
        <p v-if="previewResult.rejected.length" class="rejected-note">
          已排除 {{ previewResult.rejected.length }} 条图件：{{ rejectedText(previewResult.rejected) }}
        </p>
        <p class="signature-note">清单签名 {{ previewResult.签名.slice(0, 16) }}…</p>
      </template>
    </section>

    <div class="table-scroll"><table class="data-table">
      <thead>
        <tr>
          <th>包编号</th><th>信封编号</th><th>报告章节</th><th>章节版本</th>
          <th>应有/实收</th><th>缺少页码</th><th>验收状态</th><th>验收页数</th>
          <th>外借状态</th><th>外借页数</th><th>签收编号</th><th>可执行动作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="String(row.id)" :data-testid="`package-${row.包编号}`" :data-status="String(row.status)">
          <td>{{ row.包编号 }}</td>
          <td>{{ row.信封编号 }}</td>
          <td>{{ row.报告章节 }}</td>
          <td>{{ row.章节版本 }}</td>
          <td>{{ row.实收页数 }}/{{ row.应有页数 }}</td>
          <td>{{ row.缺少页码 || '—' }}</td>
          <td>{{ row.验收状态 }}</td>
          <td>{{ row.验收页数 }}</td>
          <td>{{ row.外借状态 }}</td>
          <td>{{ row.外借页数 }}</td>
          <td>{{ row.签收编号 || '—' }}</td>
          <td class="row-actions">
            <button
              v-for="action in packageActions"
              :key="action"
              class="link"
              type="button"
              :data-testid="`action-${row.包编号}-${action}`"
              @click="runAction(action, row)"
            >{{ action }}</button>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td colspan="12" class="empty-state">暂无交付包，先在章节打包里领取</td>
        </tr>
      </tbody>
    </table></div>

    <footer class="page-foot">
      <span>共 {{ total }} 个图件交付包</span>
      <span>旧包与已验收信封只增不改</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import {
  claimPackage,
  listEntries,
  loadChapterEligibility,
  previewPackage,
  runPackageAction,
} from '@/api/backend-service'
import type {
  ChapterEligibility,
  EntryRow,
  PackageRow,
  PreviewResult,
  RejectedPage,
} from '@/data/types'

type ChapterItem = { id: number; 编号: string; 名称: string; 版本: string; status: string }

const rows = ref<PackageRow[]>([])
const chapters = ref<ChapterItem[]>([])
const total = ref(0)
const keyword = ref('')
const errorMessage = ref('')
const notice = ref('')
const previewResult = ref<(PreviewResult & { 章节版本?: string }) | null>(null)
const compareChapterId = ref(0)
const compareResult = ref<ChapterEligibility | null>(null)
const compareError = ref('')
const packageActions = ['验收证据包', '整章外借', '分页外借', '签收外借']

const statusCount = (status: string) => rows.value.filter((row) => row.status === status).length
const signedCount = computed(() => rows.value.filter((row) => row.签收编号).length)
const missingText = (pages: number[] | undefined) =>
  pages && pages.length ? `第 ${pages.join('、')} 页` : '无'

function rejectedText(rejected: RejectedPage[]) {
  const first = rejected.slice(0, 3).map((item) => `#${item.绘图记录id} ${item.原因}`)
  return rejected.length > 3 ? `${first.join('；')}；等` : first.join('；')
}

async function reload() {
  errorMessage.value = ''
  try {
    const filters: Record<string, string> = {}
    if (keyword.value.trim()) filters.报告编号 = keyword.value.trim()
    const payload = await listEntries('evidence_package', filters)
    rows.value = payload.items as PackageRow[]
    total.value = payload.total
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '交付包读取失败'
  }
}

async function loadChapters() {
  try {
    const payload = await listEntries('field_report')
    chapters.value = payload.items.map((row: EntryRow) => ({
      id: Number(row.id),
      编号: String(row.报告编号 ?? ''),
      名称: String(row.报告章节 ?? ''),
      版本: String(row.章节版本 ?? 'V1'),
      status: String(row.status ?? ''),
    }))
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '报告章节读取失败'
  }
}

function resetFilters() {
  keyword.value = ''
  void reload()
}

async function preview(chapter: ChapterItem) {
  errorMessage.value = ''
  notice.value = ''
  try {
    previewResult.value = await previewPackage(chapter.id)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '预览失败'
  }
}

async function claim(chapter: ChapterItem) {
  errorMessage.value = ''
  notice.value = ''
  try {
    const result = await claimPackage(chapter.id, '归档员')
    if (!result.ok) throw new Error(result.message)
    notice.value = `${chapter.名称}：${result.message}`
    await reload()
    await compare()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '领取失败'
  }
}

async function runAction(action: string, row: PackageRow) {
  errorMessage.value = ''
  notice.value = ''
  try {
    const result = await runPackageAction(Number(row.id), action)
    notice.value = result.message
    if (!result.ok) errorMessage.value = result.message
    await reload()
    await compare()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '操作失败'
  }
}

async function compare() {
  compareError.value = ''
  compareResult.value = null
  if (!compareChapterId.value) return
  try {
    compareResult.value = await loadChapterEligibility(compareChapterId.value)
  } catch (error) {
    compareError.value = error instanceof Error ? error.message : '外借资格读取失败'
  }
}

onMounted(async () => {
  await Promise.all([reload(), loadChapters()])
})
</script>
