<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-6">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">مرحباً بك في لوحة تحكم مِداد</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          ملخص فوري لحالة المتجر، المخزون، والطلبات
        </p>
      </div>

      <v-btn
        variant="outlined"
        color="#0D2240"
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

    <!-- Analytics Row: Sales Summary & Top Products -->
    <v-row class="mb-6">
      <v-col cols="12" md="5">
        <v-card rounded="lg" elevation="0" class="pa-4 border h-100">
          <h2 class="text-subtitle-1 font-weight-black text-navy mb-3">ملخص المبيعات وحالات الطلبات</h2>
          <div class="d-flex justify-space-between align-center pa-3 bg-grey-lighten-4 rounded mb-4">
            <div>
              <div class="text-caption text-grey-darken-1">إجمالي الإيرادات (الطلبات السارية)</div>
              <div class="text-h5 font-weight-black text-navy">{{ analytics.total_revenue }}</div>
            </div>
            <div class="text-end">
              <div class="text-caption text-grey-darken-1">متوسط قيمة الطلب</div>
              <div class="text-subtitle-1 font-weight-bold text-cyan-darken-2">{{ analytics.avg_order_value }}</div>
            </div>
          </div>

          <div v-for="st in analytics.status_breakdown" :key="st.status" class="mb-3">
            <div class="d-flex justify-space-between text-caption font-weight-bold mb-1">
              <span>{{ st.status }}</span>
              <span>{{ st.count }}</span>
            </div>
            <v-progress-linear
              :model-value="stats.orders.total ? (st.count / stats.orders.total) * 100 : 0"
              color="#0096C7"
              height="6"
              rounded
            />
          </div>
          <div v-if="!loading && analytics.status_breakdown.length === 0" class="text-caption text-grey text-center py-4">
            لا توجد بيانات طلبات بعد
          </div>
        </v-card>
      </v-col>

      <v-col cols="12" md="7">
        <v-card rounded="lg" elevation="0" class="border h-100">
          <div class="pa-4 border-b">
            <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">أكثر المنتجات مبيعاً</h2>
          </div>
          <v-table density="comfortable">
            <thead>
              <tr>
                <th class="text-right">المنتج</th>
                <th class="text-right">الكمية المباعة</th>
                <th class="text-right">الإيراد</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="!loading && analytics.top_products.length === 0">
                <td colspan="3" class="text-center text-grey py-6">لا توجد مبيعات مسجلة بعد</td>
              </tr>
              <tr v-for="tp in analytics.top_products" :key="tp.product_name">
                <td class="font-weight-bold text-navy text-body-2">{{ tp.product_name }}</td>
                <td>{{ tp.qty }}</td>
                <td class="font-weight-bold">{{ tp.revenue }}</td>
              </tr>
            </tbody>
          </v-table>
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
        <v-btn variant="text" color="#0096C7" to="/dashboard/audit-logs" class="font-weight-bold">
          عرض الكل
        </v-btn>
      </div>

      <v-table density="comfortable">
        <thead>
          <tr>
            <th class="text-right">الموظف</th>
            <th class="text-right">الإجراء</th>
            <th class="text-right">المورد</th>
            <th class="text-right">التوقيت</th>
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
import { computed, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useAdminDashboardStore } from '@/stores/adminDashboard'

const dashboardStore = useAdminDashboardStore()
const {
  loading,
  error: errorMessage,
  overview: stats,
  analytics,
  auditLogs,
} = storeToRefs(dashboardStore)

const recentLogs = computed(() => auditLogs.value.slice(0, 5))

const kpiCards = computed(() => [
  {
    title: 'إجمالي المنتجات',
    value: stats.value.products.total,
    subtitle: `${stats.value.products.active} نشط · ${stats.value.products.low_stock} مخزون منخفض`,
    icon: 'mdi-package-variant-closed',
    color: '#0096C7',
    bg: '#e0f2fe',
  },
  {
    title: 'الأقسام النشطة',
    value: stats.value.categories.total,
    subtitle: 'تصنيفات المتجر المعروضة',
    icon: 'mdi-shape-outline',
    color: '#0D2240',
    bg: '#e2e8f0',
  },
  {
    title: 'الطلبات',
    value: stats.value.orders.total,
    subtitle: `${stats.value.orders.new} طلب جديد بانتظار التأكيد`,
    icon: 'mdi-cart-check',
    color: '#059669',
    bg: '#d1fae5',
  },
  {
    title: 'العملاء المسجلون',
    value: stats.value.customers.total,
    subtitle: 'إجمالي حسابات العملاء',
    icon: 'mdi-account-group-outline',
    color: '#d97706',
    bg: '#fef3c7',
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
  color: #0D2240;
}
</style>

