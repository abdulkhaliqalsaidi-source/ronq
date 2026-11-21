<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-5">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">العملاء والتسويق والتقييمات</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          إدارة كوبونات الخصم، سجل العملاء، اعتماد التقييمات، والمشتركين في النشرة البريدية
        </p>
      </div>

      <v-btn
        v-if="activeTab === 'coupons'"
        color="#0D2240"
        class="text-white font-weight-bold"
        prepend-icon="mdi-plus"
        @click="openCouponCreate"
      >
        إضافة كوبون خصم
      </v-btn>
    </div>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <v-tabs v-model="activeTab" color="#0096C7" class="border-b">
        <v-tab value="coupons">كوبونات الخصم</v-tab>
        <v-tab value="customers">العملاء</v-tab>
        <v-tab value="reviews">تقييمات المنتجات</v-tab>
        <v-tab value="subscribers">النشرة البريدية</v-tab>
      </v-tabs>

      <div v-if="activeTab === 'customers'" class="pa-4 border-b d-flex align-center ga-3">
        <v-text-field
          v-model="customerSearch"
          placeholder="ابحث بالاسم أو رقم الهاتف..."
          prepend-inner-icon="mdi-magnify"
          variant="outlined"
          density="compact"
          hide-details
          style="max-width: 340px;"
          @keyup.enter="loadTab"
        />
        <v-btn variant="tonal" color="#0D2240" size="small" @click="loadTab">بحث</v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#0096C7" />

      <!-- Coupons -->
      <v-table v-if="activeTab === 'coupons'" density="comfortable">
        <thead>
          <tr>
            <th class="text-right">الكود</th>
            <th class="text-right">الخصم</th>
            <th class="text-right">الاستخدام</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && coupons.length === 0">
            <td colspan="5" class="text-center text-grey py-8">لا توجد كوبونات مضافة</td>
          </tr>
          <tr v-for="c in coupons" :key="c.id">
            <td>
              <div class="font-weight-black text-navy">{{ c.code }}</div>
              <div class="text-caption text-grey">{{ c.description }}</div>
            </td>
            <td>{{ c.discount_value }} {{ c.discount_type === 'percentage' ? '%' : 'ر.س' }}</td>
            <td class="text-caption">{{ c.usage_count }} / {{ c.usage_limit ?? '∞' }}</td>
            <td>
              <v-chip size="x-small" :color="c.is_active ? 'success' : 'grey'" variant="tonal">
                {{ c.is_active ? 'مفعل' : 'معطل' }}
              </v-chip>
            </td>
            <td>
              <v-btn icon="mdi-pencil-outline" size="small" variant="text" color="primary" @click="openCouponEdit(c)" />
              <v-btn icon="mdi-delete-outline" size="small" variant="text" color="error" @click="deleteItem('coupons', c.id)" />
            </td>
          </tr>
        </tbody>
      </v-table>

      <!-- Customers -->
      <v-table v-else-if="activeTab === 'customers'" density="comfortable">
        <thead>
          <tr>
            <th class="text-right">العميل</th>
            <th class="text-right">الهاتف</th>
            <th class="text-right">عدد الطلبات</th>
            <th class="text-right">إجمالي الإنفاق</th>
            <th class="text-right">تاريخ التسجيل</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && customers.length === 0">
            <td colspan="5" class="text-center text-grey py-8">لا يوجد عملاء</td>
          </tr>
          <tr v-for="cust in customers" :key="cust.id">
            <td class="font-weight-bold text-navy">{{ cust.name }}</td>
            <td class="text-caption">{{ cust.phone }}</td>
            <td>{{ cust.orders_count }}</td>
            <td class="font-weight-bold">{{ cust.total_spent }}</td>
            <td class="text-caption text-grey">{{ formatDate(cust.created_at) }}</td>
          </tr>
        </tbody>
      </v-table>

      <!-- Reviews -->
      <v-table v-else-if="activeTab === 'reviews'" density="comfortable">
        <thead>
          <tr>
            <th class="text-right">المنتج</th>
            <th class="text-right">المقيّم</th>
            <th class="text-right">التقييم</th>
            <th class="text-right">التعليق</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراءات</th>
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
            <th class="text-right">البريد الإلكتروني</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">تاريخ الاشتراك</th>
            <th class="text-right">حذف</th>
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

    <!-- Coupon Dialog -->
    <v-dialog v-model="couponDialog" max-width="520">
      <v-card rounded="lg" class="pa-5">
        <h2 class="text-h6 font-weight-black text-navy mb-4">
          {{ editingCoupon ? 'تعديل الكوبون' : 'إضافة كوبون جديد' }}
        </h2>
        <v-form @submit.prevent="saveCoupon">
          <v-text-field v-model="couponForm.code" label="كود الكوبون" variant="outlined" density="comfortable" required class="mb-3" />
          <v-text-field v-model="couponForm.description" label="الوصف" variant="outlined" density="comfortable" class="mb-3" />
          <v-row>
            <v-col cols="6">
              <v-select
                v-model="couponForm.discount_type"
                :items="[{ title: 'نسبة مئوية (%)', value: 'percentage' }, { title: 'مبلغ ثابت', value: 'fixed' }]"
                label="نوع الخصم"
                variant="outlined"
                density="comfortable"
              />
            </v-col>
            <v-col cols="6">
              <v-text-field v-model="couponForm.discount_value" type="number" step="0.01" label="قيمة الخصم" variant="outlined" density="comfortable" required />
            </v-col>
          </v-row>
          <v-row>
            <v-col cols="6">
              <v-text-field v-model="couponForm.min_order_amount" type="number" step="0.01" label="الحد الأدنى للطلب" variant="outlined" density="comfortable" />
            </v-col>
            <v-col cols="6">
              <v-text-field v-model.number="couponForm.usage_limit" type="number" label="حد الاستخدام" variant="outlined" density="comfortable" />
            </v-col>
          </v-row>
          <v-switch v-model="couponForm.is_active" label="مفعل" color="#0096C7" hide-details />
          <div class="d-flex justify-end ga-2 mt-5">
            <v-btn variant="text" @click="couponDialog = false">إلغاء</v-btn>
            <v-btn type="submit" color="#0D2240" class="text-white font-weight-bold" :loading="saving">حفظ</v-btn>
          </div>
        </v-form>
      </v-card>
    </v-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useAdminOperationsStore } from '@/stores/adminOperations'

