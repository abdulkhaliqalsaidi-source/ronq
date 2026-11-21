<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-5">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">المنتجات والأقسام والماركات</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          إضافة وتعديل المنتجات، الأسعار، المخزون، الصور، المتغيرات، الأقسام، والعلامات التجارية
        </p>
      </div>

      <v-btn
        color="#0D2240"
        class="text-white font-weight-bold"
        prepend-icon="mdi-plus"
        @click="openCreate"
      >
        {{ activeTab === 'products' ? 'إضافة منتج' : activeTab === 'categories' ? 'إضافة قسم' : 'إضافة علامة تجارية' }}
      </v-btn>
    </div>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <v-tabs v-model="activeTab" color="#0096C7" class="border-b">
        <v-tab value="products">المنتجات</v-tab>
        <v-tab value="categories">الأقسام</v-tab>
        <v-tab value="brands">العلامات التجارية</v-tab>
      </v-tabs>

      <!-- Filters for Products -->
      <div v-if="activeTab === 'products'" class="pa-4 border-b d-flex flex-wrap align-center ga-3">
        <v-text-field
          v-model="filters.search"
          placeholder="ابحث بالاسم أو SKU أو الباركود..."
          prepend-inner-icon="mdi-magnify"
          variant="outlined"
          density="compact"
          hide-details
          style="min-width: 240px; max-width: 340px;"
          @keyup.enter="loadProducts"
        />
        <v-select
          v-model="filters.category"
          :items="categoryOptions"
          label="كل الأقسام"
          variant="outlined"
          density="compact"
          hide-details
          clearable
          style="min-width: 180px; max-width: 220px;"
          @update:model-value="loadProducts"
        />
        <v-checkbox
          v-model="filters.lowStock"
          label="مخزون منخفض (≤ 5)"
          color="warning"
          density="compact"
          hide-details
          @update:model-value="loadProducts"
        />
        <v-btn variant="tonal" color="#0D2240" size="small" @click="loadProducts">بحث</v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#0096C7" />

      <!-- Products Table -->
      <v-table v-if="activeTab === 'products'" density="comfortable">
        <thead>
          <tr>
            <th class="text-right">المنتج</th>
            <th class="text-right">القسم</th>
            <th class="text-right">السعر</th>
            <th class="text-right">المخزون</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && products.length === 0">
            <td colspan="6" class="text-center text-grey py-8">لا توجد منتجات مطابقة</td>
          </tr>
          <tr v-for="p in products" :key="p.id">
            <td>
              <div class="d-flex align-center ga-3 py-1">
                <v-avatar size="42" rounded="md" class="border bg-grey-lighten-4">
                  <v-img v-if="p.images?.length" :src="p.images[0].image" cover />
                  <v-icon v-else color="grey">mdi-package-variant</v-icon>
                </v-avatar>
                <div>
                  <div class="font-weight-bold text-navy text-body-2">{{ p.name }}</div>
                  <div class="text-caption text-grey">{{ p.sku || p.slug }}</div>
                </div>
              </div>
            </td>
            <td class="text-caption">{{ p.category_name || '—' }}</td>
            <td>
              <div class="font-weight-bold text-navy">{{ p.price }}</div>
              <div v-if="p.compare_at_price" class="text-caption text-grey text-decoration-line-through">
                {{ p.compare_at_price }}
              </div>
            </td>
            <td>
              <v-chip
                size="x-small"
                :color="p.stock_quantity <= 5 ? 'error' : 'success'"
                variant="tonal"
              >
                {{ p.stock_quantity }}
              </v-chip>
            </td>
            <td>
              <v-chip size="x-small" :color="p.is_active ? 'success' : 'grey'" variant="tonal">
                {{ p.is_active ? 'نشط' : 'مخفي' }}
              </v-chip>
            </td>
            <td>
              <div class="d-flex align-center ga-1">
                <v-btn icon="mdi-pencil-outline" size="small" variant="text" color="primary" @click="openEditProduct(p)" />
                <v-btn icon="mdi-delete-outline" size="small" variant="text" color="error" @click="deleteRecord('products', p.id)" />
              </div>
            </td>
          </tr>
        </tbody>
      </v-table>

      <!-- Categories Table -->
      <v-table v-else-if="activeTab === 'categories'" density="comfortable">
        <thead>
          <tr>
            <th class="text-right">القسم</th>
            <th class="text-right">القسم الأب</th>
            <th class="text-right">الترتيب</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="c in categories" :key="c.id">
            <td>
              <div class="d-flex align-center ga-3 py-1">
                <v-avatar size="36" rounded="md" class="border bg-grey-lighten-4">
                  <v-img v-if="c.image || c.icon" :src="c.image || c.icon" contain />
                  <v-icon v-else size="20" color="primary">{{ c.icon_name || 'mdi-shape-outline' }}</v-icon>
                </v-avatar>
                <div>
                  <div class="font-weight-bold text-navy">{{ c.name }}</div>
                  <div v-if="c.icon_name" class="text-caption text-grey">{{ c.icon_name }}</div>
                </div>
              </div>
            </td>
            <td class="text-caption text-grey-darken-1">{{ c.parent_name || 'رئيسي' }}</td>
            <td>{{ c.sort_order }}</td>
            <td>
              <v-chip size="x-small" :color="c.is_active ? 'success' : 'grey'" variant="tonal">
                {{ c.is_active ? 'نشط' : 'مخفي' }}
              </v-chip>
            </td>
            <td>
              <div class="d-flex align-center ga-1">
                <v-btn icon="mdi-pencil-outline" size="small" variant="text" color="primary" @click="openEditCategory(c)" />
                <v-btn icon="mdi-delete-outline" size="small" variant="text" color="error" @click="deleteRecord('categories', c.id)" />
              </div>
            </td>
          </tr>
        </tbody>
      </v-table>

      <!-- Brands Table -->
      <v-table v-else density="comfortable">
        <thead>
          <tr>
            <th class="text-right">العلامة التجارية</th>
            <th class="text-right">الترتيب</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="b in brands" :key="b.id">
            <td>
              <div class="d-flex align-center ga-3 py-1">
                <v-avatar size="36" rounded="md" class="border bg-grey-lighten-4">
                  <v-img v-if="b.logo" :src="b.logo" contain />
                  <v-icon v-else size="20" color="grey">mdi-store-outline</v-icon>
                </v-avatar>
                <span class="font-weight-bold text-navy">{{ b.name }}</span>
              </div>
            </td>
            <td>{{ b.sort_order }}</td>
            <td>
              <v-chip size="x-small" :color="b.is_active ? 'success' : 'grey'" variant="tonal">
                {{ b.is_active ? 'نشط' : 'مخفي' }}
              </v-chip>
            </td>
            <td>
              <div class="d-flex align-center ga-1">
                <v-btn icon="mdi-pencil-outline" size="small" variant="text" color="primary" @click="openEditBrand(b)" />
                <v-btn icon="mdi-delete-outline" size="small" variant="text" color="error" @click="deleteRecord('brands', b.id)" />
              </div>
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <!-- Product Dialog -->
    <v-dialog v-model="productDialog" max-width="760">
      <v-card rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-3">
          <h2 class="text-h6 font-weight-black text-navy mb-0">
            {{ editingProduct ? 'تعديل المنتج' : 'إضافة منتج جديد' }}
          </h2>
          <v-btn icon="mdi-close" variant="text" size="small" @click="productDialog = false" />
        </div>

        <v-tabs v-model="productModalTab" color="#0096C7" class="mb-4 border-b">
          <v-tab value="basic">البيانات الأساسية</v-tab>
          <v-tab value="pricing">السعر والمخزون</v-tab>
          <v-tab value="media" :disabled="!editingProduct">الصور ({{ editingProduct?.images?.length || 0 }})</v-tab>
          <v-tab value="variants" :disabled="!editingProduct">المتغيرات ({{ editingProduct?.variants?.length || 0 }})</v-tab>
        </v-tabs>

        <v-form @submit.prevent="saveProduct">
          <div v-show="productModalTab === 'basic'">
            <v-row>
              <v-col cols="12" sm="6">
                <v-text-field v-model="productForm.name" label="اسم المنتج (عربي)" variant="outlined" density="comfortable" required />
              </v-col>
              <v-col cols="12" sm="6">
                <v-text-field v-model="productForm.name_en" label="اسم المنتج (إنجليزي)" variant="outlined" density="comfortable" />
              </v-col>
              <v-col cols="12" sm="6">
                <v-select v-model="productForm.category" :items="categoryOptions" label="القسم" variant="outlined" density="comfortable" required />
              </v-col>
              <v-col cols="12" sm="6">
                <v-select v-model="productForm.brand" :items="brandOptions" label="العلامة التجارية" variant="outlined" density="comfortable" clearable />
              </v-col>
              <v-col cols="12" sm="4">
                <v-select v-model="productForm.item_type" :items="itemTypes" label="نوع المنتج" variant="outlined" density="comfortable" />
              </v-col>
              <v-col cols="12" sm="4">
                <v-text-field v-model="productForm.sku" label="رمز SKU" variant="outlined" density="comfortable" />
              </v-col>
              <v-col cols="12" sm="4">
                <v-text-field v-model="productForm.barcode" label="الباركود" variant="outlined" density="comfortable" />
              </v-col>
            </v-row>
            <v-textarea v-model="productForm.description" label="الوصف والمواصفات" rows="3" variant="outlined" density="comfortable" class="mb-3" />
            <v-text-field v-model="productForm.warranty_info" label="معلومات الضمان" variant="outlined" density="comfortable" />
          </div>

          <div v-show="productModalTab === 'pricing'">
            <v-row>
              <v-col cols="12" sm="4">
                <v-text-field v-model="productForm.price" type="number" step="0.01" label="السعر شامل الضريبة" variant="outlined" density="comfortable" required />
              </v-col>
              <v-col cols="12" sm="4">
                <v-text-field v-model="productForm.compare_at_price" type="number" step="0.01" label="السعر الأصلي (قبل الخصم)" variant="outlined" density="comfortable" />
              </v-col>
              <v-col cols="12" sm="4">
                <v-text-field v-model.number="productForm.stock_quantity" type="number" label="الكمية المتاحة" variant="outlined" density="comfortable" required />
              </v-col>
            </v-row>
            <div class="d-flex flex-wrap ga-4 mt-2">
              <v-switch v-model="productForm.is_active" label="مفعّل في المتجر" color="#0096C7" hide-details />
              <v-switch v-model="productForm.is_featured" label="منتج مميز" color="#0096C7" hide-details />
              <v-switch v-model="productForm.is_best_seller" label="الأكثر مبيعاً" color="#0096C7" hide-details />
              <v-switch v-model="productForm.is_preorder" label="طلب مسبق" color="#0096C7" hide-details />
            </div>
          </div>

          <div v-show="productModalTab === 'media'" v-if="editingProduct">
            <div class="d-flex align-center ga-3 mb-4">
              <v-file-input
                v-model="newProductImage"
                label="رفع صورة جديدة للمنتج"
                accept="image/*"
                variant="outlined"
                density="compact"
                hide-details
              />
              <v-btn color="#0096C7" class="text-white" :loading="uploadingImage" @click="uploadProductImage">
                رفع
              </v-btn>
            </div>
            <v-row>
              <v-col cols="6" sm="3" v-for="img in editingProduct.images || []" :key="img.id">
                <v-card variant="outlined" class="pa-2 text-center">
                  <v-img :src="img.image" height="90" contain class="mb-2" />
                  <v-btn size="x-small" color="error" variant="text" @click="removeProductImage(img.id)">حذف</v-btn>
                </v-card>
              </v-col>
            </v-row>
          </div>

          <div v-show="productModalTab === 'variants'" v-if="editingProduct">
            <v-row class="mb-3">
              <v-col cols="12" sm="4">
                <v-text-field v-model="variantForm.title" label="اسم المتغير (مثال: أسود / 256GB)" variant="outlined" density="compact" hide-details />
              </v-col>
              <v-col cols="6" sm="3">
                <v-text-field v-model="variantForm.sku" label="SKU" variant="outlined" density="compact" hide-details />
              </v-col>
              <v-col cols="6" sm="2">
                <v-text-field v-model="variantForm.price" type="number" label="السعر" variant="outlined" density="compact" hide-details />
              </v-col>
              <v-col cols="6" sm="2">
                <v-text-field v-model.number="variantForm.stock_quantity" type="number" label="المخزون" variant="outlined" density="compact" hide-details />
              </v-col>
              <v-col cols="6" sm="1" class="d-flex align-center">
                <v-btn icon="mdi-plus" color="#0096C7" size="small" @click="addVariant" />
              </v-col>
            </v-row>
            <v-table density="compact">
              <thead>
                <tr>
                  <th class="text-right">المتغير</th>
                  <th class="text-right">SKU</th>
                  <th class="text-right">السعر</th>
                  <th class="text-right">المخزون</th>
                  <th class="text-right">حذف</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="v in editingProduct.variants || []" :key="v.id">
                  <td>{{ v.title }}</td>
                  <td class="text-caption">{{ v.sku }}</td>
                  <td>{{ v.price || 'السعر الأساسي' }}</td>
                  <td>{{ v.stock_quantity }}</td>
                  <td>
                    <v-btn icon="mdi-delete-outline" size="x-small" color="error" variant="text" @click="removeVariant(v.id)" />
                  </td>
                </tr>
              </tbody>
            </v-table>
          </div>

          <div class="d-flex justify-end ga-2 mt-5">
            <v-btn variant="text" @click="productDialog = false">إغلاق</v-btn>
            <v-btn v-if="productModalTab === 'basic' || productModalTab === 'pricing'" type="submit" color="#0D2240" class="text-white font-weight-bold" :loading="saving">
              حفظ المنتج
            </v-btn>
          </div>
        </v-form>
      </v-card>
    </v-dialog>

    <!-- Category / Brand Simple Dialog -->
    <v-dialog v-model="simpleDialog" max-width="560">
      <v-card rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-4">
          <h2 class="text-h6 font-weight-black text-navy mb-0">
            {{ editingSimple ? 'تعديل' : 'إضافة جديد' }}
          </h2>
          <v-btn icon="mdi-close" variant="text" size="small" @click="simpleDialog = false" />
        </div>
        <v-form @submit.prevent="saveSimple">
          <v-text-field v-model="simpleForm.name" label="الاسم بالعربية" variant="outlined" density="comfortable" required class="mb-3" />
          <v-text-field v-model="simpleForm.name_en" label="الاسم بالإنجليزية" variant="outlined" density="comfortable" class="mb-3" />
          <v-select
            v-if="activeTab === 'categories'"
            v-model="simpleForm.parent"
            :items="categoryOptions"
            label="القسم الأب (اختياري)"
            variant="outlined"
            density="comfortable"
            clearable
            class="mb-3"
          />
          <v-text-field v-model.number="simpleForm.sort_order" type="number" label="الترتيب" variant="outlined" density="comfortable" class="mb-3" />

          <!-- Current image / logo preview -->
          <div class="d-flex align-center ga-3 mb-2">
            <v-avatar size="48" rounded="lg" class="border bg-grey-lighten-4">
              <v-img
                v-if="simpleImagePreview || (activeTab === 'categories' ? simpleForm.image : simpleForm.logo)"
                :src="simpleImagePreview || (activeTab === 'categories' ? simpleForm.image : simpleForm.logo)"
                contain
              />
              <v-icon v-else color="grey">mdi-image-outline</v-icon>
            </v-avatar>
            <v-file-input
              v-model="simpleImageFile"
              :label="activeTab === 'categories' ? 'صورة القسم' : 'شعار العلامة التجارية'"
              accept="image/*"
              variant="outlined"
              density="comfortable"
              hide-details
              class="flex-grow-1"
              @update:model-value="onSimpleImageSelected"
            />
          </div>

          <!-- Category Icon Controls -->
          <template v-if="activeTab === 'categories'">
            <div class="d-flex align-center ga-3 mb-3 mt-3">
              <v-avatar size="48" rounded="lg" class="border bg-grey-lighten-4">
                <v-img
                  v-if="simpleIconPreview || simpleForm.icon"
                  :src="simpleIconPreview || simpleForm.icon"
                  contain
                />
                <v-icon v-else color="primary">{{ simpleForm.icon_name || 'mdi-shape-outline' }}</v-icon>
              </v-avatar>
              <v-file-input
                v-model="simpleIconFile"
                label="أيقونة صورة مخصصة للقسم (اختياري)"
                accept="image/*"
                variant="outlined"
                density="comfortable"
                hide-details
                class="flex-grow-1"
                @update:model-value="onSimpleIconSelected"
              />
            </div>

            <v-combobox
              v-model="simpleForm.icon_name"
              :items="categoryIconSuggestions"
              label="أيقونة افتراضية (MDI Icon)"
              placeholder="mdi-book-open-page-variant-outline"
              variant="outlined"
              density="comfortable"
              clearable
              class="mb-2"
            >
              <template #prepend-inner>
                <v-icon size="20" color="primary">{{ simpleForm.icon_name || 'mdi-shape-outline' }}</v-icon>
              </template>
              <template #item="{ props: itemProps, item }">
                <v-list-item v-bind="itemProps">
                  <template #prepend>
                    <v-icon size="20" color="primary" class="me-2">{{ item.raw }}</v-icon>
                  </template>
                </v-list-item>
              </template>
            </v-combobox>
          </template>

          <!-- Brand Banner Control -->
          <template v-else>
            <div class="d-flex align-center ga-3 mb-3 mt-3">
              <v-avatar size="48" rounded="lg" class="border bg-grey-lighten-4">
                <v-img
                  v-if="simpleBannerPreview || simpleForm.banner"
                  :src="simpleBannerPreview || simpleForm.banner"
                  cover
                />
                <v-icon v-else color="grey">mdi-panorama-outline</v-icon>
              </v-avatar>
              <v-file-input
                v-model="simpleBannerFile"
                label="بانر العلامة التجارية (اختياري)"
                accept="image/*"
                variant="outlined"
                density="comfortable"
                hide-details
                class="flex-grow-1"
                @update:model-value="onSimpleBannerSelected"
              />
            </div>
          </template>

          <div class="d-flex ga-4 mt-2">
            <v-switch v-model="simpleForm.is_active" label="نشط" color="#0096C7" hide-details />
            <v-switch v-model="simpleForm.is_featured" label="مميز" color="#0096C7" hide-details />
          </div>
          <div class="d-flex justify-end ga-2 mt-5">
            <v-btn variant="text" @click="simpleDialog = false">إلغاء</v-btn>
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
import { useAdminCatalogStore } from '@/stores/adminCatalog'

