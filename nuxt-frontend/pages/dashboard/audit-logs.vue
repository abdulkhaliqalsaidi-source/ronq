<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-5">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">سجل التدقيق والعمليات</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          توثيق كافة الإجراءات الإدارية داخل المتجر
        </p>
      </div>

      <v-btn
        variant="outlined"
        color="#0D2240"
        prepend-icon="mdi-refresh"
        :loading="loading"
        @click="loadLogs"
      >
        تحديث
      </v-btn>
    </div>

    <v-card rounded="lg" elevation="0" class="border">
      <v-table density="comfortable">
        <thead>
          <tr>
            <th class="text-start">#</th>
            <th class="text-start">الموظف</th>
            <th class="text-start">الإجراء</th>
            <th class="text-start">نوع السجل</th>
            <th class="text-start">معرف السجل</th>
            <th class="text-start">IP</th>
            <th class="text-start">التوقيت</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && logs.length === 0">
            <td colspan="7" class="text-center text-grey py-8">لا توجد سجلات مطابقة</td>
          </tr>
          <tr v-for="item in logs" :key="item.id">
            <td class="text-caption text-grey">{{ item.id }}</td>
            <td class="font-weight-bold">{{ item.username || 'System' }}</td>
            <td>
              <v-chip size="x-small" color="primary" variant="tonal">{{ item.action }}</v-chip>
            </td>
            <td>{{ item.resource_type }}</td>
            <td class="text-caption">{{ item.resource_id }}</td>
            <td class="text-caption text-grey">{{ item.ip_address || '—' }}</td>
            <td class="text-caption text-grey">{{ formatDate(item.created_at) }}</td>
          </tr>
        </tbody>
      </v-table>
    </v-card>
  </div>
</template>

<script setup>
definePageMeta({ layout: 'admin', middleware: 'admin-auth', adminTitle: 'سجل التدقيق والعمليات' })
useSeoMeta({ title: 'سجل التدقيق — رَوْنَق', robots: 'noindex, nofollow' })
import { onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useAdminDashboardStore } from '~/stores/adminDashboard'

const dashboardStore = useAdminDashboardStore()
const { loading, auditLogs: logs } = storeToRefs(dashboardStore)

function formatDate(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('ar-SA')
}

function loadLogs() {
  return dashboardStore.fetchAuditLogs()
}

onMounted(loadLogs)
</script>

<style scoped>
.text-navy {
  color: #0D2240;
}
</style>

