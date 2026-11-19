<template>
  <main v-if="product" class="site-container product-page py-6">
    <!-- Breadcrumb -->
    <nav class="breadcrumbs d-flex flex-wrap align-center gap-1 text-caption text-grey-darken-1 mb-4" aria-label="مسار التصفح">
      <router-link to="/" class="text-decoration-none text-grey-darken-1">الرئيسية</router-link>
      <v-icon size="14">mdi-chevron-left</v-icon>
      <router-link :to="`/category/${product.category_slug || 'all'}`" class="text-decoration-none text-grey-darken-1">
        {{ product.category?.name || product.category_name || 'المنتجات' }}
      </router-link>
      <v-icon size="14">mdi-chevron-left</v-icon>
      <span class="text-navy font-weight-bold">{{ product.name }}</span>
    </nav>

    <!-- Main Product Layout Grid -->
    <section class="product-layout mb-8">
      <!-- Column 1: Image Gallery & Lightbox -->
      <div class="product-gallery">
        <div class="main-photo jarir-card bg-white position-relative overflow-hidden cursor-pointer" @click="showLightbox = true">
          <span v-if="discountPercent" class="discount-label">خصم {{ discountPercent }}٪</span>
          <v-img
            :src="activeImage || product.primary_image || '/assets/placeholder-product.svg'"
            :alt="product.name"
            contain
            height="430"
          />
          <div class="zoom-hint">
            <v-icon size="18">mdi-magnify-plus-outline</v-icon>
            <span class="text-caption">انقر للتكبير</span>
          </div>
        </div>

        <!-- Thumbnails Row -->
        <div v-if="images.length > 1" class="thumbnail-row mt-3 d-flex gap-2 overflow-x-auto">
          <button
            v-for="img in images"
            :key="img"
            type="button"
            class="thumbnail-btn jarir-card pa-1"
            :class="{ active: activeImage === img }"
            @click="activeImage = img"
          >
            <img :src="img" :alt="product.name" class="thumb-img" />
          </button>
        </div>
      </div>

      <!-- Column 2: Product Summary, Variants, Actions -->
      <div class="product-summary">
        <!-- Top bar: Brand link, wishlist, compare -->
        <div class="product-summary-top d-flex justify-space-between align-center mb-2">
          <router-link
            v-if="product.brand_name || product.brand?.slug"
            :to="`/brand/${product.brand?.slug || product.brand_name?.toLowerCase()}`"
            class="brand-badge text-caption font-weight-bold text-navy text-decoration-none"
          >
            <v-icon size="14" color="#1A2330">mdi-tag-outline</v-icon>
            {{ product.brand_name || product.brand?.name }}
          </router-link>
          <span v-else></span>

          <div class="d-flex align-center gap-2">
            <!-- Compare Toggle Button -->
            <button
              class="action-icon-pill text-caption d-flex align-center gap-1"
              :class="{ active: compared }"
              type="button"
              @click="compareStore.toggle(currentDisplayProduct)"
            >
              <v-icon size="16">mdi-scale-balance</v-icon>
              {{ compared ? 'تمت إضافته للمقارنة' : 'مقارنة' }}
            </button>

            <!-- Wishlist Toggle Button -->
            <button
              class="action-icon-pill text-caption d-flex align-center gap-1"
              :class="{ active: saved }"
              type="button"
              @click="wishlistStore.toggle(currentDisplayProduct)"
            >
              <v-icon size="16">{{ saved ? 'mdi-heart' : 'mdi-heart-outline' }}</v-icon>
              {{ saved ? 'في المفضلة' : 'حفظ' }}
            </button>
          </div>
        </div>

        <!-- Title -->
        <h1 class="product-title text-h5 font-weight-black text-navy mb-2">{{ product.name }}</h1>

        <!-- SKU & Rating line -->
        <div class="d-flex flex-wrap align-center gap-3 text-caption text-grey mb-3">
          <span v-if="selectedVariant?.sku || product.sku">
            رقم الصنف: <strong>{{ selectedVariant?.sku || product.sku }}</strong>
          </span>
          <span class="separator">•</span>
          <div class="d-flex align-center gap-1">
            <v-icon size="15" color="#eab308">mdi-star</v-icon>
            <span class="font-weight-bold text-navy">{{ Number(product.rating_cache || 0).toFixed(1) }}</span>
            <span>({{ product.reviews_count_cache || 0 }} تقييم)</span>
          </div>
        </div>

        <!-- Pricing Line -->
        <div class="pricing-area jarir-card bg-grey-lighten-5 pa-4 mb-4">
          <div class="d-flex align-baseline gap-3">
            <strong class="text-h4 font-weight-black text-jarir-red">
              {{ formatPrice(currentPrice) }}
            </strong>
            <del v-if="product.compare_at_price" class="text-body-1 text-grey">
              {{ formatPrice(product.compare_at_price) }}
            </del>
          </div>
          <div class="text-caption text-grey-darken-1 mt-1">
            شامل ضريبة القيمة المضافة 15% (فاتورة ضريبية رسمية متوافقة مع هيئة الزكاة والضريبة والجمارك)
          </div>
          <div v-if="discountPercent" class="saving-chip text-caption font-weight-bold text-success mt-2">
            <v-icon size="14" color="#059669">mdi-tag-check</v-icon>
            وفّر {{ formatPrice(Number(product.compare_at_price) - Number(currentPrice)) }} ({{ discountPercent }}%)
          </div>

          <!-- Installment Preview Badge (Tamara & Tabby) -->
          <div class="installments-preview mt-3 pt-3 border-t d-flex flex-wrap align-center gap-2">
            <span class="text-caption text-grey-darken-2">أو قسّمها على 4 دفعات بقيمة:</span>
            <strong class="text-caption font-weight-black text-navy">
              {{ formatPrice(Math.round((Number(currentPrice) / 4) * 100) / 100) }} / شهر
            </strong>
            <span class="text-caption text-grey">بدون فوائد وبدون رسوم عبر تابي أو تمارا</span>
          </div>
        </div>

        <!-- Variant Selector Component -->
        <VariantSelector
          v-if="product.variants && product.variants.length > 0"
          :variants="product.variants"
          v-model="selectedVariant"
        />

        <!-- Warranty Plan Options (Jarir Warranty Protection) -->
        <div class="warranty-selector mb-4">
          <div class="text-caption font-weight-black text-navy mb-2">برنامج حماية وضمان جرير:</div>
          <div class="d-flex flex-column gap-2">
            <label class="warranty-option d-flex align-center gap-2 jarir-card pa-3 cursor-pointer" :class="{ selected: selectedWarranty === 'standard' }">
              <input type="radio" value="standard" v-model="selectedWarranty" />
              <div class="flex-1">
                <div class="d-flex justify-space-between">
                  <strong class="text-caption font-weight-bold text-navy">ضمان جرير 24 شهراً المصنعي</strong>
                  <span class="text-caption text-success font-weight-bold">مشمول مجاناً</span>
                </div>
                <div class="text-caption text-grey">صيانة معتمدة وقطع غيار أصلية عبر مراكز صيانة جرير في المملكة.</div>
              </div>
            </label>

            <label class="warranty-option d-flex align-center gap-2 jarir-card pa-3 cursor-pointer" :class="{ selected: selectedWarranty === 'extended' }">
              <input type="radio" value="extended" v-model="selectedWarranty" />
              <div class="flex-1">
                <div class="d-flex justify-space-between">
                  <strong class="text-caption font-weight-bold text-navy">حماية جرير بلس (+سنة إضافية + ضد الكسر العرضي)</strong>
                  <span class="text-caption text-navy font-weight-bold">+ 149 ر.س</span>
                </div>
                <div class="text-caption text-grey">تغطية الأضرار العرضية وتمديد الضمان حتى 3 سنوات كاملة.</div>
              </div>
            </label>
          </div>
        </div>

        <!-- Stock Status & Quantity -->
        <div class="stock-status-box mb-4">
          <div v-if="isInStock" class="stock-available d-flex align-center gap-2 text-success font-weight-bold text-body-2 mb-2">
            <v-icon size="18" color="#059669">mdi-check-circle</v-icon>
            متوفر في المستودع والمعارض (الكمية المتاحة: {{ availableStock }})
          </div>
          <div v-else class="stock-unavailable d-flex align-center gap-2 text-error font-weight-bold text-body-2 mb-2">
            <v-icon size="18" color="#dc2626">mdi-close-circle</v-icon>
            نفدت الكمية من المستودع حالياً
          </div>

          <!-- Branch Availability Check Link -->
          <div class="branch-check-link mb-3">
            <button
              type="button"
              class="text-caption font-weight-bold text-navy check-branches-btn d-inline-flex align-center gap-1"
              @click="showBranchModal = true"
            >
              <v-icon size="16" color="#D4070E">mdi-store-search-outline</v-icon>
              <span>تحقق من التوفر في معارض جرير القريبة منك (67 فرعاً)</span>
            </button>
          </div>

          <!-- Quantity Row (if in stock) -->
          <div v-if="isInStock" class="d-flex align-center gap-4 mb-4">
            <span class="text-caption font-weight-bold text-navy">الكمية:</span>
            <div class="quantity-control d-flex align-center jarir-card">
              <button
                type="button"
                class="qty-btn"
                :disabled="quantity <= 1"
                @click="quantity--"
              >
                −
              </button>
              <span class="qty-num font-weight-bold px-4">{{ quantity }}</span>
              <button
                type="button"
                class="qty-btn"
                :disabled="quantity >= availableStock"
                @click="quantity++"
              >
                +
              </button>
            </div>
          </div>
        </div>

        <!-- Call to Action Buttons -->
        <div class="actions-group mb-6">
          <v-btn
            v-if="isInStock"
            color="#D4070E"
            size="large"
            block
            class="font-weight-bold text-body-1 py-4 mb-2 shadow-sm"
            prepend-icon="mdi-cart-plus"
            @click="addToCart"
          >
            أضف إلى السلة
          </v-btn>

          <!-- Out of stock notify button -->
          <v-btn
            v-else
            color="#1A2330"
            size="large"
            block
            variant="flat"
            class="font-weight-bold text-body-1 py-4 mb-2"
            prepend-icon="mdi-bell-ring-outline"
            @click="showNotifyDialog = true"
          >
            أعلمني عند التوفر
          </v-btn>
        </div>

        <!-- Value Guarantees Box -->
        <div class="guarantees-card jarir-card bg-grey-lighten-5 pa-4 d-flex flex-column gap-3">
          <div class="d-flex align-center gap-3">
            <v-icon size="22" color="#D4070E">mdi-truck-fast-outline</v-icon>
            <div>
              <strong class="text-caption font-weight-bold text-navy d-block">شحن سريع لجميع مدن المملكة</strong>
              <span class="text-caption text-grey">توصيل خلال 1-3 أيام عمل مع إمكانية التتبع المباشر.</span>
            </div>
          </div>
          <div class="d-flex align-center gap-3 border-t pt-2">
            <v-icon size="22" color="#D4070E">mdi-storefront-outline</v-icon>
            <div>
              <strong class="text-caption font-weight-bold text-navy d-block">استلام مجاني من المعرض (Click & Collect)</strong>
              <span class="text-caption text-grey">جاهز للاستلام خلال ساعتين من أقرب معرض من بين 67 فرعاً.</span>
            </div>
          </div>
          <div class="d-flex align-center gap-3 border-t pt-2">
            <v-icon size="22" color="#D4070E">mdi-keyboard-return</v-icon>
            <div>
              <strong class="text-caption font-weight-bold text-navy d-block">إرجاع واستبدال ميسّر</strong>
              <span class="text-caption text-grey">إمكانية الإرجاع خلال 3 أيام والاستبدال خلال 7 أيام من الاستلام.</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Book Metadata Section (if book item) -->
    <section v-if="isBook" class="book-metadata-section jarir-card bg-white pa-6 mb-8">
      <div class="d-flex flex-column flex-sm-row justify-space-between align-sm-center mb-4 pb-2 border-b">
        <h2 class="text-h6 font-weight-black text-navy mb-1">
          <v-icon size="22" color="#D4070E" class="me-1">mdi-book-open-page-variant</v-icon>
          بطاقة معلومات الكتاب والنشر
        </h2>
        <v-btn
          v-if="bookMetadata.sample_pdf_url"
          color="#1A2330"
          variant="outlined"
          size="small"
          prepend-icon="mdi-file-pdf-box"
          :href="bookMetadata.sample_pdf_url"
          target="_blank"
        >
          تصفح عينة مجانية (PDF)
        </v-btn>
      </div>

      <div class="book-details-grid">
        <div class="detail-item">
          <span class="label">المؤلف:</span>
          <span class="value font-weight-bold">{{ bookMetadata.author || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">دار النشر:</span>
          <span class="value">{{ bookMetadata.publisher || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">رقم الإيداع الدولي (ISBN):</span>
          <span class="value font-mono">{{ bookMetadata.isbn || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">عدد الصفحات:</span>
          <span class="value">{{ bookMetadata.pages_count ? `${bookMetadata.pages_count} صفحة` : '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">سنة النشر:</span>
          <span class="value">{{ bookMetadata.publish_year || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">نوع الغلاف:</span>
          <span class="value">{{ bookMetadata.cover_type || 'غلاف عادي' }}</span>
        </div>
      </div>
    </section>

    <!-- Product Description & Specifications Grid -->
    <section class="product-details-section jarir-card bg-white pa-6 mb-8">
      <div class="product-details-grid">
        <!-- Description -->
        <div class="desc-col pe-md-6 border-md-l">
          <h2 class="text-h6 font-weight-black text-navy mb-3">وصف المنتج</h2>
          <div class="product-body text-body-2 text-grey-darken-3 lh-relaxed" v-if="product.description">
            {{ product.description }}
          </div>
          <p v-else class="text-grey text-caption">لا يتوفر وصف نصي إضافي لهذا المنتج.</p>
        </div>

        <!-- Specifications Table -->
        <div class="specs-col ps-md-6">
          <h2 class="text-h6 font-weight-black text-navy mb-3">المواصفات الفنية</h2>
          <table class="specs-table w-100" v-if="specifications.length > 0">
            <tbody>
              <tr v-for="[key, val] in specifications" :key="key">
                <th class="text-caption text-grey-darken-1 font-weight-medium py-2 pe-3 border-b">{{ key }}</th>
                <td class="text-caption text-navy font-weight-bold py-2 border-b">{{ val }}</td>
              </tr>
            </tbody>
          </table>
          <p v-else class="text-grey text-caption">المواصفات الأساسية مطابقة للمعيار الرسمي من الشركة المصنعة.</p>
        </div>
      </div>
    </section>

    <!-- Customer Reviews & Q&A Section -->
    <ProductReviewsSection
      :product-slug="product.slug"
      :initial-rating="product.rating_cache"
      :initial-reviews-count="product.reviews_count_cache"
    />

    <!-- Related Products Section -->
    <section v-if="relatedProducts.length > 0" class="related-section mt-10">
      <div class="d-flex justify-space-between align-center mb-4">
        <h2 class="text-h6 font-weight-black text-navy mb-0">منتجات مشابهة قد تعجبك</h2>
        <router-link
          :to="`/category/${product.category_slug || 'all'}`"
          class="text-caption font-weight-bold text-jarir-red text-decoration-none"
        >
          عرض المزيد
        </router-link>
      </div>
      <ProductGrid :products="relatedProducts" />
    </section>

    <!-- Image Lightbox Modal -->
    <v-dialog v-model="showLightbox" max-width="800">
      <div class="lightbox-content bg-white pa-4 jarir-card position-relative text-center">
        <v-btn
          icon="mdi-close"
          variant="text"
          class="close-lightbox-btn"
          @click="showLightbox = false"
        />
        <img
          :src="activeImage || product.primary_image"
          :alt="product.name"
          class="lightbox-img"
        />
      </div>
    </v-dialog>

    <!-- Notify Me Dialog -->
    <v-dialog v-model="showNotifyDialog" max-width="460">
      <div class="jarir-card bg-white pa-6">
        <div class="d-flex justify-space-between align-center mb-3">
          <h3 class="text-subtitle-1 font-weight-black text-navy mb-0">أعلمني عند توفر المنتج</h3>
          <v-btn icon="mdi-close" variant="text" size="small" @click="showNotifyDialog = false" />
        </div>
        <p class="text-caption text-grey-darken-1 mb-4">
          أدخل بريدك الإلكتروني أو رقم هاتفك وسنرسل لك إشعاراً فورياً عند وصول شحنة جديدة إلى المخازن.
        </p>
        <v-text-field
          v-model="notifyContact"
          label="البريد الإلكتروني أو رقم الجوال"
          placeholder="05xxxxxxx أو email@example.com"
          density="compact"
          variant="outlined"
          class="mb-3"
        />
        <v-btn
          block
          color="#D4070E"
          size="large"
          class="font-weight-bold"
          :disabled="!notifyContact"
          @click="submitNotifyRequest"
        >
          تأكيد التنبيه
        </v-btn>
      </div>
    </v-dialog>

    <!-- Branch Availability Modal -->
    <BranchAvailabilityModal
      v-model="showBranchModal"
      :product-id="product.id"
      :product-name="product.name"
    />

    <v-snackbar v-model="addedSnack" color="success" timeout="2500">
      تمت إضافة المنتج إلى سلة التسوق بنجاح
    </v-snackbar>
  </main>

  <v-container v-else-if="loading" class="site-container py-8">
    <v-skeleton-loader type="image, article, table" />
  </v-container>

  <v-container v-else class="site-container py-8">
    <v-alert type="warning" variant="tonal">
      لم يتم العثور على المنتج المطلوب.
      <router-link to="/">العودة إلى الصفحة الرئيسية</router-link>
    </v-alert>
  </v-container>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { catalogApi } from '@/api'
import ProductGrid from '@/components/catalog/ProductGrid.vue'
import VariantSelector from '@/components/catalog/VariantSelector.vue'
import ProductReviewsSection from '@/components/catalog/ProductReviewsSection.vue'
import BranchAvailabilityModal from '@/components/catalog/BranchAvailabilityModal.vue'
import { useCatalogStore } from '@/stores/catalog'
import { useCartStore } from '@/stores/cart'
import { useWishlistStore } from '@/stores/wishlist'
import { useCompareStore } from '@/stores/compare'
import { formatCurrency } from '@/utils/currency'

const route = useRoute()
const catalogStore = useCatalogStore()
const cartStore = useCartStore()
const wishlistStore = useWishlistStore()
const compareStore = useCompareStore()

const quantity = ref(1)
const activeImage = ref('')
const relatedProducts = ref([])
const loadingRelated = ref(false)
const addedSnack = ref(false)
const showLightbox = ref(false)
const showNotifyDialog = ref(false)
const showBranchModal = ref(false)
const notifyContact = ref('')
const selectedVariant = ref(null)
const selectedWarranty = ref('standard')

const product = computed(() => catalogStore.currentProduct)
const loading = computed(() => catalogStore.loading)

const images = computed(() => {
  const gallery = (product.value?.images || []).map((img) => img.image).filter(Boolean)
  const source = gallery.length ? gallery : [product.value?.primary_image].filter(Boolean)
  return [...new Set(source)]
})

const currentPrice = computed(() => {
  if (selectedVariant.value?.price) {
    return selectedVariant.value.price
  }
  return product.value?.price || 0
})

const discountPercent = computed(() => {
  const oldPrice = Number(product.value?.compare_at_price)
  const price = Number(currentPrice.value)
  return oldPrice > price ? Math.round(((oldPrice - price) / oldPrice) * 100) : 0
})

const isBook = computed(() => {
  return product.value?.item_type === 'book' || Boolean(product.value?.book_metadata)
})

const bookMetadata = computed(() => product.value?.book_metadata || {})

const specifications = computed(() => {
  const attrs = { ...(product.value?.attributes || {}) }
  if (selectedVariant.value?.attributes) {
    Object.assign(attrs, selectedVariant.value.attributes)
  }
  return Object.entries(attrs)
})

const currentDisplayProduct = computed(() => {
  if (!product.value) return null
  return {
    ...product.value,
    price: currentPrice.value,
    primary_image: activeImage.value || product.value.primary_image,
    sku: selectedVariant.value?.sku || product.value.sku,
  }
})

const saved = computed(() => product.value && wishlistStore.has(product.value.id))
const compared = computed(() => product.value && compareStore.has(product.value.id))

const availableStock = computed(() => {
  if (selectedVariant.value?.stock_quantity !== undefined) {
    return selectedVariant.value.stock_quantity
  }
  return product.value?.stock_quantity || 0
})

const isInStock = computed(() => {
  return availableStock.value > 0 && product.value?.is_in_stock !== false
})

function formatPrice(val) {
  return formatCurrency(val, catalogStore.storeSettings?.currency)
}

async function loadProduct(slug) {
  quantity.value = 1
  relatedProducts.value = []
  selectedVariant.value = null
  selectedWarranty.value = 'standard'
  await catalogStore.fetchProduct(slug)
  activeImage.value = images.value[0] || ''

  if (product.value?.category_slug) {
    loadingRelated.value = true
    try {
      const { data } = await catalogApi.getProducts({ category: product.value.category_slug })
      relatedProducts.value = (data.results ?? data).filter((item) => item.id !== product.value.id).slice(0, 4)
    } catch {
      relatedProducts.value = []
    } finally {
      loadingRelated.value = false
    }
  }
}

function addToCart() {
  if (!isInStock.value || quantity.value > availableStock.value) return
  const itemToAdd = {
    ...currentDisplayProduct.value,
    variant_id: selectedVariant.value?.id,
    warranty: selectedWarranty.value,
  }
  cartStore.addItem(itemToAdd, quantity.value)
  addedSnack.value = true
  quantity.value = 1
}

function submitNotifyRequest() {
  showNotifyDialog.value = false
  notifyContact.value = ''
  addedSnack.value = true
}

watch(() => route.params.slug, (slug) => {
  if (slug) loadProduct(String(slug))
}, { immediate: true })
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
}

.product-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(360px, 0.9fr);
  gap: 36px;
  align-items: start;
}

.main-photo {
  border: 1px solid #e5e7eb;
  padding: 20px;
  display: grid;
  place-items: center;
}

.zoom-hint {
  position: absolute;
  bottom: 10px;
  inset-inline-end: 12px;
  background: rgba(255, 255, 255, 0.9);
  padding: 4px 8px;
  border-radius: 4px;
  border: 1px solid #e5e7eb;
  display: flex;
  align-items: center;
  gap: 4px;
  color: #6b7280;
}

.discount-label {
  position: absolute;
  top: 14px;
  inset-inline-start: 14px;
  background: #D4070E;
  color: #ffffff;
  padding: 4px 8px;
  font-weight: 700;
  font-size: 0.8rem;
  border-radius: 2px;
  z-index: 1;
}

.thumbnail-btn {
  width: 72px;
  height: 72px;
  background: #ffffff;
  border: 1px solid #e5e7eb;
  cursor: pointer;
  display: grid;
  place-items: center;
  transition: all 0.15s ease;
}

.thumbnail-btn.active {
  border-color: #D4070E;
}

.thumb-img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.action-icon-pill {
  background: #f3f4f6;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 4px 10px;
  color: #4b5563;
  cursor: pointer;
  transition: all 0.15s ease;
}

.action-icon-pill:hover,
.action-icon-pill.active {
  background: #fee2e2;
  color: #D4070E;
  border-color: #fca5a5;
}

.quantity-control {
  border: 1px solid #d1d5db;
}

.qty-btn {
  width: 36px;
  height: 36px;
  background: #f9fafb;
  border: none;
  font-size: 1.1rem;
  cursor: pointer;
}

.qty-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.warranty-option {
  border: 1px solid #e5e7eb;
  transition: all 0.15s ease;
}

.warranty-option.selected {
  border-color: #D4070E;
  background: #fffafa;
}

.book-details-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}
@media (min-width: 768px) {
  .book-details-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

.detail-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.detail-item .label {
  font-size: 0.75rem;
  color: #6b7280;
}
.detail-item .value {
  font-size: 0.85rem;
  color: #1A2330;
}

.product-details-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 24px;
}
@media (min-width: 768px) {
  .product-details-grid {
    grid-template-columns: 1fr 1fr;
  }
}

.specs-table th {
  width: 40%;
  text-align: right;
}

.close-lightbox-btn {
  position: absolute;
  top: 8px;
  inset-inline-end: 8px;
}

.lightbox-img {
  max-width: 100%;
  max-height: 70vh;
  object-fit: contain;
}

@media (max-width: 768px) {
  .product-layout {
    grid-template-columns: 1fr;
    gap: 20px;
  }
  .main-photo {
    min-height: 300px;
  }
}
</style>