const route = useRoute()
const router = useRouter()
const catalogStore = useAdminCatalogStore()
const {
  loading,
  saving,
  error: errorMessage,
  products,
  categories,
  brands,
  filters,
  categoryOptions,
  brandOptions,
} = storeToRefs(catalogStore)

const validTabs = ['products', 'categories', 'brands']
const activeTab = ref(validTabs.includes(String(route.query.tab)) ? String(route.query.tab) : 'products')
const uploadingImage = ref(false)

const productDialog = ref(false)
const productModalTab = ref('basic')
const editingProduct = ref(null)
const productForm = ref({})
const newProductImage = ref(null)
const variantForm = ref({ title: '', sku: '', price: '', stock_quantity: 0 })

const simpleDialog = ref(false)
const editingSimple = ref(null)
const simpleForm = ref({})
const simpleImageFile = ref(null)
const simpleIconFile = ref(null)
const simpleBannerFile = ref(null)
const simpleImagePreview = ref('')
const simpleIconPreview = ref('')
const simpleBannerPreview = ref('')

const categoryIconSuggestions = [
  'mdi-book-open-page-variant-outline',
  'mdi-cellphone',
  'mdi-laptop',
  'mdi-television',
  'mdi-gamepad-variant-outline',
  'mdi-briefcase-outline',
  'mdi-school-outline',
  'mdi-toy-brick-outline',
  'mdi-palette-outline',
  'mdi-bag-suitcase-outline',
  'mdi-music',
  'mdi-credit-card-chip-outline',
  'mdi-coffee-outline',
  'mdi-seed-outline',
  'mdi-diamond-stone',
  'mdi-tshirt-crew-outline',
  'mdi-shape-outline',
]

