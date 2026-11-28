<script setup>
import { onMounted, ref, shallowRef, watch } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'
import { useSeoAdmin } from '~/composables/useSeoAdmin'

const { formatDateTime } = useSeoAdmin()

const loading = shallowRef(false)
const errorMessage = shallowRef('')
const scans = ref([])
const totalCount = shallowRef(0)
const page = shallowRef(1)

async function loadScans() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.scans.list({ page: page.value })
    scans.value = data.results ?? data ?? []
    totalCount.value = data.count ?? scans.value.length
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل سجل الفحوصات.'
  } finally {
    loading.value = false
  }
}

function statusColor(st) {
  return { completed: 'success', running: 'info', queued: 'primary', partial: 'warning', failed: 'error', skipped: 'grey' }[st] || 'grey'
}

watch(page, loadScans)
onMounted(loadScans)
</script>

<template>
  <div>
    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>
    <v-card rounded="lg" elevation="0" class="border">
      <div class="pa-4 border-b d-flex justify-space-between align-center">
        <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">سجل عمليات الفحص (Scan History)</h2>
        <v-btn variant="outlined" size="small" color="#4A1942" prepend-icon="mdi-refresh" :loading="loading" @click="loadScans">تحديث</v-btn>
      </div>
      <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" />
      <v-table density="comfortable">
        <thead>
          <tr>
            <th>#</th>
            <th>السبب / المشغّل</th>
            <th>النطاق</th>
            <th>الحالة</th>
            <th>الصفحات</th>
            <th>المشكلات (حرج/عالي)</th>
            <th>النتيجة</th>
            <th>وقت التنفيذ</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && !scans.length">
            <td colspan="8" class="text-center text-grey py-8">لم تُنفذ عمليات فحص بعد.</td>
          </tr>
          <tr v-for="scan in scans" :key="scan.id">
            <td class="font-weight-bold">#{{ scan.id }}</td>
            <td class="text-caption">{{ scan.trigger_type }} · {{ scan.triggered_by_username || 'System' }}</td>
            <td class="text-caption">{{ scan.target_scope }} <span v-if="scan.target_url" dir="ltr">({{ scan.target_url }})</span></td>
            <td><v-chip size="x-small" :color="statusColor(scan.status)" variant="tonal">{{ scan.status }}</v-chip></td>
            <td class="text-caption tabular-nums">{{ scan.pages_scanned }} ({{ scan.pages_indexable }} قابل للفهرسة)</td>
            <td class="text-caption tabular-nums">
              {{ scan.issues_found }} (<span class="text-error">{{ scan.critical_count }}</span> / <span class="text-warning">{{ scan.high_count }}</span>)
            </td>
            <td><v-chip size="x-small" :color="scan.score >= 85 ? 'success' : 'warning'" variant="flat">{{ scan.score }}/100</v-chip></td>
            <td class="text-caption text-grey">{{ formatDateTime(scan.started_at) }}</td>
          </tr>
        </tbody>
      </v-table>
      <v-pagination v-if="totalCount > 24" v-model="page" :length="Math.ceil(totalCount / 24)" density="comfortable" class="py-3" />
    </v-card>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
