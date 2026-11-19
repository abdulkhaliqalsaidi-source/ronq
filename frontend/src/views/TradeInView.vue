<template>
  <main class="site-container trade-in-page py-6">
    <nav class="breadcrumbs mb-4">
      <router-link to="/">الرئيسية</router-link>
      <v-icon size="15">mdi-chevron-left</v-icon>
      <span>خدمة استبدال الأجهزة (Trade-In)</span>
    </nav>

    <!-- Hero Banner -->
    <section class="trade-in-hero bg-navy text-white pa-6 pa-md-8 mb-8 rounded-0 border position-relative overflow-hidden">
      <div class="hero-content">
        <div class="d-inline-flex align-center gap-2 bg-jarir-red px-3 py-1 text-caption font-weight-bold mb-3">
          <v-icon size="16">mdi-swap-horizontal-bold</v-icon>
          <span>خدمة الاستبدال الرسمية من مِداد</span>
        </div>
        <h1 class="text-h4 text-md-h3 font-weight-black mb-3">استبدل جهازك القديم بجديد فوراً</h1>
        <p class="text-subtitle-1 text-grey-lighten-2 max-w-700 mb-0">
          قيّم جهازك الذكي الحالي بدقائق واحصل على قسيمة خصم مباشرة تُطبّق على مشترياتك في جميع معارض مِداد أو أونلاين.
        </p>
      </div>
    </section>

    <!-- 3-Step Process -->
    <div class="steps-row mb-8">
      <div class="step-card">
        <div class="step-number">1</div>
        <div>
          <h3 class="text-subtitle-2 font-weight-black text-navy mb-1">حدد مواصفات جهازك</h3>
          <p class="text-caption text-grey-darken-1 mb-0">اختر نوع الجهاز وحالة الشاشة والهيكل بدقة.</p>
        </div>
      </div>
      <div class="step-card">
        <div class="step-number">2</div>
        <div>
          <h3 class="text-subtitle-2 font-weight-black text-navy mb-1">احصل على التقييم الفوري</h3>
          <p class="text-caption text-grey-darken-1 mb-0">يمنحك النظام قيمة استبدال تقديرية مع كود صالح لـ 7 أيام.</p>
        </div>
      </div>
      <div class="step-card">
        <div class="step-number">3</div>
        <div>
          <h3 class="text-subtitle-2 font-weight-black text-navy mb-1">زر أقرب معرض جرير</h3>
          <p class="text-caption text-grey-darken-1 mb-0">سلّم جهازك لأخصائي المعرض واستبدله بأي منتج تريده فوراً.</p>
        </div>
      </div>
    </div>

    <!-- Main Interactive Form and Result -->
    <div class="trade-in-grid">
      <!-- Calculator Form -->
      <section class="calculator-card jarir-card bg-white pa-6 border">
        <h2 class="text-h6 font-weight-black text-navy mb-4 d-flex align-center gap-2">
          <v-icon color="#D4070E">mdi-calculator-variant-outline</v-icon>
          حاسبة تقييم الاستبدال
        </h2>

        <!-- Brand Selector -->
        <div class="mb-5">
          <label class="d-block text-subtitle-2 font-weight-bold text-navy mb-2">1. العلامة التجارية</label>
          <div class="d-flex flex-wrap gap-2">
            <button
              v-for="b in brands"
              :key="b.slug"
              type="button"
              class="brand-pill"
              :class="{ active: selectedBrand === b.slug }"
              @click="selectBrand(b.slug)"
            >
              {{ b.name }}
            </button>
          </div>
        </div>

        <!-- Model Selector -->
        <div class="mb-5">
          <label class="d-block text-subtitle-2 font-weight-bold text-navy mb-2">2. موديل وسعة الجهاز</label>
          <v-select
            v-model="selectedModelId"
            :items="models"
            item-title="displayName"
            item-value="id"
            label="اختر موديل الجهاز..."
            variant="outlined"
            density="comfortable"
            :loading="loadingModels"
            :disabled="!models.length"
            no-data-text="لا تتوفر موديلات لهذه العلامة حالياً"
          />
        </div>

        <!-- Screen Condition -->
        <div class="mb-5">
          <label class="d-block text-subtitle-2 font-weight-bold text-navy mb-2">3. حالة الشاشة</label>
          <div class="condition-options">
            <label
              v-for="c in screenConditions"
              :key="c.value"
              class="condition-box"
              :class="{ selected: screenCondition === c.value }"
            >
              <input type="radio" v-model="screenCondition" :value="c.value" class="sr-only" />
              <div class="condition-title font-weight-bold">{{ c.title }}</div>
              <div class="condition-desc text-caption text-grey-darken-1">{{ c.desc }}</div>
            </label>
          </div>
        </div>

        <!-- Body Condition -->
        <div class="mb-5">
          <label class="d-block text-subtitle-2 font-weight-bold text-navy mb-2">4. حالة الهيكل الخارجي</label>
          <div class="condition-options">
            <label
              v-for="b in bodyConditions"
              :key="b.value"
              class="condition-box"
              :class="{ selected: bodyCondition === b.value }"
            >
              <input type="radio" v-model="bodyCondition" :value="b.value" class="sr-only" />
              <div class="condition-title font-weight-bold">{{ b.title }}</div>
              <div class="condition-desc text-caption text-grey-darken-1">{{ b.desc }}</div>
            </label>
          </div>
        </div>

        <!-- Customer Phone -->
        <div class="mb-6">
          <label class="d-block text-subtitle-2 font-weight-bold text-navy mb-2">5. رقم الجوال للتواصل وحفظ العرض</label>
          <v-text-field
            v-model="customerPhone"
            placeholder="0501234567"
            variant="outlined"
            density="comfortable"
            dir="ltr"
            prepend-inner-icon="mdi-phone"
            hint="سيرسل رمز التقييم عبر رسالة نصية SMS"
            persistent-hint
          />
        </div>

        <v-alert v-if="error" type="error" variant="tonal" class="mb-4" closable>{{ error }}</v-alert>

        <v-btn
          color="#D4070E"
          size="large"
          block
          class="text-white font-weight-black rounded-0"
          :loading="calculating"
          :disabled="!selectedModelId || !customerPhone"
          @click="calculateEstimate"
        >
          احسب القيمة التقديرية فوراً
        </v-btn>
      </section>

      <!-- Estimate Result Card -->
      <aside class="result-sidebar">
        <div v-if="quote" class="quote-card jarir-card bg-white pa-6 border">
          <div class="d-flex justify-space-between align-center mb-4 pb-3 border-b">
            <span class="text-caption text-grey-darken-1 font-weight-bold">عرض تقييم استبدال رقم</span>
            <strong class="font-mono text-navy" dir="ltr">{{ quote.quote_number }}</strong>
          </div>

          <div class="value-display text-center py-6 px-4 bg-grey-lighten-5 border mb-4">
            <div class="text-caption text-grey-darken-1 mb-1">القيمة التقديرية لجهازك:</div>
            <div class="text-h3 font-weight-black text-jarir-red mb-1">
              {{ quote.estimated_value }} <span class="text-h6 font-weight-bold">ر.س</span>
            </div>
            <div class="text-caption text-grey-darken-2">شامل ضريبة القيمة المضافة ومستحق كقسيمة شراء فورية</div>
          </div>

          <div class="quote-specs mb-4 text-body-2">
            <div class="d-flex justify-space-between py-1 border-b">
              <span class="text-grey-darken-1">الجهاز:</span>
              <strong class="text-navy">{{ quote.model_name }}</strong>
            </div>
            <div class="d-flex justify-space-between py-1 border-b">
              <span class="text-grey-darken-1">حالة الشاشة:</span>
              <span>{{ quote.screen_condition_display }}</span>
            </div>
            <div class="d-flex justify-space-between py-1 border-b">
              <span class="text-grey-darken-1">حالة الهيكل:</span>
              <span>{{ quote.body_condition_display }}</span>
            </div>
            <div class="d-flex justify-space-between py-1 border-b">
              <span class="text-grey-darken-1">تاريخ انتهاء العرض:</span>
              <strong class="text-navy" dir="ltr">{{ quote.expires_at ? new Date(quote.expires_at).toLocaleDateString('ar-SA') : '7 أيام' }}</strong>
            </div>
          </div>

          <div class="barcode-box text-center pa-3 bg-grey-lighten-4 border mb-4">
            <v-icon size="48" color="#1A2330">mdi-barcode</v-icon>
            <div class="font-mono text-caption mt-1" dir="ltr">{{ quote.quote_number }}</div>
          </div>

          <v-btn
            to="/branches"
            color="#1A2330"
            variant="flat"
            block
            class="text-white font-weight-bold rounded-0 mb-2"
          >
            عرض أقرب معرض مِداد إليك
          </v-btn>
          <p class="text-caption text-grey-darken-1 text-center mb-0">
            * السعر نهائي بعد الفحص الفني لجهازك في قسم خدمة العملاء بالمعرض.
          </p>
        </div>

        <div v-else class="info-card jarir-card bg-white pa-6 border">
          <h3 class="text-subtitle-1 font-weight-black text-navy mb-3">شروط وأحكام الاستبدال</h3>
          <ul class="text-body-2 text-grey-darken-2 pr-4 mb-4 lh-relaxed">
            <li>يجب إيقاف تشغيل ميزة العثور على جهازي (Find My iPhone / Google FRP) قبل الفحص.</li>
            <li>يجب عمل نسخة احتياطية لبياناتك الشخصية ومسح الجهاز تماماً.</li>
            <li>يشترط إبراز الهوية الوطنية أو الإقامة سارية المفعول لصاحب الجهاز.</li>
            <li>تُمنح القسيمة كخصم فوري على الفاتورة في أي معرض من معارض مِداد.</li>
          </ul>
          <v-divider class="my-4" />
          <div class="d-flex align-center gap-2 text-caption text-grey-darken-1">
            <v-icon size="20" color="#059669">mdi-shield-check</v-icon>
            <span>خدمة مضمونة وموثقة من متجر مِداد</span>
          </div>
        </div>
      </aside>
    </div>
  </main>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { tradeInApi } from '@/api'