function onSimpleImageSelected(files) {
  const file = Array.isArray(files) ? files[0] : files
  if (file instanceof File) simpleImagePreview.value = URL.createObjectURL(file)
}

function onSimpleIconSelected(files) {
  const file = Array.isArray(files) ? files[0] : files
  if (file instanceof File) simpleIconPreview.value = URL.createObjectURL(file)
}

function onSimpleBannerSelected(files) {
  const file = Array.isArray(files) ? files[0] : files
  if (file instanceof File) simpleBannerPreview.value = URL.createObjectURL(file)
}

const itemTypes = [
  { title: 'منتج عادي', value: 'physical' },
  { title: 'كتاب مطبوع', value: 'book' },
  { title: 'بطاقة رقمية / برنامج', value: 'digital' },
  { title: 'حزمة مجمعة', value: 'bundle' },
]

function loadProducts() {
  return catalogStore.fetchProducts()
}

function openCreate() {
  if (activeTab.value === 'products') {
    editingProduct.value = null
    productModalTab.value = 'basic'
    productForm.value = {
      item_type: 'physical',
      stock_quantity: 0,
      is_active: true,
      is_featured: false,
      is_best_seller: false,
      is_preorder: false,
      warranty_info: 'ضمان الوكيل لمدة 24 شهراً',
    }
    productDialog.value = true
  } else {
    editingSimple.value = null
    simpleImageFile.value = null
    simpleIconFile.value = null
    simpleBannerFile.value = null
    simpleImagePreview.value = ''
    simpleIconPreview.value = ''
    simpleBannerPreview.value = ''
    simpleForm.value = { is_active: true, is_featured: false, sort_order: 0, icon_name: '' }
    simpleDialog.value = true
  }
}

