<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-5">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">إدارة المحتوى والبانرات (CMS)</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          التحكم بالبانرات الرئيسية والترويجية، الصفحات الثابتة، والأسئلة الشائعة
        </p>
      </div>

      <v-btn
        color="#0D2240"
        class="text-white font-weight-bold"
        prepend-icon="mdi-plus"
        @click="openCreateDialog"
      >
        إضافة جديد
      </v-btn>
    </div>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <v-tabs v-model="activeTab" color="#0096C7" class="border-b">
        <v-tab value="heroBanners">البانرات الرئيسية</v-tab>
        <v-tab value="promoBanners">البانرات الترويجية</v-tab>
        <v-tab value="pages">الصفحات الثابتة</v-tab>
        <v-tab value="faqs">الأسئلة الشائعة</v-tab>
      </v-tabs>

      <v-progress-linear v-if="loading" indeterminate color="#0096C7" />

      <v-table density="comfortable">
        <thead>
          <tr>
            <th class="text-start">#</th>
            <th class="text-start">العنوان / الاسم</th>
            <th class="text-start">التفاصيل</th>
            <th class="text-start">الحالة</th>
            <th class="text-start">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && items.length === 0">
            <td colspan="5" class="text-center text-grey py-8">لا توجد عناصر مضافة في هذا القسم</td>
          </tr>
          <tr v-for="item in items" :key="item.id">
            <td class="text-caption text-grey">{{ item.id }}</td>
            <td class="font-weight-bold text-navy">{{ getPrimaryLabel(item) }}</td>
            <td class="text-caption text-grey-darken-1">{{ getSecondaryLabel(item) }}</td>
            <td>
              <v-chip
                size="x-small"
                :color="isItemActive(item) ? 'success' : 'grey'"
                variant="tonal"
              >
                {{ isItemActive(item) ? 'نشط' : 'مخفي' }}
              </v-chip>
            </td>
            <td>
              <div class="d-flex align-center ga-1">
                <v-btn icon="mdi-pencil-outline" size="small" variant="text" color="primary" @click="openEditDialog(item)" />
                <v-btn icon="mdi-delete-outline" size="small" variant="text" color="error" @click="deleteItem(item)" />
              </div>
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <!-- Create / Edit Dialog -->
    <v-dialog v-model="dialogOpen" max-width="640">
      <v-card rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-4">
          <h2 class="text-h6 font-weight-black text-navy mb-0">
            {{ editingItem ? 'تعديل العنصر' : 'إضافة عنصر جديد' }}
          </h2>
          <v-btn icon="mdi-close" variant="text" size="small" @click="dialogOpen = false" />
        </div>

        <v-form @submit.prevent="saveItem">
          <!-- Hero Banner Form -->
          <template v-if="activeTab === 'heroBanners'">
            <v-text-field v-model="form.title" label="العنوان الرئيسي" variant="outlined" density="comfortable" required class="mb-3" />
            <v-text-field v-model="form.subtitle" label="العنوان الفرعي" variant="outlined" density="comfortable" class="mb-3" />
            <v-text-field v-model="form.link_url" label="رابط التحويل" variant="outlined" density="comfortable" class="mb-3" />
            <v-row>
              <v-col cols="12" sm="6">
                <v-text-field v-model="form.badge_text" label="شارة مميزة" variant="outlined" density="comfortable" />
              </v-col>
              <v-col cols="12" sm="6">
                <v-text-field v-model.number="form.sort_order" type="number" label="الترتيب" variant="outlined" density="comfortable" />
              </v-col>
            </v-row>
            <v-file-input v-model="desktopFile" label="صورة سطح المكتب" accept="image/*" variant="outlined" density="comfortable" class="mb-2" />
            <v-file-input v-model="mobileFile" label="صورة الجوال (اختياري)" accept="image/*" variant="outlined" density="comfortable" class="mb-2" />
            <v-switch v-model="form.is_active" label="نشط" color="#0096C7" hide-details />
          </template>

          <!-- Promo Banner Form -->
          <template v-else-if="activeTab === 'promoBanners'">
            <v-text-field v-model="form.title" label="عنوان البنر" variant="outlined" density="comfortable" required class="mb-3" />
            <v-select v-model="form.position" :items="promoPositions" label="الموضع" variant="outlined" density="comfortable" class="mb-3" />
            <v-text-field v-model="form.link_url" label="رابط التحويل" variant="outlined" density="comfortable" class="mb-3" />
            <v-text-field v-model.number="form.sort_order" type="number" label="الترتيب" variant="outlined" density="comfortable" class="mb-3" />
            <v-file-input v-model="promoFile" label="صورة البنر" accept="image/*" variant="outlined" density="comfortable" class="mb-2" />
            <v-switch v-model="form.is_active" label="نشط" color="#0096C7" hide-details />
          </template>

          <!-- Static Pages Form -->
          <template v-else-if="activeTab === 'pages'">
            <v-text-field v-model="form.title" label="عنوان الصفحة (عربي)" variant="outlined" density="comfortable" required class="mb-3" />
            <v-text-field v-model="form.slug" label="المسار (Slug)" variant="outlined" density="comfortable" required class="mb-3" />
            <v-textarea v-model="form.content" label="المحتوى بالعربية" rows="4" variant="outlined" density="comfortable" required class="mb-3" />
            <v-text-field v-model="form.meta_title" label="عنوان SEO" variant="outlined" density="comfortable" class="mb-3" />
            <v-switch v-model="form.is_published" label="منشورة" color="#0096C7" hide-details />
          </template>

          <!-- FAQs Form -->
          <template v-else-if="activeTab === 'faqs'">
            <v-text-field v-model="form.question" label="السؤال بالعربية" variant="outlined" density="comfortable" required class="mb-3" />
            <v-textarea v-model="form.answer" label="الإجابة بالعربية" rows="3" variant="outlined" density="comfortable" required class="mb-3" />
            <v-row>
              <v-col cols="12" sm="6">
                <v-text-field v-model="form.category" label="القسم" variant="outlined" density="comfortable" />
              </v-col>
              <v-col cols="12" sm="6">
                <v-text-field v-model.number="form.sort_order" type="number" label="الترتيب" variant="outlined" density="comfortable" />
              </v-col>
            </v-row>
            <v-switch v-model="form.is_active" label="نشط" color="#0096C7" hide-details />
          </template>

          <div class="d-flex justify-end ga-2 mt-5">
            <v-btn variant="text" @click="dialogOpen = false">إلغاء</v-btn>
            <v-btn type="submit" color="#0D2240" class="text-white font-weight-bold" :loading="saving">
              حفظ
            </v-btn>
          </div>
        </v-form>
      </v-card>
    </v-dialog>
  </div>
