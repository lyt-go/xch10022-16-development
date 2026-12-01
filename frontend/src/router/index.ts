import { createRouter, createWebHistory } from 'vue-router'

import Overview from '@/views/Overview.vue'
import PackageView from '@/views/PackageView.vue'
import WorkbenchView from '@/views/WorkbenchView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'overview', component: Overview },
    { path: '/evidence_package', name: 'evidence-package', component: PackageView },
    { path: '/:moduleKey', name: 'module', component: WorkbenchView, props: true },
  ],
})

export default router