function openEditProduct(p) {
  editingProduct.value = p
  productModalTab.value = 'basic'
  productForm.value = { ...p }
  productDialog.value = true
}

function openEditCategory(c) {
  editingSimple.value = c
  simpleImageFile.value = null
  simpleIconFile.value = null
  simpleBannerFile.value = null
  simpleImagePreview.value = ''
  simpleIconPreview.value = ''
  simpleBannerPreview.value = ''
  simpleForm.value = { ...c }
  simpleDialog.value = true
}

function openEditBrand(b) {
  editingSimple.value = b
  simpleImageFile.value = null
  simpleIconFile.value = null
  simpleBannerFile.value = null
  simpleImagePreview.value = ''
  simpleIconPreview.value = ''
  simpleBannerPreview.value = ''
  simpleForm.value = { ...b }
  simpleDialog.value = true
}

async function saveProduct() {
  const isEditing = Boolean(editingProduct.value)
  const payload = { ...productForm.value }
  delete payload.images
  delete payload.variants
  delete payload.category_name
  delete payload.brand_name
  if (payload.compare_at_price === '') payload.compare_at_price = null

  const saved = await catalogStore.saveProduct(editingProduct.value?.id, payload)
  editingProduct.value = saved
  if (isEditing) {
    productDialog.value = false
  } else {
    productModalTab.value = 'media'
  }
}

