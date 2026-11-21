<template>
  <footer class="store-footer">
    <!-- Value Propositions Bar -->
    <div class="footer-benefits border-b py-6 bg-white">
      <div class="site-container d-grid benefits-grid">
        <div class="benefit-item d-flex align-center gap-3">
          <div class="benefit-icon bg-red-lighten-5">
            <v-icon color="#D4070E" size="26">mdi-truck-fast-outline</v-icon>
          </div>
          <div>
            <div class="font-weight-bold text-body-2 text-navy">شحن سريع ومجاني</div>
            <div class="text-caption text-grey">
              {{ isYemenMode ? 'توصيل موثوق وسريع لجميع المحافظات والمدن الرئيسية' : 'للطلبات المؤهلة فوق 200 ريال في كافة مدن المملكة' }}
            </div>
          </div>
        </div>

        <div class="benefit-item d-flex align-center gap-3">
          <div class="benefit-icon bg-blue-lighten-5">
            <v-icon color="#0096C7" size="26">mdi-shield-check-outline</v-icon>
          </div>
          <div>
            <div class="font-weight-bold text-body-2 text-navy">ضمان {{ storeName }} المعتمد</div>
            <div class="text-caption text-grey">
              صيانة شاملة وضمان أصلي على كافة الأجهزة
            </div>
          </div>
        </div>

        <div class="benefit-item d-flex align-center gap-3">
          <div class="benefit-icon bg-green-lighten-5">
            <v-icon color="#059669" size="26">mdi-credit-card-clock-outline</v-icon>
          </div>
          <div>
            <div class="font-weight-bold text-body-2 text-navy">تقسيط مريح وسهل</div>
            <div class="text-caption text-grey">قسّم فاتورتك على 4 دفعات بدون فوائد أو رسوم إضافية</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Main Footer Links & Newsletter -->
    <div class="site-container py-10">
      <div class="footer-grid">
        <!-- Brand & Newsletter -->
        <div class="footer-brand-col">
          <div class="d-flex align-center ga-2 mb-3">
            <img :src="storeLogo" :alt="storeName" height="34" style="max-width: 120px; object-fit: contain;" />
            <div>
              <div class="font-weight-black text-body-1 text-white">{{ storeName }}</div>
              <div class="text-caption text-midad-cyan font-weight-bold">{{ storeTagline }}</div>
            </div>
          </div>
          <p class="text-caption text-grey-lighten-1 mb-4 line-height-relaxed">
            {{ footerDescription }}
          </p>

          <!-- Newsletter Form -->
          <div class="newsletter-box">
            <div class="text-caption font-weight-bold text-white mb-2">اشترك في نشرتنا البريدية لتصلك العروض الحصرية:</div>
            <form @submit.prevent="subscribeNewsletter" class="d-flex ga-2">
              <input
                v-model="newsletterEmail"
                type="email"
                placeholder="أدخل بريدك الإلكتروني..."
                required
                class="newsletter-input"
              />
              <v-btn
                type="submit"
                color="#0096C7"
                size="small"
                class="jarir-btn-primary text-white font-weight-bold px-4"
                :loading="subscribing"
                elevation="0"
              >
                اشتراك
              </v-btn>
            </form>
            <div v-if="newsletterMessage" class="text-caption text-success mt-1">
              {{ newsletterMessage }}
            </div>
          </div>
        </div>

        <!-- Customer Service Links -->
        <div class="footer-links-col">
          <h3 class="footer-heading text-white text-body-2 font-weight-bold mb-3">خدمة العملاء</h3>
          <ul class="footer-list">
            <li><router-link to="/customer-care">الأسئلة الشائعة</router-link></li>
            <li><router-link to="/returns">سياسة الإرجاع والاستبدال</router-link></li>
            <li><router-link to="/warranty-repair">الضمان والصيانة (مداد كير)</router-link></li>
            <li><router-link to="/track">تتبع مسار شحنتك</router-link></li>
          </ul>
        </div>

        <!-- Jarir Services Links -->
        <div class="footer-links-col">
          <h3 class="footer-heading text-white text-body-2 font-weight-bold mb-3">خدمات {{ storeName }} المميزة</h3>
          <ul class="footer-list">
            <li v-if="!isYemenMode"><router-link to="/installments">خيارات التقسيط (تمارا وتابي)</router-link></li>
            <li><router-link to="/trade-in">خدمة تقييم واستبدال الأجهزة (Trade-In)</router-link></li>
            <li><router-link to="/account">بطاقة خصم {{ storeName }} (10% على الكتب والقرطاسية)</router-link></li>
            <li><router-link to="/business">مبيعات الشركات والمدارس (B2B)</router-link></li>
            <li><router-link to="/catalogue">الكتالوجات الدورية وعروض المواسم</router-link></li>
          </ul>
        </div>

        <!-- About Jarir & Compliance -->
        <div class="footer-links-col">
          <h3 class="footer-heading text-white text-body-2 font-weight-bold mb-3">عن {{ storeName }}</h3>
          <ul class="footer-list">
            <li><router-link to="/about">من نحن وتاريخ التأسيس</router-link></li>
            <li v-if="!isYemenMode"><a href="https://www.jarir.com/investor-relations" target="_blank" rel="noopener">علاقات المستثمرين (تداول: 4190)</a></li>
            <li><router-link to="/about">المسؤولية الاجتماعية</router-link></li>
            <li><router-link to="/customer-care">سياسة الخصوصية وحماية البيانات</router-link></li>
            <li><router-link to="/customer-care">الشروط والأحكام وحماية المستهلك</router-link></li>
          </ul>
        </div>
      </div>
    </div>

    <!-- Regulatory Compliance & Payment Badges -->
    <div class="footer-bottom py-6 border-t border-grey-darken-3 bg-navy-dark">
      <div class="site-container d-flex flex-column flex-md-row justify-space-between align-center gap-4 text-caption text-grey">
        <!-- Business Credentials -->
        <div v-if="!isYemenMode" class="compliance-info text-center text-md-start">
          <div>
            <span>شركة {{ storeName }} للتسويق — شركة مساهمة سعودية</span> |
            <span>{{ $t('footer.crNumber') }}</span> |
            <span>{{ $t('footer.vatNumber') }}</span>
          </div>
          <div class="mt-1 d-flex align-center justify-center justify-md-start gap-2">
            <v-icon size="16" color="#059669">mdi-check-decagram</v-icon>
            <span>{{ $t('footer.businessCenter') }} (رقم التوثيق: 0000014256)</span>
          </div>
        </div>
        <div v-else class="compliance-info text-center text-md-start">
          <span>{{ storeName }} للتجارة والتقنية — خدمة العملاء والتوصيل داخل الجمهورية اليمنية</span>
        </div>

        <!-- Payment methods icons -->
        <div class="payment-methods d-flex align-center gap-2 flex-wrap justify-center">
          <template v-if="!isYemenMode">
            <span class="payment-badge">مدى</span>
            <span class="payment-badge">Apple Pay</span>
            <span class="payment-badge">Visa</span>
            <span class="payment-badge">Mastercard</span>
            <span class="payment-badge">تمارا</span>
            <span class="payment-badge">تابي</span>
          </template>
          <template v-else>
            <span class="payment-badge">المحافظ الإلكترونية</span>
            <span class="payment-badge">التحويل البنكي / الصرافة</span>
          </template>
          <span class="payment-badge">الدفع عند الاستلام</span>
        </div>
      </div>

      <div class="site-container text-center text-caption text-grey-darken-1 mt-4">
        {{ $t('footer.rights') }}
      </div>
    </div>
  </footer>
