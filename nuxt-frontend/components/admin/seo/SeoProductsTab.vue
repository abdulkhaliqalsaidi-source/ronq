<script setup>
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'

const loading = shallowRef(false)
const saving = shallowRef(false)
const errorMessage = shallowRef('')
const noticeMessage = shallowRef('')

const products = ref([])
const totalCount = shallowRef(0)
const page = shallowRef(1)
const search = shallowRef('')
const missingOnly = shallowRef(false)

const dialogOpen = ref(false)
const activeProduct = ref(null)
const form = ref({
  seo_title: '',
  seo_description: '',
  canonical_url: '',
  robots_directive: 'index, follow',
  focus_keyword: '',
  primary_image_alt: '',
  description: '',
  overview: '',
  detailed_features_text: '',
  pros_text: '',
  cons_text: '',
  who_should_buy: '',
  who_should_avoid: '',
  buying_advice: '',
  faqs_text: '',
  image_alts: [],
})

const serpPreviewTitle = computed(() => form.value.seo_title || activeProduct.value?.name || 'عنوان المنتج')
const serpPreviewDesc = computed(() => form.value.seo_description || form.value.description || 'أضف وصف Meta Description للمعاينة في نتائج البحث.')

async function loadProducts() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.products.list({
      page: page.value,
      search: search.value || undefined,
      missing_only: missingOnly.value ? 1 : undefined,
    })
    products.value = data.results ?? data ?? []
    totalCount.value = data.count ?? products.value.length
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل بيانات SEO المنتجات.'
  } finally {
    loading.value = false
  }
}

function openEditor(p) {
  activeProduct.value = p
  const ac = p.affiliate_content || {}
  form.value = {
    seo_title: p.seo_title || '',
    seo_description: p.seo_description || '',
    canonical_url: p.canonical_url || '',
    robots_directive: p.robots_directive || 'index, follow',
    focus_keyword: p.focus_keyword || '',
    primary_image_alt: p.primary_image_alt || '',
    description: p.description || '',
    overview: ac.overview || '',
    detailed_features_text: (ac.detailed_features || []).join('\n'),
    pros_text: (ac.pros || []).join('\n'),
    cons_text: (ac.cons || []).join('\n'),
    who_should_buy: ac.who_should_buy || '',
    who_should_avoid: ac.who_should_avoid || '',
    buying_advice: ac.buying_advice || '',
    faqs_text: (ac.faqs || []).map((f) => `${f.question} | ${f.answer}`).join('\n'),
    image_alts: (p.images || []).map((img) => ({ id: img.id, image: img.image, alt_text: img.alt_text || '' })),
  }
  dialogOpen.value = true
}

function linesToList(text) {
  return String(text || '').split('\n').map((s) => s.trim()).filter(Boolean)
}

async function saveProductSeo() {
  if (!activeProduct.value) return
  saving.value = true
  errorMessage.value = ''
  try {
    const faqs = linesToList(form.value.faqs_text).map((line) => {
      const [q, ...rest] = line.split('|')
      return { question: (q || '').trim(), answer: rest.join('|').trim() }
    }).filter((x) => x.question && x.answer)

    const payload = {
      seo_title: form.value.seo_title,
      seo_description: form.value.seo_description,
      canonical_url: form.value.canonical_url,
      robots_directive: form.value.robots_directive,
      focus_keyword: form.value.focus_keyword,
      primary_image_alt: form.value.primary_image_alt,
      description: form.value.description,
      affiliate_content: {
        overview: form.value.overview.trim(),
        detailed_features: linesToList(form.value.detailed_features_text),
        pros: linesToList(form.value.pros_text),
        cons: linesToList(form.value.cons_text),
        who_should_buy: form.value.who_should_buy.trim(),
        who_should_avoid: form.value.who_should_avoid.trim(),
        buying_advice: form.value.buying_advice.trim(),
        faqs,
      },
      image_alts: form.value.image_alts.map((i) => ({ id: i.id, alt_text: i.alt_text })),
    }
    await seoAdminApi.products.update(activeProduct.value.id, payload)
    dialogOpen.value = false
    noticeMessage.value = `تم حفظ بيانات SEO والمحتوى التحريري للمنتج "${activeProduct.value.name}".`
    await loadProducts()
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر حفظ بيانات SEO المنتج.'
  } finally {
    saving.value = false
  }
}

watch([page, missingOnly], loadProducts)
onMounted(loadProducts)
</script>

