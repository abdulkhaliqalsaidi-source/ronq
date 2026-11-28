<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-5">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">التقييمات والنشرة البريدية</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          اعتماد تقييمات المنتجات وإدارة قائمة المشتركين في النشرة البريدية للمتجر
        </p>
      </div>
    </div>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <v-tabs v-model="activeTab" color="#8B4A6B" class="border-b">
        <v-tab value="reviews">تقييمات المنتجات</v-tab>
        <v-tab value="subscribers">النشرة البريدية</v-tab>
      </v-tabs>

      <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" />

      <!-- Reviews -->
      <v-table v-if="activeTab === 'reviews'" density="comfortable">
        <thead>
          <tr>
            <th class="text-start">المنتج</th>
            <th class="text-start">المقيّم</th>
            <th class="text-start">التقييم</th>
            <th class="text-start">التعليق</th>
            <th class="text-start">الحالة</th>
            <th class="text-start">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && reviews.length === 0">
            <td colspan="6" class="text-center text-grey py-8">لا توجد تقييمات</td>
          </tr>
          <tr v-for="r in reviews" :key="r.id">
            <td class="font-weight-bold text-navy text-caption">{{ r.product_name }}</td>
            <td class="text-caption">{{ r.reviewer_name }}</td>
            <td>
              <v-chip size="x-small" color="amber-darken-2" variant="tonal">{{ r.rating }} / 5</v-chip>
            </td>
            <td class="text-caption" style="max-width: 280px;">{{ r.comment }}</td>
            <td>
              <v-chip size="x-small" :color="r.is_approved ? 'success' : 'warning'" variant="tonal">
                {{ r.is_approved ? 'معتمد' : 'مخفي' }}
              </v-chip>
            </td>
            <td>
              <div class="d-flex align-center ga-1">
                <v-btn
                  size="x-small"
                  variant="tonal"
                  :color="r.is_approved ? 'warning' : 'success'"
                  @click="toggleReviewApproval(r)"
                >
                  {{ r.is_approved ? 'إخفاء' : 'اعتماد' }}
                </v-btn>
                <v-btn icon="mdi-delete-outline" size="small" variant="text" color="error" @click="deleteItem('reviews', r.id)" />
              </div>
            </td>
          </tr>
        </tbody>
      </v-table>

      <!-- Newsletter Subscribers -->
      <v-table v-else density="comfortable">
        <thead>
          <tr>
            <th class="text-start">البريد الإلكتروني</th>
            <th class="text-start">الحالة</th>
            <th class="text-start">تاريخ الاشتراك</th>
            <th class="text-start">حذف</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && subscribers.length === 0">
            <td colspan="4" class="text-center text-grey py-8">لا يوجد مشتركون</td>
          </tr>
          <tr v-for="s in subscribers" :key="s.id">
            <td class="font-weight-bold text-navy">{{ s.email }}</td>
            <td>
              <v-chip size="x-small" :color="s.is_active ? 'success' : 'grey'" variant="tonal">
                {{ s.is_active ? 'نشط' : 'ملغى' }}
              </v-chip>
            </td>
            <td class="text-caption text-grey">{{ formatDate(s.created_at) }}</td>
            <td>
              <v-btn icon="mdi-delete-outline" size="small" variant="text" color="error" @click="deleteItem('subscribers', s.id)" />
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

  </div>
</template>

<script setup>
definePageMeta({ layout: 'admin', middleware: 'admin-auth', adminTitle: 'التقييمات والمشتركين' })
useSeoMeta({ title: 'التقييمات والنشرة — رَوْنَق', robots: 'noindex, nofollow' })
import { onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useAdminOperationsStore } from '~/stores/adminOperations'

const route = useRoute()
const router = useRouter()
const opsStore = useAdminOperationsStore()

const {
  loading,
  error: errorMessage,
  reviews,
  subscribers,
} = storeToRefs(opsStore)

const validTabs = ['reviews', 'subscribers']
const activeTab = ref(validTabs.includes(String(route.query.tab)) ? String(route.query.tab) : 'reviews')

function formatDate(iso) {
  return iso ? new Date(iso).toLocaleString('ar-SA') : '—'
}

function loadTab() {
  return opsStore.fetchMarketing(activeTab.value)
}

function toggleReviewApproval(r) {
  return opsStore.saveMarketing('reviews', r.id, { is_approved: !r.is_approved })
}

async function deleteItem(resource, id) {
  if (!window.confirm('هل أنت متأكد من الحذف؟')) return
  await opsStore.removeMarketing(resource, id)
}

watch(activeTab, (tab) => {
  router.replace({ query: { ...route.query, tab } })
  loadTab()
})
onMounted(loadTab)
</script>

<style scoped>
.text-navy {
  color: var(--midad-primary, #4A1942);
}
</style>