</template>

<script setup>
import { computed, ref } from 'vue'
import { storeApi } from '@/api'
import { useCatalogStore } from '@/stores/catalog'

const catalogStore = useCatalogStore()
const storeName = computed(() => catalogStore.storeSettings?.store_name || 'مِداد')
const storeTagline = computed(() => catalogStore.storeSettings?.tagline || 'منبع المعرفة والتقنية')
const storeLogo = computed(() => catalogStore.storeSettings?.logo || '/assets/midad/logo-mark.svg')
const isYemenMode = computed(() => catalogStore.storeSettings?.operating_country === 'YE')
const footerDescription = computed(() => {
  if (catalogStore.storeSettings?.footer_description) {
    return catalogStore.storeSettings.footer_description
  }
  if (isYemenMode.value) {
    return 'المنصة الرائدة لتسوق الكتب، الأجهزة الإلكترونية الذكية، أجهزة الكمبيوتر، ومستلزمات المدارس والمكاتب بأعلى معايير الجودة والضمان.'
  }
  return 'المنصة السعودية الرائدة لتسوق الكتب، الأجهزة الإلكترونية الذكية، أجهزة الكمبيوتر، ومستلزمات المدارس والمكاتب بأعلى معايير الجودة والضمان.'
})

const newsletterEmail = ref('')
const subscribing = ref(false)
const newsletterMessage = ref('')

async function subscribeNewsletter() {
  if (!newsletterEmail.value) return
  subscribing.value = true
  newsletterMessage.value = ''
  try {
    await storeApi.subscribeToNewsletter(newsletterEmail.value)
    newsletterMessage.value = 'تم اشتراكك في النشرة البريدية بنجاح!'
    newsletterEmail.value = ''
  } catch (err) {
    newsletterMessage.value = err.userMessage || 'حدث خطأ، يرجى المحاولة لاحقاً.'
  } finally {
    subscribing.value = false
  }
}
</script>

<style scoped>
.store-footer {
  background: #141b24;
  color: #94a3b8;
  margin-top: auto;
}

.benefits-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 20px;
}
@media (min-width: 768px) {
  .benefits-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

.benefit-item {
  gap: 12px;
}

.benefit-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.text-navy {
  color: #1A2330;
}
.bg-navy-dark {
  background: #0d1218;
}

.footer-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 32px;
}
@media (min-width: 960px) {
  .footer-grid {
    grid-template-columns: 1.6fr 1fr 1fr 1fr;
  }
}

.footer-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.footer-list a {
  color: #94a3b8;
  text-decoration: none;
  font-size: 0.82rem;
  transition: color 0.15s ease;
}
.footer-list a:hover {
  color: #ffffff;
}

.newsletter-input {
  flex: 1;
  background: #1e293b;
  border: 1px solid #334155;
  border-radius: 4px;
  padding: 6px 12px;
  color: #ffffff;
  font-size: 0.82rem;
  outline: none;
}
.newsletter-input:focus {
  border-color: #0096C7;
}

.payment-badge {
  background: #1e293b;
  border: 1px solid #334155;
  color: #e2e8f0;
  padding: 3px 8px;
  border-radius: 3px;
  font-size: 0.72rem;
  font-weight: 700;
}

.text-jarir-red, .text-midad-cyan {
  color: #0096C7 !important;
}
</style>
