<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-6">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">مرحباً بك في لوحة تحكم رَوْنَق</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          إدارة منتجات الجمال والأزياء وعروض المتاجر الشريكة وروابط الإحالة
        </p>
      </div>

      <v-btn
        variant="outlined"
        color="#4A1942"
        prepend-icon="mdi-refresh"
        :loading="loading"
        @click="loadOverview"
      >
        تحديث البيانات
      </v-btn>
    </div>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-5">
      {{ errorMessage }}
    </v-alert>

    <!-- KPI Cards -->
    <v-row class="mb-6">
      <v-col cols="12" sm="6" lg="3" v-for="card in kpiCards" :key="card.title">
        <v-card rounded="lg" elevation="0" class="pa-4 border h-100">
          <div class="d-flex justify-space-between align-start">
            <div>
              <div class="text-caption text-grey-darken-1 font-weight-bold mb-1">{{ card.title }}</div>
              <div class="text-h4 font-weight-black text-navy">
                <v-skeleton-loader v-if="loading" type="text" width="60" />
                <span v-else>{{ card.value }}</span>
              </div>
              <div class="text-caption text-grey mt-1">{{ card.subtitle }}</div>
            </div>
            <v-avatar :color="card.bg" size="44" rounded="lg">
              <v-icon :color="card.color" size="24">{{ card.icon }}</v-icon>
            </v-avatar>
          </div>
        </v-card>
      </v-col>
    </v-row>

    <!-- Affiliate-only quick actions -->
    <v-row class="mb-6">
      <v-col cols="12">
        <v-card rounded="lg" elevation="0" class="pa-5 border d-flex flex-wrap align-center justify-space-between ga-4">
          <div>
            <h2 class="text-subtitle-1 font-weight-black text-navy mb-1">منصة رَوْنَق تعمل بنظام التسويق بالعمولة بالكامل</h2>
            <p class="text-body-2 text-grey-darken-1 mb-0">تتم مقارنة عروض المتاجر الشريكة مع روابط إحالة موثقة، وينتقل الزائر مباشرة لمتجر الشريك لإتمام الشراء.</p>
          </div>
          <div class="d-flex flex-wrap ga-2">
            <v-btn color="#4A1942" variant="flat" to="/dashboard/catalog?quick=1" prepend-icon="mdi-plus-circle-outline">
              إضافة منتج أفلييت سريع
            </v-btn>
            <v-btn color="#8B4A6B" variant="outlined" to="/dashboard/affiliate?tab=feeds" prepend-icon="mdi-file-import-outline">
              استيراد ملف أو رابط تغذية
            </v-btn>
          </div>
        </v-card>
      </v-col>
    </v-row>

    <!-- Recent Audit Logs -->
    <v-card rounded="lg" elevation="0" class="border">
      <div class="d-flex justify-space-between align-center pa-4 border-b">
        <div>
          <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">آخر العمليات الإدارية</h2>
          <div class="text-caption text-grey-darken-1">أحدث 5 حركات مسجلة في سجل التدقيق</div>
        </div>
        <v-btn variant="text" color="#8B4A6B" to="/dashboard/audit-logs" class="font-weight-bold">
          عرض الكل
        </v-btn>
      </div>

      <v-table density="comfortable">
        <thead>
          <tr>
            <th class="text-start">الموظف</th>
            <th class="text-start">الإجراء</th>
            <th class="text-start">المورد</th>
            <th class="text-start">التوقيت</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && recentLogs.length === 0">
            <td colspan="4" class="text-center text-grey py-6">لا توجد عمليات مسجلة بعد</td>
          </tr>
          <tr v-for="log in recentLogs" :key="log.id">
            <td class="font-weight-bold">{{ log.username || 'System' }}</td>
            <td>
              <v-chip size="x-small" color="primary" variant="tonal">{{ log.action }}</v-chip>
            </td>
            <td class="text-caption text-grey-darken-1">{{ log.resource_type }} #{{ log.resource_id }}</td>
            <td class="text-caption text-grey">{{ formatDate(log.created_at) }}</td>
          </tr>
        </tbody>
      </v-table>
    </v-card>
  </div>
</template>

<script setup>
definePageMeta({ layout: 'admin', middleware: 'admin-auth', adminTitle: 'النظرة العامة' })
useSeoMeta({ title: 'لوحة التحكم — رَوْنَق', robots: 'noindex, nofollow' })
import { computed, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useAdminDashboardStore } from '~/stores/adminDashboard'

const dashboardStore = useAdminDashboardStore()
const {
  loading,
  error: errorMessage,
  overview: stats,
  auditLogs,
} = storeToRefs(dashboardStore)

const recentLogs = computed(() => auditLogs.value.slice(0, 5))

const kpiCards = computed(() => [
  {
    title: 'منتجات الأفلييت',
    value: stats.value.products?.active ?? 0,
    subtitle: `${stats.value.products?.with_offers ?? 0} منتجاً بعروض فعالة من أصل ${stats.value.products?.total ?? 0}`,
    icon: 'mdi-package-variant-closed',
    color: '#4A1942',
    bg: '#FDF0F8',
  },
  {
    title: 'عروض المتاجر الشريكة',
    value: stats.value.affiliate?.offers_active ?? 0,
    subtitle: `${stats.value.affiliate?.stores_active ?? 0} متجراً شريكاً مفعلاً`,
    icon: 'mdi-tag-multiple-outline',
    color: '#8B4A6B',
    bg: '#F9EEF5',
  },
  {
    title: 'نقرات الإحالة',
    value: stats.value.affiliate?.total_clicks ?? 0,
    subtitle: `${stats.value.affiliate?.today_clicks ?? 0} نقرة مسجلة اليوم`,
    icon: 'mdi-cursor-default-click-outline',
    color: '#2E7D32',
    bg: '#f1fdf4',
  },
  {
    title: 'الأقسام النشطة',
    value: stats.value.categories?.total ?? 0,
    subtitle: 'تصنيفات المتجر المعروضة',
    icon: 'mdi-shape-outline',
    color: '#B45309',
    bg: '#FDF8F0',
  },
])

function formatDate(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('ar-SA')
}

function loadOverview() {
  return dashboardStore.fetchOverview()
}

onMounted(loadOverview)
</script>

<style scoped>
.text-navy {
  color: var(--midad-primary, #4A1942);
}
</style>