async function uploadProductImage() {
  const file = Array.isArray(newProductImage.value) ? newProductImage.value[0] : newProductImage.value
  if (!(file instanceof File) || !editingProduct.value) return
  uploadingImage.value = true
  try {
    const data = await catalogStore.uploadProductImage(
      editingProduct.value.id,
      file,
      (editingProduct.value.images?.length || 0) + 1
    )
    editingProduct.value.images = [...(editingProduct.value.images || []), data]
    newProductImage.value = null
  } finally {
    uploadingImage.value = false
  }
}

async function removeProductImage(imgId) {
  await catalogStore.removeProductImage(imgId)
  editingProduct.value.images = editingProduct.value.images.filter((i) => i.id !== imgId)
}

async function addVariant() {
  if (!variantForm.value.title || !variantForm.value.sku || !editingProduct.value) return
  const payload = {
    product: editingProduct.value.id,
    title: variantForm.value.title,
    sku: variantForm.value.sku,
    stock_quantity: variantForm.value.stock_quantity || 0,
  }
  if (variantForm.value.price !== '') payload.price = variantForm.value.price
  const data = await catalogStore.addProductVariant(payload)
  editingProduct.value.variants = [...(editingProduct.value.variants || []), data]
  variantForm.value = { title: '', sku: '', price: '', stock_quantity: 0 }
}

