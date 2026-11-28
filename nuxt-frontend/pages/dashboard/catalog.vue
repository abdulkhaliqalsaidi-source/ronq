<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-5">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">المنتجات والأقسام والماركات</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          إدارة كتالوج المنتجات والصور والمتغيرات والأقسام والعلامات التجارية وعروض الشركاء
        </p>
      </div>

      <div class="d-flex flex-wrap ga-2">
        <v-btn
          v-if="activeTab === 'products'"
          color="#4A1942"
          class="text-white font-weight-bold"
          prepend-icon="mdi-plus-circle-outline"
          @click="openQuickProduct"
        >
          منتج أفلييت سريع
        </v-btn>
        <v-btn
          :color="activeTab === 'products' ? '#8B4A6B' : '#4A1942'"
          :variant="activeTab === 'products' ? 'outlined' : 'flat'"
          :class="activeTab === 'products' ? 'font-weight-bold' : 'text-white font-weight-bold'"
          prepend-icon="mdi-plus"
          @click="openCreate"
        >
          {{ activeTab === 'products' ? 'إضافة منتج يدوي' : activeTab === 'categories' ? 'إضافة قسم' : 'إضافة علامة تجارية' }}
        </v-btn>
      </div>
    </div>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>
    <v-alert v-if="noticeMessage" type="success" variant="tonal" closable class="mb-4" @click:close="noticeMessage = ''">{{ noticeMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <v-tabs v-model="activeTab" color="#8B4A6B" class="border-b">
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
        <v-btn variant="tonal" color="#4A1942" size="small" @click="loadProducts">بحث</v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" />

      <!-- Products Table -->
      <v-table v-if="activeTab === 'products'" density="comfortable">
        <thead>
          <tr>
            <th class="text-start">المنتج</th>
            <th class="text-start">القسم</th>
            <th class="text-start">عروض الأفلييت</th>
            <th class="text-start">الحالة</th>
            <th class="text-start">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && products.length === 0">
            <td colspan="5" class="text-center text-grey py-8">لا توجد منتجات مطابقة</td>
          </tr>
          <tr v-for="p in products" :key="p.id">
            <td>
              <div class="d-flex align-center ga-3 py-1">
                <v-avatar size="42" rounded="md" class="border bg-grey-lighten-4">
                  <v-img v-if="p.primary_image || p.images?.length" :src="p.primary_image || p.images[0].image" cover />
                  <v-icon v-else color="grey">mdi-package-variant</v-icon>
                </v-avatar>
                <div>
                  <div class="font-weight-bold text-navy text-body-2">{{ p.name }}</div>
                  <div class="text-caption text-grey">{{ p.brand_name ? `${p.brand_name} · ` : '' }}{{ p.sku || p.slug }}</div>
                </div>
              </div>
            </td>
            <td class="text-caption">{{ p.category_name || '—' }}</td>
            <td>
              <div class="d-flex align-center flex-wrap ga-2">
                <v-chip
                  size="x-small"
                  :color="(p.affiliate_summary?.offer_count || 0) > 0 ? 'success' : 'warning'"
                  variant="tonal"
                  @click="openEditProduct(p, 'offers')"
                  style="cursor: pointer;"
                >
                  {{ (p.affiliate_summary?.offer_count || 0) > 0 ? `${p.affiliate_summary.offer_count} عروض` : 'بدون عروض' }}
                </v-chip>
                <span v-if="p.affiliate_summary?.best_price_sar" class="text-caption font-weight-bold text-navy">
                  من {{ p.affiliate_summary.best_price_sar }} ر.س
                </span>
              </div>
            </td>
            <td>
              <v-chip size="x-small" :color="p.is_active ? 'success' : 'grey'" variant="tonal">
                {{ p.is_active ? 'نشط' : 'مخفي' }}
              </v-chip>
            </td>
            <td>
              <div class="d-flex align-center ga-1">
                <v-btn size="x-small" variant="tonal" color="#8B4A6B" @click="openEditProduct(p, 'offers')">العروض</v-btn>
                <v-btn icon="mdi-pencil-outline" size="small" variant="text" color="#4A1942" @click="openEditProduct(p, 'basic')" />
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
            <th class="text-start">القسم</th>
            <th class="text-start">القسم الأب</th>
            <th class="text-start">الترتيب</th>
            <th class="text-start">الحالة</th>
            <th class="text-start">إجراءات</th>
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
            <th class="text-start">العلامة التجارية</th>
            <th class="text-start">الترتيب</th>
            <th class="text-start">الحالة</th>
            <th class="text-start">إجراءات</th>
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

        <v-tabs v-model="productModalTab" color="#8B4A6B" class="mb-4 border-b">
          <v-tab value="basic">البيانات الأساسية</v-tab>
          <v-tab value="offers" :disabled="!editingProduct">عروض الشركاء والروابط ({{ productOffers.length }})</v-tab>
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
              <v-col cols="12" sm="6">
                <v-text-field v-model="productForm.primary_image_url" label="رابط الصورة الرئيسية (HTTPS أو /assets/...)" variant="outlined" density="comfortable" />
              </v-col>
              <v-col cols="12" sm="3">
                <v-text-field v-model="productForm.sku" label="رمز SKU (اختياري)" variant="outlined" density="comfortable" />
              </v-col>
              <v-col cols="12" sm="3">
                <v-text-field v-model="productForm.barcode" label="الباركود / GTIN" variant="outlined" density="comfortable" />
              </v-col>
            </v-row>
            <v-textarea v-model="productForm.description" label="الوصف والمواصفات" rows="3" variant="outlined" density="comfortable" class="mb-2" />
            <div class="d-flex flex-wrap ga-4">
              <v-switch v-model="productForm.is_active" label="نشط" color="#4A1942" hide-details />
              <v-switch v-model="productForm.is_featured" label="منتج مميز" color="#8B4A6B" hide-details />
              <v-switch v-model="productForm.is_best_seller" label="الأكثر مبيعاً" color="#C9A96E" hide-details />
            </div>
          </div>

          <div v-show="productModalTab === 'offers'" v-if="editingProduct">
            <v-alert v-if="offerError" type="error" variant="tonal" density="compact" class="mb-3">{{ offerError }}</v-alert>
            <v-card variant="outlined" class="pa-3 mb-4">
              <div class="text-caption font-weight-bold text-navy mb-2">إضافة رابط إحالة لمتجر شريك لهذا المنتج</div>
              <v-row dense>
                <v-col cols="12" sm="4">
                  <v-select v-model="inlineOfferForm.store" :items="affiliateStores" item-title="name" item-value="id" label="المتجر الشريك" variant="outlined" density="compact" hide-details />
                </v-col>
                <v-col cols="12" sm="4">
                  <v-text-field v-model="inlineOfferForm.price_sar" type="number" min="0.01" step="0.01" label="السعر SAR" variant="outlined" density="compact" hide-details />
                </v-col>
                <v-col cols="12" sm="4">
                  <v-text-field v-model="inlineOfferForm.coupon_code" label="كود الخصم (اختياري)" variant="outlined" density="compact" hide-details />
                </v-col>
                <v-col cols="12" sm="9">
                  <v-text-field v-model="inlineOfferForm.affiliate_url" label="رابط الأفلييت (HTTPS ضمن نطاقات المتجر)" variant="outlined" density="compact" hide-details />
                </v-col>
                <v-col cols="12" sm="3" class="d-flex align-center">
                  <v-btn color="#4A1942" block :loading="savingOffer" @click="saveInlineOffer">حفظ العرض</v-btn>
                </v-col>
              </v-row>
            </v-card>

            <v-progress-linear v-if="loadingOffers" indeterminate color="#8B4A6B" class="mb-2" />
            <v-table density="compact">
              <thead>
                <tr>
                  <th class="text-start">المتجر</th>
                  <th class="text-start">السعر SAR</th>
                  <th class="text-start">الكوبون</th>
                  <th class="text-start">الحالة</th>
                  <th class="text-start">إجراء</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="!loadingOffers && productOffers.length === 0">
                  <td colspan="5" class="text-center text-grey py-4">لا توجد عروض شريكة لهذا المنتج بعد</td>
                </tr>
                <tr v-for="o in productOffers" :key="o.id">
                  <td class="font-weight-bold text-caption">{{ o.store_name }}</td>
                  <td class="text-caption">{{ o.price_sar }} ر.س</td>
                  <td class="text-caption">{{ o.coupon_code || '—' }}</td>
                  <td>
                    <v-chip size="x-small" :color="o.is_active ? 'success' : 'grey'" variant="tonal">
                      {{ o.is_active ? 'نشط' : 'متوقف' }}
                    </v-chip>
                  </td>
                  <td>
                    <v-btn v-if="o.is_active" size="x-small" color="error" variant="text" @click="deactivateInlineOffer(o.id)">إيقاف</v-btn>
                  </td>
                </tr>
              </tbody>
            </v-table>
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
              <v-btn color="#8B4A6B" class="text-white" :loading="uploadingImage" @click="uploadProductImage">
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
              <v-col cols="12" sm="5">
                <v-text-field v-model="variantForm.title" label="اسم المتغير (مثال: وردي / 50 مل)" variant="outlined" density="compact" hide-details />
              </v-col>
              <v-col cols="12" sm="5">
                <v-text-field v-model="variantForm.sku" label="SKU" variant="outlined" density="compact" hide-details />
              </v-col>
              <v-col cols="12" sm="2" class="d-flex align-center">
                <v-btn icon="mdi-plus" color="#8B4A6B" size="small" @click="addVariant" />
              </v-col>
            </v-row>
            <v-table density="compact">
              <thead>
                <tr>
                  <th class="text-start">المتغير</th>
                  <th class="text-start">SKU</th>
                  <th class="text-start">حذف</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="v in editingProduct.variants || []" :key="v.id">
                  <td>{{ v.title }}</td>
                  <td class="text-caption">{{ v.sku }}</td>
                  <td>
                    <v-btn icon="mdi-delete-outline" size="x-small" color="error" variant="text" @click="removeVariant(v.id)" />
                  </td>
                </tr>
              </tbody>
            </v-table>
          </div>

          <div class="d-flex justify-end ga-2 mt-5">
            <v-btn variant="text" @click="productDialog = false">إغلاق</v-btn>
            <v-btn v-if="productModalTab === 'basic'" type="submit" color="#4A1942" class="text-white font-weight-bold" :loading="saving">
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
            <v-switch v-model="simpleForm.is_active" label="نشط" color="#4A1942" hide-details />
            <v-switch v-model="simpleForm.is_featured" label="مميز" color="#8B4A6B" hide-details />
          </div>
          <div class="d-flex justify-end ga-2 mt-5">
            <v-btn variant="text" @click="simpleDialog = false">إلغاء</v-btn>
            <v-btn type="submit" color="#4A1942" class="text-white font-weight-bold" :loading="saving">حفظ</v-btn>
          </div>
        </v-form>
      </v-card>
    </v-dialog>

    <!-- Quick Affiliate Product Dialog -->
    <v-dialog v-model="quickDialog" max-width="760">
      <v-card rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-3">
          <div>
            <h2 class="text-h6 font-weight-black text-navy mb-0">إضافة منتج أفلييت سريع</h2>
            <p class="text-caption text-grey-darken-1 mb-0">يُنشئ المنتج ويربطه مباشرة بعرض المتجر الشريك في خطوة واحدة.</p>
          </div>
          <v-btn icon="mdi-close" variant="text" size="small" @click="quickDialog = false" />
        </div>
        <v-alert v-if="quickError" type="error" variant="tonal" density="compact" class="mb-3">{{ quickError }}</v-alert>
        <v-form @submit.prevent="submitQuickProduct">
          <v-row>
            <v-col cols="12" sm="6">
              <v-text-field v-model="quickForm.name" label="اسم المنتج (عربي)" variant="outlined" density="comfortable" required />
            </v-col>
            <v-col cols="12" sm="6">
              <v-text-field v-model="quickForm.name_en" label="اسم المنتج (إنجليزي - اختياري)" variant="outlined" density="comfortable" />
            </v-col>
            <v-col cols="12" sm="6">
              <v-select v-model="quickForm.category" :items="categoryOptions" label="القسم" variant="outlined" density="comfortable" required />
            </v-col>
            <v-col cols="12" sm="6">
              <v-select v-model="quickForm.brand" :items="brandOptions" label="العلامة التجارية (اختياري)" variant="outlined" density="comfortable" clearable />
            </v-col>
            <v-col cols="12" sm="6">
              <v-select v-model="quickForm.store" :items="affiliateStores" item-title="name" item-value="id" label="المتجر الشريك" variant="outlined" density="comfortable" required />
            </v-col>
            <v-col cols="12" sm="3">
              <v-text-field v-model="quickForm.price_sar" type="number" min="0.01" step="0.01" label="السعر SAR" variant="outlined" density="comfortable" required />
            </v-col>
            <v-col cols="12" sm="3">
              <v-text-field v-model="quickForm.original_price_sar" type="number" min="0" step="0.01" label="السعر قبل الخصم" variant="outlined" density="comfortable" />
            </v-col>
            <v-col cols="12">
              <v-text-field v-model="quickForm.affiliate_url" label="رابط الأفلييت (HTTPS)" variant="outlined" density="comfortable" required />
            </v-col>
            <v-col cols="12" sm="6">
              <v-text-field v-model="quickForm.image_url" label="رابط الصورة (HTTPS أو /assets/...)" variant="outlined" density="comfortable" />
            </v-col>
            <v-col cols="12" sm="6">
              <v-text-field v-model="quickForm.coupon_code" label="كود الخصم (اختياري)" variant="outlined" density="comfortable" />
            </v-col>
            <v-col cols="12">
              <v-textarea v-model="quickForm.description" label="وصف مختصر (اختياري)" rows="2" variant="outlined" density="comfortable" />
            </v-col>
          </v-row>
          <div class="d-flex justify-end ga-2 mt-3">
            <v-btn variant="text" @click="quickDialog = false">إلغاء</v-btn>
            <v-btn type="submit" color="#4A1942" class="text-white font-weight-bold" :loading="savingQuick">حفظ ونشر العرض</v-btn>
          </div>
        </v-form>
      </v-card>
    </v-dialog>
  </div>
</template>

<script setup>
definePageMeta({ layout: 'admin', middleware: 'admin-auth', adminTitle: 'المنتجات والأقسام والماركات' })
useSeoMeta({ title: 'المنتجات والأقسام — رَوْنَق', robots: 'noindex, nofollow' })
import { onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { adminAffiliateApi } from '~/composables/useAdminApi'
import { useAdminCatalogStore } from '~/stores/adminCatalog'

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
const noticeMessage = ref('')

const productDialog = ref(false)
const productModalTab = ref('basic')
const editingProduct = ref(null)
const productForm = ref({})
const newProductImage = ref(null)
const variantForm = ref({ title: '', sku: '' })

const affiliateStores = ref([])
const productOffers = ref([])
const loadingOffers = ref(false)
const savingOffer = ref(false)
const offerError = ref('')
const inlineOfferForm = ref({ store: null, affiliate_url: '', price_sar: '', coupon_code: '' })

const quickDialog = ref(false)
const savingQuick = ref(false)
const quickError = ref('')
const quickForm = ref(emptyQuickForm())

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
  'mdi-bottle-tonic-outline',
  'mdi-face-woman-shimmer-outline',
  'mdi-brush',
  'mdi-lipstick',
  'mdi-spray',
  'mdi-hair-dryer',
  'mdi-pill',
  'mdi-tshirt-crew-outline',
  'mdi-handbag',
  'mdi-diamond-stone',
  'mdi-leaf',
  'mdi-weather-sunny',
  'mdi-shape-outline',
]

function emptyQuickForm() {
  return {
    name: '',
    name_en: '',
    category: null,
    brand: null,
    store: null,
    affiliate_url: '',
    price_sar: '',
    original_price_sar: '',
    coupon_code: '',
    image_url: '',
    description: '',
  }
}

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

function loadProducts() {
  return catalogStore.fetchProducts()
}

async function ensureAffiliateStores() {
  if (affiliateStores.value.length) return
  try {
    const { data } = await adminAffiliateApi.stores.list({ is_active: true, page_size: 100 })
    affiliateStores.value = Array.isArray(data) ? data : data.results || []
  } catch {
    affiliateStores.value = []
  }
}

async function openQuickProduct() {
  quickError.value = ''
  quickForm.value = emptyQuickForm()
  await ensureAffiliateStores()
  quickDialog.value = true
}

async function submitQuickProduct() {
  quickError.value = ''
  if (!quickForm.value.name || !quickForm.value.category || !quickForm.value.store || !quickForm.value.affiliate_url || !quickForm.value.price_sar) {
    quickError.value = 'يرجى تعبئة الاسم والقسم والمتجر الشريك والرابط والسعر.'
    return
  }
  savingQuick.value = true
  try {
    const payload = {
      name: quickForm.value.name.trim(),
      name_en: quickForm.value.name_en.trim(),
      category: Number(quickForm.value.category),
      brand: quickForm.value.brand ? Number(quickForm.value.brand) : null,
      store: Number(quickForm.value.store),
      affiliate_url: quickForm.value.affiliate_url.trim(),
      price_sar: String(quickForm.value.price_sar),
      original_price_sar: quickForm.value.original_price_sar ? String(quickForm.value.original_price_sar) : null,
      coupon_code: quickForm.value.coupon_code.trim(),
      image_url: quickForm.value.image_url.trim(),
      description: quickForm.value.description.trim(),
      in_stock: true,
    }
    const { data } = await adminAffiliateApi.quickCreateProduct(payload)
    quickDialog.value = false
    noticeMessage.value = `تم نشر المنتج "${data.product_name}" مع عرضه في ${data.store_name}.`
    await loadProducts()
  } catch (err) {
    quickError.value = err.userMessage || 'تعذر إنشاء المنتج السريع.'
  } finally {
    savingQuick.value = false
  }
}

function openCreate() {
  if (activeTab.value === 'products') {
    editingProduct.value = null
    productModalTab.value = 'basic'
    productOffers.value = []
    productForm.value = {
      item_type: 'physical',
      primary_image_url: '',
      is_active: true,
      is_featured: false,
      is_best_seller: false,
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

async function loadProductOffers(productId) {
  loadingOffers.value = true
  offerError.value = ''
  try {
    await ensureAffiliateStores()
    const { data } = await adminAffiliateApi.offers.list({ product: productId, page_size: 50 })
    productOffers.value = Array.isArray(data) ? data : data.results || []
  } catch (err) {
    offerError.value = err.userMessage || 'تعذر تحميل عروض المنتج.'
  } finally {
    loadingOffers.value = false
  }
}

async function saveInlineOffer() {
  if (!editingProduct.value) return
  offerError.value = ''
  if (!inlineOfferForm.value.store || !inlineOfferForm.value.affiliate_url || !inlineOfferForm.value.price_sar) {
    offerError.value = 'اختر المتجر الشريك وأدخل الرابط والسعر.'
    return
  }
  savingOffer.value = true
  try {
    await adminAffiliateApi.offers.create({
      product: editingProduct.value.id,
      store: Number(inlineOfferForm.value.store),
      affiliate_url: inlineOfferForm.value.affiliate_url.trim(),
      price_sar: String(inlineOfferForm.value.price_sar),
      coupon_code: inlineOfferForm.value.coupon_code.trim(),
      in_stock: true,
      is_active: true,
    })
    inlineOfferForm.value = { store: null, affiliate_url: '', price_sar: '', coupon_code: '' }
    await loadProductOffers(editingProduct.value.id)
    await loadProducts()
  } catch (err) {
    offerError.value = err.userMessage || 'تعذر حفظ العرض.'
  } finally {
    savingOffer.value = false
  }
}

async function deactivateInlineOffer(offerId) {
  if (!editingProduct.value) return
  try {
    await adminAffiliateApi.offers.remove(offerId)
    await loadProductOffers(editingProduct.value.id)
    await loadProducts()
  } catch (err) {
    offerError.value = err.userMessage || 'تعذر إيقاف العرض.'
  }
}

async function openEditProduct(p, initialTab = 'basic') {
  editingProduct.value = p
  productModalTab.value = initialTab
  inlineOfferForm.value = { store: null, affiliate_url: '', price_sar: '', coupon_code: '' }
  productForm.value = {
    ...p,
    primary_image_url: p.attributes?._primary_image || '',
  }
  productDialog.value = true
  await loadProductOffers(p.id)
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
  delete payload.primary_image
  delete payload.affiliate_summary
  delete payload.price
  delete payload.compare_at_price
  delete payload.stock_quantity
  delete payload.warranty_info
  delete payload.is_preorder

  const saved = await catalogStore.saveProduct(editingProduct.value?.id, payload)
  editingProduct.value = saved
  if (isEditing) {
    productDialog.value = false
  } else {
    productModalTab.value = 'offers'
    await loadProductOffers(saved.id)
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
  }
  const data = await catalogStore.addProductVariant(payload)
  editingProduct.value.variants = [...(editingProduct.value.variants || []), data]
  variantForm.value = { title: '', sku: '' }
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
  await Promise.all([catalogStore.fetchMeta(), loadProducts()])
  if (String(route.query.quick) === '1') {
    await openQuickProduct()
  }
})
</script>

<style scoped>
.text-navy {
  color: var(--midad-primary, #4A1942);
}
</style>
