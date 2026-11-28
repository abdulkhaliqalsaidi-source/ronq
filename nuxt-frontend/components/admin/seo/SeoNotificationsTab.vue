<script setup>
import { onMounted, ref, shallowRef, watch } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'
import { useSeoAdmin } from '~/composables/useSeoAdmin'

const { refreshNotificationBadge, severityColor, severityLabel, formatDateTime } = useSeoAdmin()

const loading = shallowRef(false)
const errorMessage = shallowRef('')
const items = ref([])
const totalCount = shallowRef(0)
const page = shallowRef(1)

const unreadOnly = shallowRef(false)
const severityFilter = shallowRef('')
const pageTypeFilter = shallowRef('')
const statusFilter = shallowRef('')
const searchQuery = shallowRef('')

async function loadNotifications() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.notifications.list({
      page: page.value,
      unread: unreadOnly.value ? 1 : undefined,
      severity: severityFilter.value || undefined,
      page_type: pageTypeFilter.value || undefined,
      status: statusFilter.value || undefined,
      search: searchQuery.value || undefined,
    })
    items.value = data.results ?? data ?? []
    totalCount.value = data.count ?? items.value.length
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل الإشعارات.'
  } finally {
    loading.value = false
  }
}

async function markRead(item) {
  if (item.is_read) return
  await seoAdminApi.notifications.markRead(item.id)
  item.is_read = true
  await refreshNotificationBadge()
}

async function markAllRead() {
  await seoAdminApi.notifications.markAllRead()
  items.value.forEach((x) => { x.is_read = true })
  await refreshNotificationBadge()
}

watch([page, unreadOnly, severityFilter, pageTypeFilter, statusFilter], loadNotifications)
onMounted(loadNotifications)
</script>

<template>
  <div>
    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>
    <v-card rounded="lg" elevation="0" class="border">
      <div class="pa-4 border-b d-flex flex-wrap justify-space-between align-center ga-3">
        <div class="d-flex flex-wrap align-center ga-2">
          <v-text-field
            v-model="searchQuery"
            placeholder="بحث في الإشعارات..."
            prepend-inner-icon="mdi-magnify"
            density="compact"
            variant="outlined"
            hide-details
            style="min-width: 200px;"
            @keyup.enter="page = 1; loadNotifications()"
          />
          <v-select
            v-model="severityFilter"
            :items="[{ title: 'كل الخطورة', value: '' }, { title: 'حرج', value: 'critical' }, { title: 'عالي', value: 'high' }, { title: 'متوسط', value: 'medium' }, { title: 'منخفض', value: 'low' }]"
            density="compact"
            variant="outlined"
            hide-details
            style="max-width: 140px;"
          />
          <v-select
            v-model="pageTypeFilter"
            :items="[{ title: 'كل الصفحات', value: '' }, { title: 'منتج', value: 'product' }, { title: 'تصنيف', value: 'category' }, { title: 'مقال', value: 'article' }, { title: 'الرئيسية', value: 'home' }]"
            density="compact"
            variant="outlined"
            hide-details
            style="max-width: 140px;"
          />
          <v-select
            v-model="statusFilter"
            :items="[{ title: 'كل الحالات', value: '' }, { title: 'جديد', value: 'new' }, { title: 'تم الحل', value: 'resolved' }, { title: 'مكتمل', value: 'completed' }]"
            density="compact"
            variant="outlined"
            hide-details
            style="max-width: 140px;"
          />
          <v-switch v-model="unreadOnly" label="غير المقروءة فقط" color="#4A1942" hide-details />
        </div>
        <v-btn variant="tonal" color="#4A1942" size="small" prepend-icon="mdi-check-all" @click="markAllRead">
          تحديد الكل كمقروء
        </v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" />

      <div v-if="!loading && !items.length" class="text-center text-grey py-10">
        لا توجد إشعارات مطابقة.
      </div>

      <v-list v-else lines="two" class="py-0">
        <template v-for="(item, idx) in items" :key="item.id">
          <v-list-item :class="{ 'bg-grey-lighten-5': !item.is_read }" class="py-3">
            <template #prepend>
              <v-chip size="x-small" :color="severityColor(item.severity)" variant="flat" class="me-3">
                {{ severityLabel(item.severity) }}
              </v-chip>
            </template>
            <v-list-item-title class="font-weight-bold text-navy">
              {{ item.title }}
              <v-chip v-if="!item.is_read" size="x-small" color="#9E1F63" variant="tonal" class="ms-2">جديد</v-chip>
            </v-list-item-title>
            <v-list-item-subtitle class="text-body-2 text-grey-darken-2">{{ item.message }}</v-list-item-subtitle>
            <template #append>
              <div class="d-flex flex-column align-end ga-1">
                <span class="text-caption text-grey">{{ formatDateTime(item.created_at) }}</span>
                <v-btn v-if="!item.is_read" size="x-small" variant="text" color="#4A1942" @click="markRead(item)">تعليم كمقروء</v-btn>
              </div>
            </template>
          </v-list-item>
          <v-divider v-if="idx < items.length - 1" />
        </template>
      </v-list>
      <v-pagination v-if="totalCount > 24" v-model="page" :length="Math.ceil(totalCount / 24)" density="comfortable" class="py-3" />
    </v-card>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
