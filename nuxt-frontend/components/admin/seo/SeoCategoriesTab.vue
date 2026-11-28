<script setup>
import { onMounted, ref, shallowRef, watch } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'

const loading = shallowRef(false)
const saving = shallowRef(false)
const errorMessage = shallowRef('')
const noticeMessage = shallowRef('')

const categories = ref([])
const totalCount = shallowRef(0)
const page = shallowRef(1)
const search = shallowRef('')

const dialogOpen = ref(false)
const activeCategory = ref(null)
const form = ref({
  description: '',
  seo_title: '',
  seo_description: '',
  canonical_url: '',
  robots_directive: 'index, follow',
  focus_keyword: '',
  image_alt: '',
})

async function loadCategories() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.categories.list({
      page: page.value,
      search: search.value || undefined,
    })
    categories.value = data.results ?? data ?? []
    totalCount.value = data.count ?? categories.value.length
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل التصنيفات.'
  } finally {
    loading.value = false
  }
}

function openEditor(cat) {
  activeCategory.value = cat
  form.value = {
    description: cat.description || '',
    seo_title: cat.seo_title || '',
    seo_description: cat.seo_description || '',
    canonical_url: cat.canonical_url || '',
    robots_directive: cat.robots_directive || 'index, follow',
    focus_keyword: cat.focus_keyword || '',
    image_alt: cat.image_alt || '',
  }
  dialogOpen.value = true
}

async function saveCategory() {
  if (!activeCategory.value) return
  saving.value = true
  errorMessage.value = ''
  try {
    await seoAdminApi.categories.update(activeCategory.value.id, form.value)
    dialogOpen.value = false
    noticeMessage.value = `تم تحديث بيانات SEO للتصنيف "${activeCategory.value.name}".`
    await loadCategories()
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر حفظ التصنيف.'
  } finally {
    saving.value = false
  }
}

watch(page, loadCategories)
onMounted(loadCategories)
</script>

<template>
  <div>
    <v-alert v-if="noticeMessage" type="success" variant="tonal" closable class="mb-4" @click:close="noticeMessage = ''">{{ noticeMessage }}</v-alert>
    <v-alert v-if="errorMessage" type="error" variant="tonal" closable class="mb-4" @click:close="errorMessage = ''">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <div class="pa-4 border-b d-flex flex-wrap align-center ga-3">
        <v-text-field
          v-model="search"
          placeholder="بحث باسم التصنيف أو slug..."
          prepend-inner-icon="mdi-magnify"
          density="compact"
          variant="outlined"
          hide-details
          style="min-width: 240px; max-width: 320px;"
          @keyup.enter="page = 1; loadCategories()"
        />
        <v-btn variant="tonal" color="#4A1942" size="small" @click="page = 1; loadCategories()">بحث</v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" />

      <v-table density="comfortable">
        <thead>
          <tr>
            <th class="text-start">التصنيف</th>
            <th class="text-start">وصف التصنيف</th>
            <th class="text-start">SEO Title</th>
            <th class="text-start">Meta Description</th>
            <th class="text-start">تحرير</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && !categories.length">
            <td colspan="5" class="text-center text-grey py-8">لا توجد تصنيفات مطابقة.</td>
          </tr>
          <tr v-for="cat in categories" :key="cat.id">
            <td>
              <div class="font-weight-bold text-navy">{{ cat.name }}</div>
              <div class="text-caption text-grey" dir="ltr">/category/{{ cat.slug }}</div>
            </td>
            <td>
              <v-chip size="x-small" :color="cat.description?.length >= 30 ? 'success' : 'warning'" variant="tonal">
                {{ cat.description?.length >= 30 ? `${cat.description.length} حرف` : 'وصف ناقص' }}
              </v-chip>
            </td>
            <td>
              <v-chip size="x-small" :color="cat.seo_title ? 'success' : 'error'" variant="tonal">
                {{ cat.seo_title ? 'مضاف' : 'ناقص' }}
              </v-chip>
            </td>
            <td>
              <v-chip size="x-small" :color="cat.seo_description ? 'success' : 'error'" variant="tonal">
                {{ cat.seo_description ? 'مضاف' : 'ناقص' }}
              </v-chip>
            </td>
            <td>
              <v-btn size="small" variant="tonal" color="#4A1942" @click="openEditor(cat)">تعديل SEO</v-btn>
            </td>
          </tr>
        </tbody>
      </v-table>
      <v-pagination v-if="totalCount > 24" v-model="page" :length="Math.ceil(totalCount / 24)" density="comfortable" class="py-3" />
    </v-card>

    <v-dialog v-model="dialogOpen" max-width="680">
      <v-card rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-3">
          <h3 class="text-h6 font-weight-black text-navy mb-0">تعديل SEO التصنيف: {{ activeCategory?.name }}</h3>
          <v-btn icon="mdi-close" variant="text" size="small" @click="dialogOpen = false" />
        </div>
        <v-row dense>
          <v-col cols="12" sm="6"><v-text-field v-model="form.seo_title" label="SEO Title" counter="65" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="form.focus_keyword" label="الكلمة المفتاحية" variant="outlined" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.seo_description" label="Meta Description" rows="2" counter="160" variant="outlined" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.description" label="وصف التصنيف التحريري للزوار" rows="3" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="form.image_alt" label="النص البديل لصورة التصنيف" variant="outlined" /></v-col>
          <v-col cols="12" sm="6">
            <v-select v-model="form.robots_directive" :items="['index, follow', 'noindex, follow']" label="توجيه Robots" variant="outlined" />
          </v-col>
          <v-col cols="12"><v-text-field v-model="form.canonical_url" label="Canonical URL (اختياري)" variant="outlined" /></v-col>
        </v-row>
        <div class="d-flex justify-end ga-2 mt-4">
          <v-btn variant="text" @click="dialogOpen = false">إلغاء</v-btn>
          <v-btn color="#4A1942" class="text-white font-weight-bold" :loading="saving" @click="saveCategory">حفظ</v-btn>
        </div>
      </v-card>
    </v-dialog>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