const brands = [
  { name: 'Apple أبل', slug: 'apple' },
  { name: 'Samsung سامسونج', slug: 'samsung' },
  { name: 'Huawei هواوي', slug: 'huawei' },
]

const screenConditions = [
  { value: 'flawless', title: 'سليمة تماماً كالجديدة', desc: 'لا توجد أي خدوش أو كسر أو بقع ضوئية' },
  { value: 'scratches', title: 'خدوش سطحية خفيفة', desc: 'خدوش طفيفة لا تؤثر على وضوح الرؤية واللمس' },
  { value: 'cracked', title: 'شاشة مكسورة أو متضررة', desc: 'شروخ أو كسر أو عطل في البيكسلات أو اللمس' },
]

const bodyConditions = [
  { value: 'flawless', title: 'هيكل سليم ممتاز', desc: 'بدون أي انبعاج أو صدمات أو تقشير' },
  { value: 'minor_wear', title: 'استخدام خفيف عادي', desc: 'احتكاك سطحي أو علامات طفيفة بالزوايا' },
  { value: 'dents', title: 'صدمات أو خدوش عميقة', desc: 'انبعاج بالهيكل أو ضربات قوية في الأطراف' },
]

const selectedBrand = ref('apple')
const models = ref([])
const loadingModels = ref(false)
const selectedModelId = ref(null)
const screenCondition = ref('flawless')
const bodyCondition = ref('flawless')
const customerPhone = ref('')
const calculating = ref(false)
const quote = ref(null)
const error = ref('')