const route = useRoute()
const router = useRouter()
const opsStore = useAdminOperationsStore()
const {
  loading,
  saving,
  error: errorMessage,
  coupons,
  customers,
  reviews,
  subscribers,
} = storeToRefs(opsStore)

const validTabs = ['coupons', 'customers', 'reviews', 'subscribers']
const activeTab = ref(validTabs.includes(String(route.query.tab)) ? String(route.query.tab) : 'coupons')
const customerSearch = ref('')

const couponDialog = ref(false)
const editingCoupon = ref(null)
const couponForm = ref({})

function formatDate(iso) {
  return iso ? new Date(iso).toLocaleString('ar-SA') : '—'
}

function loadTab() {
  const params = activeTab.value === 'customers' && customerSearch.value ? { search: customerSearch.value } : {}
  return opsStore.fetchMarketing(activeTab.value, params)
}

function openCouponCreate() {
  editingCoupon.value = null
  couponForm.value = { discount_type: 'percentage', min_order_amount: 0, is_active: true }
  couponDialog.value = true
}

function openCouponEdit(c) {
  editingCoupon.value = c
  couponForm.value = { ...c }
  couponDialog.value = true
}

async function saveCoupon() {
  const payload = { ...couponForm.value }
  if (payload.usage_limit === '') payload.usage_limit = null
  await opsStore.saveMarketing('coupons', editingCoupon.value?.id, payload)
  couponDialog.value = false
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
  color: #0D2240;
}
</style>

