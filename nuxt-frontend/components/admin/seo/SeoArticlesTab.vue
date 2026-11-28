<script setup>
import { onMounted, ref, shallowRef, watch } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'
import { useAdminCatalogStore } from '~/stores/adminCatalog'

const catalogStore = useAdminCatalogStore()

const loading = shallowRef(false)
const saving = shallowRef(false)
const errorMessage = shallowRef('')
const noticeMessage = shallowRef('')

const articles = ref([])
const totalCount = shallowRef(0)
const page = shallowRef(1)
const search = shallowRef('')

const dialogOpen = ref(false)
const editingId = shallowRef(null)
const form = ref(emptyForm())

function emptyForm() {
  return {
    title: '',
    title_en: '',
    slug: '',
    excerpt: '',
    content: '',
    content_en: '',
    featured_image: '',
    featured_image_alt: '',
    category: null,
    author_name: 'فريق تحرير رَوْنَق',
    is_published: false,
    seo_title: '',
    seo_description: '',
    canonical_url: '',
    robots_directive: 'index, follow',
    focus_keyword: '',
    has_affiliate_disclosure: true,
    faqs_text: '',
  }
}

async function loadArticles() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.articles.list({
      page: page.value,
      search: search.value || undefined,
    })
    articles.value = data.results ?? data ?? []
    totalCount.value = data.count ?? articles.value.length
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل المقالات.'
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editingId.value = null
  form.value = emptyForm()
  dialogOpen.value = true
}

function openEdit(art) {
  editingId.value = art.id
  form.value = {
    title: art.title || '',
    title_en: art.title_en || '',
    slug: art.slug || '',
    excerpt: art.excerpt || '',
    content: art.content || '',
    content_en: art.content_en || '',
    featured_image: art.featured_image || '',
    featured_image_alt: art.featured_image_alt || '',
    category: art.category || null,
    author_name: art.author_name || 'فريق تحرير رَوْنَق',
    is_published: Boolean(art.is_published),
    seo_title: art.seo_title || '',
    seo_description: art.seo_description || '',
    canonical_url: art.canonical_url || '',
    robots_directive: art.robots_directive || 'index, follow',
    focus_keyword: art.focus_keyword || '',
    has_affiliate_disclosure: art.has_affiliate_disclosure !== false,
    faqs_text: (art.faqs || []).map((f) => `${f.question} | ${f.answer}`).join('\n'),
  }
  dialogOpen.value = true
}

async function saveArticle() {
  if (!form.value.title.trim() || !form.value.content.trim()) {
    errorMessage.value = 'عنوان المقال والمحتوى مطلوبان.'
    return
  }
  saving.value = true
  errorMessage.value = ''
  try {
    const faqs = String(form.value.faqs_text || '')
      .split('\n')
      .map((line) => {
        const [q, ...rest] = line.split('|')
        return { question: (q || '').trim(), answer: rest.join('|').trim() }
      })
      .filter((x) => x.question && x.answer)

    const payload = { ...form.value, faqs }
    delete payload.faqs_text
    if (!payload.slug) delete payload.slug

    if (editingId.value) await seoAdminApi.articles.update(editingId.value, payload)
    else await seoAdminApi.articles.create(payload)

    dialogOpen.value = false
    noticeMessage.value = 'تم حفظ المقال بنجاح.'
    await loadArticles()
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر حفظ المقال.'
  } finally {
    saving.value = false
  }
}

async function deleteArticle(art) {
  if (!window.confirm(`حذف المقال "${art.title}"؟`)) return
  try {
    await seoAdminApi.articles.remove(art.id)
    await loadArticles()
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر حذف المقال.'
  }
}

watch(page, loadArticles)
onMounted(() => {
  loadArticles()
  if (!catalogStore.categories.length) catalogStore.fetchMeta()
})
</script>