async function removeVariant(variantId) {
  await catalogStore.removeProductVariant(variantId)
  editingProduct.value.variants = editingProduct.value.variants.filter((v) => v.id !== variantId)
}

async function saveSimple() {
  const resource = activeTab.value
  const fd = new FormData()
  Object.entries(simpleForm.value).forEach(([k, v]) => {
    if (v === null || v === undefined || k === 'image' || k === 'icon' || k === 'logo' || k === 'banner' || k === 'parent_name') return
    fd.append(k, String(v))
  })
  const file = Array.isArray(simpleImageFile.value) ? simpleImageFile.value[0] : simpleImageFile.value
  if (file instanceof File) {
    fd.append(resource === 'categories' ? 'image' : 'logo', file)
  }
  if (resource === 'categories') {
    const iconFile = Array.isArray(simpleIconFile.value) ? simpleIconFile.value[0] : simpleIconFile.value
    if (iconFile instanceof File) {
      fd.append('icon', iconFile)
    }
  } else {
    const bannerFile = Array.isArray(simpleBannerFile.value) ? simpleBannerFile.value[0] : simpleBannerFile.value
    if (bannerFile instanceof File) {
      fd.append('banner', bannerFile)
    }
  }
  await catalogStore.saveSimple(resource, editingSimple.value?.id, fd)
  simpleDialog.value = false
}

async function deleteRecord(resource, id) {
  if (!window.confirm('هل أنت متأكد من الحذف؟')) return
  await catalogStore.deleteRecord(resource, id)
}

watch(activeTab, (tab) => {
  router.replace({ query: { ...route.query, tab } })
  if (tab === 'products') loadProducts()
  else catalogStore.fetchMeta()
})

onMounted(async () => {
  await catalogStore.fetchMeta()
  await loadProducts()
})
</script>

<style scoped>
.text-navy {
  color: #0D2240;
}
</style>