async function loadModels(brandSlug) {
  loadingModels.value = true
  selectedModelId.value = null
  try {
    const res = await tradeInApi.getModels({ brand: brandSlug })
    const items = res.data?.results || res.data || []
    models.value = items.map(m => ({
      ...m,
      displayName: `${m.name} (${m.storage_capacity}) — يبدأ من ${m.base_value} ر.س`,
    }))
    if (models.value.length) {
      selectedModelId.value = models.value[0].id
    }
  } catch (err) {
    console.error('Failed to load trade-in models', err)
    models.value = [
      { id: 1, displayName: 'iPhone 15 Pro Max (256 GB) — يبدأ من 2,800 ر.س' },
      { id: 2, displayName: 'iPhone 14 Pro (128 GB) — يبدأ من 1,900 ر.س' },
    ]
    selectedModelId.value = 1
  } finally {
    loadingModels.value = false
  }
}

function selectBrand(slug) {
  selectedBrand.value = slug
  loadModels(slug)
}

async function calculateEstimate() {
  if (!selectedModelId.value || !customerPhone.value) return
  calculating.value = true
  error.value = ''
  try {
    const res = await tradeInApi.estimate({
      model_id: selectedModelId.value,
      screen_condition: screenCondition.value,
      body_condition: bodyCondition.value,
      customer_phone: customerPhone.value,
    })
    quote.value = res.data
  } catch (err) {
    console.error('Failed to calculate estimate', err)
    error.value = err.response?.data?.detail || 'حدث خطأ أثناء احتساب القيمة. يرجى المحاولة مجدداً.'
  } finally {
    calculating.value = false
  }
}

onMounted(() => {
  loadModels(selectedBrand.value)
})
</script>

<style scoped>
.trade-in-page {
  max-width: 1200px;
}
.breadcrumbs {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #64748b;
}
.breadcrumbs a {
  color: #64748b;
  text-decoration: none;
}
.breadcrumbs a:hover {
  color: #D4070E;
}
.bg-navy {
  background-color: #1A2330 !important;
}
.bg-jarir-red {
  background-color: #D4070E !important;
}
.text-jarir-red {
  color: #D4070E !important;
}
.text-navy {
  color: #1A2330 !important;
}
.max-w-700 {
  max-width: 700px;
}
.steps-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 16px;
}
.step-card {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  background: #ffffff;
  padding: 18px 20px;
  border: 1px solid #e2e8f0;
}
.step-number {
  width: 38px;
  height: 38px;
  background-color: #f1f5f9;
  color: #1A2330;
  font-weight: 900;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
  border: 1px solid #cbd5e1;
}
.trade-in-grid {
  display: grid;
  grid-template-columns: 1.6fr 1fr;
  gap: 24px;
}
@media (max-width: 960px) {
  .trade-in-grid {
    grid-template-columns: 1fr;
  }
}
.brand-pill {
  padding: 8px 18px;
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #1A2330;
  font-weight: 700;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s ease;
}
.brand-pill.active {
  background: #1A2330;
  color: #ffffff;
  border-color: #1A2330;
}
.condition-options {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 10px;
}
.condition-box {
  border: 1px solid #cbd5e1;
  padding: 12px 14px;
  cursor: pointer;
  background: #f8fafc;
  transition: all 0.2s ease;
  display: block;
}
.condition-box.selected {
  border-color: #D4070E;
  background: #fff5f5;
}
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  border: 0;
}
.lh-relaxed {
  line-height: 1.8;
}
</style>