</template>

<script setup>
definePageMeta({ layout: 'admin', middleware: 'admin-auth', adminTitle: 'إدارة المحتوى والبانرات (CMS)' })
useSeoMeta({ title: 'المحتوى والبانرات — رَوْنَق', robots: 'noindex, nofollow' })
import { onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useAdminOperationsStore } from '~/stores/adminOperations'

const route = useRoute()
const router = useRouter()
const opsStore = useAdminOperationsStore()
const { loading, saving, error: errorMessage, cmsItems: items } = storeToRefs(opsStore)

const validTabs = ['heroBanners', 'promoBanners', 'pages', 'faqs']
const activeTab = ref(validTabs.includes(String(route.query.tab)) ? String(route.query.tab) : 'heroBanners')

const dialogOpen = ref(false)
const editingItem = ref(null)
const form = ref({})
const desktopFile = ref(null)
const mobileFile = ref(null)
const promoFile = ref(null)

const promoPositions = [
  { title: 'أعلى الرئيسية', value: 'home_top' },
  { title: 'منتصف الرئيسية', value: 'home_middle' },
  { title: 'أسفل الرئيسية', value: 'home_bottom' },
  { title: 'الشريط الجانبي', value: 'sidebar' },
]

function getPrimaryLabel(item) {
  return item.title || item.question || item.name || '—'
}

function getSecondaryLabel(item) {
  if (activeTab.value === 'heroBanners') return item.subtitle || item.link_url || '—'
  if (activeTab.value === 'promoBanners') return item.position || '—'
  if (activeTab.value === 'pages') return `/${item.slug}`
  if (activeTab.value === 'faqs') return item.category || 'عام'
  return '—'
}

function isItemActive(item) {
  return activeTab.value === 'pages' ? item.is_published : item.is_active
}

function loadItems() {
  return opsStore.fetchCms(activeTab.value)
}

function openCreateDialog() {
  editingItem.value = null
  desktopFile.value = null
  mobileFile.value = null
  promoFile.value = null
  form.value = {
    is_active: true,
    is_published: true,
    sort_order: 0,
    position: 'home_middle',
    category: 'عام',
  }
  dialogOpen.value = true
}

function openEditDialog(item) {
  editingItem.value = item
  desktopFile.value = null
  mobileFile.value = null
  promoFile.value = null
  form.value = { ...item }
  dialogOpen.value = true
}

function buildPayload() {
  if (activeTab.value === 'heroBanners' || activeTab.value === 'promoBanners') {
    const fd = new FormData()
    Object.entries(form.value).forEach(([k, v]) => {
      if (v === null || v === undefined || k === 'image_desktop' || k === 'image_mobile' || k === 'image') return
      fd.append(k, String(v))
    })
    const dFile = Array.isArray(desktopFile.value) ? desktopFile.value[0] : desktopFile.value
    const mFile = Array.isArray(mobileFile.value) ? mobileFile.value[0] : mobileFile.value
    const pFile = Array.isArray(promoFile.value) ? promoFile.value[0] : promoFile.value
    if (dFile instanceof File) fd.append('image_desktop', dFile)
    if (mFile instanceof File) fd.append('image_mobile', mFile)
    if (pFile instanceof File) fd.append('image', pFile)
    return fd
  }
  return form.value
}

async function saveItem() {
  await opsStore.saveCms(activeTab.value, editingItem.value?.id, buildPayload())
  dialogOpen.value = false
}

async function deleteItem(item) {
  if (!window.confirm('هل أنت متأكد من حذف هذا العنصر؟')) return
  await opsStore.removeCms(activeTab.value, item.id)
}

watch(activeTab, (tab) => {
  router.replace({ query: { ...route.query, tab } })
  loadItems()
})
onMounted(loadItems)
</script>

<style scoped>
.text-navy {
  color: #0D2240;
}
</style>