<template>
  <div>
    <v-alert v-if="noticeMessage" type="success" variant="tonal" closable class="mb-4" @click:close="noticeMessage = ''">{{ noticeMessage }}</v-alert>
    <v-alert v-if="errorMessage" type="error" variant="tonal" closable class="mb-4" @click:close="errorMessage = ''">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <div class="pa-4 border-b d-flex flex-wrap justify-space-between align-center ga-3">
        <div class="d-flex flex-wrap ga-3">
          <v-text-field
            v-model="search"
            placeholder="بحث في المقالات..."
            prepend-inner-icon="mdi-magnify"
            density="compact"
            variant="outlined"
            hide-details
            style="min-width: 240px;"
            @keyup.enter="page = 1; loadArticles()"
          />
          <v-btn variant="tonal" color="#4A1942" size="small" @click="page = 1; loadArticles()">بحث</v-btn>
        </div>
        <v-btn color="#4A1942" class="text-white font-weight-bold" prepend-icon="mdi-plus" @click="openCreate">
          إضافة مقال جديد
        </v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" />

      <v-table density="comfortable">
        <thead>
          <tr>
            <th class="text-start">المقال</th>
            <th class="text-start">التصنيف</th>
            <th class="text-start">SEO Title / Desc</th>
            <th class="text-start">النشر</th>
            <th class="text-start">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && !articles.length">
            <td colspan="5" class="text-center text-grey py-8">لا توجد مقالات مضافة بعد.</td>
          </tr>
          <tr v-for="art in articles" :key="art.id">
            <td>
              <div class="font-weight-bold text-navy">{{ art.title }}</div>
              <div class="text-caption text-grey" dir="ltr">/blog/{{ art.slug }}</div>
            </td>
            <td class="text-caption">{{ art.category_name || 'عام' }}</td>
            <td>
              <v-chip size="x-small" :color="art.seo_title && art.seo_description ? 'success' : 'warning'" variant="tonal">
                {{ art.seo_title && art.seo_description ? 'مكتمل' : 'يحتاج إكمال' }}
              </v-chip>
            </td>
            <td>
              <v-chip size="x-small" :color="art.is_published ? 'success' : 'grey'" variant="tonal">
                {{ art.is_published ? 'منشور' : 'مسودة' }}
              </v-chip>
            </td>
            <td class="text-no-wrap">
              <v-btn icon="mdi-pencil-outline" size="small" variant="text" color="#4A1942" @click="openEdit(art)" />
              <v-btn icon="mdi-delete-outline" size="small" variant="text" color="error" @click="deleteArticle(art)" />
            </td>
          </tr>
        </tbody>
      </v-table>
      <v-pagination v-if="totalCount > 24" v-model="page" :length="Math.ceil(totalCount / 24)" density="comfortable" class="py-3" />
    </v-card>

    <v-dialog v-model="dialogOpen" max-width="820">
      <v-card rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-3">
          <h3 class="text-h6 font-weight-black text-navy mb-0">{{ editingId ? 'تعديل المقال' : 'إنشاء مقال دليل شراء' }}</h3>
          <v-btn icon="mdi-close" variant="text" size="small" @click="dialogOpen = false" />
        </div>
        <v-row dense>
          <v-col cols="12" sm="6"><v-text-field v-model="form.title" label="عنوان المقال (عربي)" variant="outlined" required /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="form.title_en" label="العنوان بالإنجليزية (اختياري)" variant="outlined" /></v-col>
          <v-col cols="12" sm="4"><v-text-field v-model="form.slug" label="Slug (اختياري)" variant="outlined" /></v-col>
          <v-col cols="12" sm="4"><v-select v-model="form.category" :items="catalogStore.categoryOptions" label="القسم المرتبط" variant="outlined" clearable /></v-col>
          <v-col cols="12" sm="4"><v-text-field v-model="form.author_name" label="الكاتب" variant="outlined" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.excerpt" label="مقدمة ومقتطف المقال" rows="2" variant="outlined" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.content" label="محتوى المقال التفصيلي (عربي)" rows="5" variant="outlined" required /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="form.featured_image" label="صورة الغلاف (HTTPS أو /assets/...)" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="form.featured_image_alt" label="النص البديل لصورة الغلاف (Alt Text)" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="form.seo_title" label="SEO Title" counter="65" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="form.focus_keyword" label="الكلمة المفتاحية المستهدفة" variant="outlined" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.seo_description" label="Meta Description" rows="2" counter="160" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="form.canonical_url" label="Canonical URL (اختياري)" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-select v-model="form.robots_directive" :items="['index, follow', 'noindex, follow']" label="توجيه Robots" variant="outlined" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.faqs_text" label="الأسئلة الشائعة (السؤال | الإجابة في كل سطر)" rows="2" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-switch v-model="form.is_published" label="نشر المقال للعامة" color="success" hide-details /></v-col>
          <v-col cols="12" sm="6"><v-switch v-model="form.has_affiliate_disclosure" label="إظهار إفصاح التسويق بالعمولة" color="#4A1942" hide-details /></v-col>
        </v-row>
        <div class="d-flex justify-end ga-2 mt-4">
          <v-btn variant="text" @click="dialogOpen = false">إلغاء</v-btn>
          <v-btn color="#4A1942" class="text-white font-weight-bold" :loading="saving" @click="saveArticle">حفظ المقال</v-btn>
        </div>
      </v-card>
    </v-dialog>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