<template>
  <div>
    <v-alert v-if="noticeMessage" type="success" variant="tonal" closable class="mb-4" @click:close="noticeMessage = ''">{{ noticeMessage }}</v-alert>
    <v-alert v-if="errorMessage" type="error" variant="tonal" closable class="mb-4" @click:close="errorMessage = ''">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <div class="pa-4 border-b d-flex flex-wrap align-center ga-3">
        <v-text-field
          v-model="search"
          placeholder="بحث باسم المنتج أو slug..."
          prepend-inner-icon="mdi-magnify"
          density="compact"
          variant="outlined"
          hide-details
          style="min-width: 240px; max-width: 320px;"
          @keyup.enter="page = 1; loadProducts()"
        />
        <v-switch v-model="missingOnly" label="المنتجات التي ينقصها Title / Description / Alt فقط" color="#4A1942" hide-details />
        <v-btn variant="tonal" color="#4A1942" size="small" @click="page = 1; loadProducts()">تحديث</v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" />

      <v-table density="comfortable">
        <thead>
          <tr>
            <th class="text-start">المنتج</th>
            <th class="text-start">SEO Title</th>
            <th class="text-start">Meta Description</th>
            <th class="text-start">Alt Text</th>
            <th class="text-start">محتوى الأفلييت</th>
            <th class="text-start">تحرير</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && !products.length">
            <td colspan="6" class="text-center text-grey py-8">لا توجد منتجات مطابقة.</td>
          </tr>
          <tr v-for="p in products" :key="p.id">
            <td>
              <div class="font-weight-bold text-navy text-body-2">{{ p.name }}</div>
              <div class="text-caption text-grey" dir="ltr">/product/{{ p.slug }}</div>
            </td>
            <td>
              <v-chip size="x-small" :color="p.seo_title ? 'success' : 'error'" variant="tonal">
                {{ p.seo_title ? `${p.seo_title.length} حرف` : 'ناقص' }}
              </v-chip>
            </td>
            <td>
              <v-chip size="x-small" :color="p.seo_description ? 'success' : 'error'" variant="tonal">
                {{ p.seo_description ? `${p.seo_description.length} حرف` : 'ناقص' }}
              </v-chip>
            </td>
            <td>
              <v-chip size="x-small" :color="p.primary_image_alt ? 'success' : 'warning'" variant="tonal">
                {{ p.primary_image_alt ? 'مضاف' : 'ناقص' }}
              </v-chip>
            </td>
            <td>
              <v-chip size="x-small" :color="p.affiliate_content?.overview ? 'success' : 'warning'" variant="tonal">
                {{ p.affiliate_content?.overview ? 'مكتمل جزئياً/كلياً' : 'غير مكتوب' }}
              </v-chip>
            </td>
            <td>
              <v-btn size="small" variant="tonal" color="#4A1942" @click="openEditor(p)">تعديل SEO والمحتوى</v-btn>
            </td>
          </tr>
        </tbody>
      </v-table>
      <v-pagination v-if="totalCount > 24" v-model="page" :length="Math.ceil(totalCount / 24)" density="comfortable" class="py-3" />
    </v-card>

    <v-dialog v-model="dialogOpen" max-width="860">
      <v-card rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-3">
          <h3 class="text-h6 font-weight-black text-navy mb-0">تحرير SEO والمحتوى الفريد: {{ activeProduct?.name }}</h3>
          <v-btn icon="mdi-close" variant="text" size="small" @click="dialogOpen = false" />
        </div>

        <!-- SERP Snippet Live Preview -->
        <div class="pa-3 rounded-lg border bg-grey-lighten-5 mb-4">
          <div class="text-caption text-grey mb-1">معاينة النتيجة في محركات البحث (SERP)</div>
          <div class="text-subtitle-1 font-weight-bold" style="color: #1a0dab;">{{ serpPreviewTitle }}</div>
          <div class="text-caption" style="color: #006621;" dir="ltr">/product/{{ activeProduct?.slug }}</div>
          <div class="text-caption text-grey-darken-2">{{ serpPreviewDesc }}</div>
        </div>

        <v-row dense>
          <v-col cols="12" sm="6"><v-text-field v-model="form.seo_title" label="SEO Title (يفضل 30-60 حرف)" counter="65" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="form.focus_keyword" label="الكلمة المفتاحية المستهدفة" variant="outlined" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.seo_description" label="Meta Description (يفضل 110-155 حرف)" rows="2" counter="160" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="form.canonical_url" label="Canonical URL مخصص (اختياري)" variant="outlined" /></v-col>
          <v-col cols="12" sm="6">
            <v-select v-model="form.robots_directive" :items="['index, follow', 'noindex, follow', 'noindex, nofollow']" label="توجيه Robots" variant="outlined" />
          </v-col>
          <v-col cols="12"><v-text-field v-model="form.primary_image_alt" label="النص البديل للصورة الرئيسية (Alt Text)" variant="outlined" /></v-col>
          <v-col v-for="img in form.image_alts" :key="img.id" cols="12" sm="6">
            <v-text-field v-model="img.alt_text" :label="`Alt لصورة المعرض #${img.id}`" variant="outlined" density="compact" />
          </v-col>
          <v-col cols="12"><v-textarea v-model="form.description" label="وصف المنتج الأساسي" rows="2" variant="outlined" /></v-col>
        </v-row>

        <v-divider class="my-3" />
        <h4 class="text-subtitle-2 font-weight-black text-navy mb-2">بنية محتوى الأفلييت الفريد (بدون معلومات غير موثقة)</h4>
        <v-row dense>
          <v-col cols="12"><v-textarea v-model="form.overview" label="نظرة عامة على المنتج (Overview)" rows="2" variant="outlined" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.detailed_features_text" label="المميزات التفصيلية (سطر لكل ميزة)" rows="2" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-textarea v-model="form.pros_text" label="المميزات (Pros - سطر لكل نقطة)" rows="3" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-textarea v-model="form.cons_text" label="العيوب والملاحظات (Cons - سطر لكل نقطة)" rows="3" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-textarea v-model="form.who_should_buy" label="لمن يناسب هذا المنتج؟" rows="2" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-textarea v-model="form.who_should_avoid" label="متى يُنصح بتجنبه؟" rows="2" variant="outlined" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.buying_advice" label="نصيحة الشراء والمقارنة" rows="2" variant="outlined" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.faqs_text" label="الأسئلة الشائعة (صيغة: السؤال | الإجابة في كل سطر)" rows="2" variant="outlined" /></v-col>
        </v-row>

        <div class="d-flex justify-end ga-2 mt-4">
          <v-btn variant="text" @click="dialogOpen = false">إلغاء</v-btn>
          <v-btn color="#4A1942" class="text-white font-weight-bold" :loading="saving" @click="saveProductSeo">حفظ بيانات المنتج</v-btn>
        </div>
      </v-card>
    </v-dialog>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
