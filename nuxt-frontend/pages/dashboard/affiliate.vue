<template>
  <div class="affiliate-admin">
    <div class="d-flex flex-wrap align-center justify-space-between ga-3 mb-5">
      <div>
        <h1 class="text-h5 font-weight-black text-navy">التسويق بالعمولة</h1>
        <p class="text-body-2 text-medium-emphasis mb-0">إدارة المتاجر والعروض والملفات المعتمدة وتحليل النقرات.</p>
      </div>
      <v-chip color="success" variant="tonal">
        المتجر يعمل بنظام العمولة
      </v-chip>
    </div>

    <v-alert v-if="pageError" type="error" variant="tonal" class="mb-4">{{ pageError }}</v-alert>
    <v-alert v-if="notice" type="success" variant="tonal" class="mb-4">{{ notice }}</v-alert>
    <v-alert type="info" variant="tonal" density="compact" class="mb-4">
      عدد النقرات يقيس الانتقال إلى المتجر فقط؛ لا يمثل مبيعات أو عمولات مؤكدة.
    </v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <v-tabs v-model="tab" color="#8B4A6B" grow show-arrows>
        <v-tab v-if="canViewStores" value="stores">المتاجر</v-tab>
        <v-tab v-if="canViewOffers" value="offers">العروض</v-tab>
        <v-tab v-if="canViewAnalytics || canViewClicks" value="analytics">النقرات والتحليلات</v-tab>
        <v-tab v-if="canManageFeeds" value="feeds">استيراد وتغذية المنتجات</v-tab>
      </v-tabs>
      <v-divider />

      <v-window v-model="tab">
        <v-window-item v-if="canViewStores" value="stores">
          <div class="d-flex flex-wrap justify-space-between align-center ga-3 pa-4">
            <v-text-field v-model="storeSearch" label="بحث عن متجر" prepend-inner-icon="mdi-magnify" density="compact" variant="outlined" hide-details class="search-field" />
            <v-btn v-if="canAddStores" color="#4A1942" class="text-white" prepend-icon="mdi-plus" @click="openStoreDialog()">إضافة متجر</v-btn>
          </div>
          <v-progress-linear v-if="loadingStores" indeterminate />
          <v-table v-else class="admin-table">
            <thead><tr><th>المتجر</th><th>الشبكة</th><th>معرف خارجي</th><th>العروض</th><th>الحالة</th><th>إجراء</th></tr></thead>
            <tbody>
              <tr v-for="store in filteredStores" :key="store.id">
                <td><strong>{{ store.name }}</strong><small class="d-block text-medium-emphasis">{{ store.merchant_key }}</small></td>
                <td>{{ store.network }}</td><td>{{ store.external_store_id || '—' }}</td><td>{{ store.offer_count }}</td>
                <td><v-chip size="small" :color="store.is_active ? 'success' : 'default'">{{ store.is_active ? 'نشط' : 'متوقف' }}</v-chip></td>
                <td class="text-no-wrap">
                  <v-btn v-if="canChangeStores" size="small" variant="text" @click="openStoreDialog(store)">تعديل</v-btn>
                  <v-btn v-if="canDeleteStores && store.is_active" size="small" color="error" variant="text" @click="deactivateStore(store)">إيقاف</v-btn>
                </td>
              </tr>
              <tr v-if="!filteredStores.length"><td colspan="6" class="text-center text-medium-emphasis py-6">لا توجد متاجر بعد.</td></tr>
            </tbody>
          </v-table>
          <v-pagination v-if="storeCount > pageSize" v-model="storePage" :length="Math.ceil(storeCount / pageSize)" density="comfortable" class="py-3" />
        </v-window-item>

        <v-window-item v-if="canViewOffers" value="offers">
          <div class="d-flex flex-wrap justify-space-between align-center ga-3 pa-4">
            <v-text-field v-model="offerSearch" label="بحث بالمنتج أو المتجر أو SKU" prepend-inner-icon="mdi-magnify" density="compact" variant="outlined" hide-details class="search-field" />
            <div class="d-flex flex-wrap ga-2">
              <v-btn v-if="canAddOffers" color="#4A1942" class="text-white font-weight-bold" prepend-icon="mdi-plus-circle-outline" @click="openQuickDialog()">منتج أفلييت سريع</v-btn>
              <v-btn v-if="canAddOffers" color="#8B4A6B" variant="outlined" prepend-icon="mdi-plus" @click="openOfferDialog()">ربط عرض بمنتج موجود</v-btn>
            </div>
          </div>
          <v-progress-linear v-if="loadingOffers" indeterminate />
          <v-table v-else class="admin-table">
            <thead><tr><th>المنتج</th><th>المتجر</th><th>السعر SAR</th><th>التوفر</th><th>آخر تحقق</th><th>الحالة</th><th></th></tr></thead>
            <tbody>
              <tr v-for="offer in offers" :key="offer.id">
                <td><strong>{{ offer.product_name }}</strong><small class="d-block text-medium-emphasis">{{ offer.product_slug }}</small></td>
                <td>{{ offer.store_name }}</td><td>{{ formatSar(offer.price_sar) }}</td>
                <td>{{ offer.in_stock === true ? 'متوفر' : offer.in_stock === false ? 'غير متوفر' : 'غير معروف' }}</td>
                <td>{{ formatDate(offer.last_synced_at || offer.updated_at) }}</td>
                <td><v-chip size="small" :color="offer.is_active ? 'success' : 'default'">{{ offer.is_active ? 'نشط' : 'متوقف' }}</v-chip></td>
                <td class="text-no-wrap">
                  <v-btn v-if="canChangeOffers" size="small" variant="text" @click="openOfferDialog(offer)">تعديل</v-btn>
                  <v-btn v-if="canDeleteOffers && offer.is_active" size="small" color="error" variant="text" @click="deactivateOffer(offer)">إيقاف</v-btn>
                </td>
              </tr>
              <tr v-if="!offers.length"><td colspan="7" class="text-center text-medium-emphasis py-6">لا توجد عروض في هذه الصفحة.</td></tr>
            </tbody>
          </v-table>
          <v-pagination v-if="offerCount > pageSize" v-model="offerPage" :length="Math.ceil(offerCount / pageSize)" density="comfortable" class="py-3" />
        </v-window-item>

        <v-window-item v-if="canViewAnalytics || canViewClicks" value="analytics">
          <div class="pa-4">
            <div class="d-flex flex-wrap align-center ga-3 mb-4">
              <template v-if="canViewAnalytics">
                <v-text-field v-model="analyticsFilters.start_date" type="date" label="من تاريخ" density="compact" variant="outlined" hide-details />
                <v-text-field v-model="analyticsFilters.end_date" type="date" label="إلى تاريخ" density="compact" variant="outlined" hide-details />
              </template>
              <v-btn v-if="canViewAnalytics || canViewClicks" color="primary" :loading="loadingAnalytics" @click="loadAnalytics">تحديث</v-btn>
            </div>
            <v-row v-if="canViewAnalytics">
              <v-col cols="12" sm="4"><v-card class="stat-card pa-4" variant="tonal"><div class="text-caption">إجمالي النقرات ضمن الفترة</div><strong>{{ analytics.total_clicks || 0 }}</strong></v-card></v-col>
              <v-col cols="12" sm="4"><v-card class="stat-card pa-4" variant="tonal"><div class="text-caption">نقرات اليوم</div><strong>{{ analytics.today_clicks || 0 }}</strong></v-card></v-col>
              <v-col cols="12" sm="4"><v-card class="stat-card pa-4" variant="tonal"><div class="text-caption">عروض فعالة بلا نقرات</div><strong>{{ analytics.active_offers_without_clicks || 0 }}</strong></v-card></v-col>
            </v-row>
            <v-row v-if="canViewAnalytics" class="mt-1">
              <v-col cols="12" md="6">
                <h2 class="text-subtitle-1 font-weight-bold mb-2">المتاجر حسب النقرات</h2>
                <div v-for="item in analytics.by_store || []" :key="item.offer__store_id" class="mb-3">
                  <div class="d-flex justify-space-between text-body-2 mb-1"><span>{{ item.offer__store__name }}</span><strong>{{ item.clicks }}</strong></div>
                  <v-progress-linear :model-value="barPercent(item.clicks, analytics.by_store)" color="primary" rounded />
                </div>
                <p v-if="!analytics.by_store?.length" class="text-caption text-medium-emphasis">لا توجد نقرات ضمن الفترة.</p>
              </v-col>
              <v-col cols="12" md="6">
                <h2 class="text-subtitle-1 font-weight-bold mb-2">المنتجات الأكثر نقراً</h2>
                <v-list density="compact">
                  <v-list-item v-for="item in analytics.by_product || []" :key="item.offer__product_id" :title="item.offer__product__name" :subtitle="`${item.clicks} نقرة`" />
                </v-list>
              </v-col>
            </v-row>
            <template v-if="canViewClicks">
              <v-divider class="my-4" />
              <h2 class="text-subtitle-1 font-weight-bold mb-2">آخر النقرات</h2>
              <v-table class="admin-table"><thead><tr><th>المنتج</th><th>المتجر</th><th>الوقت</th></tr></thead>
              <tbody><tr v-for="click in clicks" :key="click.id"><td>{{ click.product_name }}</td><td>{{ click.store_name }}</td><td>{{ formatDate(click.clicked_at) }}</td></tr>
                <tr v-if="!clicks.length"><td colspan="3" class="text-center text-medium-emphasis py-4">لا توجد نقرات مسجلة.</td></tr>
              </tbody>
              </v-table>
            </template>
          </div>
        </v-window-item>

        <v-window-item v-if="canManageFeeds" value="feeds">
          <div class="pa-4">
            <v-alert type="info" variant="tonal" class="mb-4">
              <div class="d-flex flex-wrap align-center justify-space-between ga-3">
                <span>
                  يمكنك رفع ملف (CSV / XML / JSON) أو إدخال رابط تغذية HTTPS بحد أقصى 5 ميجابايت وبعملة SAR. فعّل خيار الإنشاء التلقائي لإنشاء المنتجات والأقسام والماركات والصور تلقائياً عند الاستيراد.
                </span>
                <div class="d-flex flex-wrap ga-2">
                  <v-btn size="x-small" variant="outlined" color="#4A1942" prepend-icon="mdi-download" @click="downloadTemplate('csv')">قالب CSV</v-btn>
                  <v-btn size="x-small" variant="outlined" color="#4A1942" prepend-icon="mdi-download" @click="downloadTemplate('xml')">قالب XML</v-btn>
                  <v-btn size="x-small" variant="outlined" color="#4A1942" prepend-icon="mdi-download" @click="downloadTemplate('json')">قالب JSON</v-btn>
                </div>
              </div>
            </v-alert>
            <v-card v-if="canManageFeeds" class="pa-4 mb-5" variant="outlined">
              <div class="d-flex flex-wrap align-center justify-space-between ga-3 mb-3">
                <h2 class="text-subtitle-1 font-weight-bold mb-0">إضافة مصدر استيراد (ملف أو رابط HTTPS)</h2>
                <v-btn-toggle v-model="feedForm.sourceMode" mandatory density="compact" color="#4A1942" variant="outlined">
                  <v-btn value="file" size="small">رفع ملف</v-btn>
                  <v-btn value="url" size="small">رابط تغذية HTTPS</v-btn>
                </v-btn-toggle>
              </div>
              <v-row>
                <v-col cols="12" md="3"><v-select v-model="feedForm.store" :items="stores" item-title="name" item-value="id" label="المتجر الشريك" variant="outlined" density="comfortable" /></v-col>
                <v-col cols="12" md="3"><v-text-field v-model="feedForm.name" label="اسم المصدر" variant="outlined" density="comfortable" /></v-col>
                <v-col cols="12" md="2"><v-select v-model="feedForm.format" :items="['csv', 'xml', 'json']" label="الصيغة" variant="outlined" density="comfortable" /></v-col>
                <v-col cols="12" md="4">
                  <v-file-input
                    v-if="feedForm.sourceMode === 'file'"
                    v-model="feedForm.file"
                    label="ملف CSV أو XML أو JSON"
                    accept=".csv,.xml,.json,text/csv,application/xml,text/xml,application/json"
                    variant="outlined"
                    density="comfortable"
                  />
                  <v-text-field
                    v-else
                    v-model="feedForm.source_url"
                    label="رابط التغذية البعيد (HTTPS فقط)"
                    placeholder="https://example.com/affiliate-feed.csv"
                    variant="outlined"
                    density="comfortable"
                  />
                </v-col>
                <v-col cols="12" md="4">
                  <v-select
                    v-model="feedForm.default_category"
                    :items="metaCategories"
                    item-title="name"
                    item-value="id"
                    label="القسم الافتراضي (للصفوف بدون قسم)"
                    variant="outlined"
                    density="comfortable"
                    clearable
                  />
                </v-col>
                <v-col cols="12" md="4" class="d-flex align-center">
                  <v-switch
                    v-model="feedForm.auto_create_products"
                    label="إنشاء المنتجات والأقسام الجديدة تلقائياً"
                    color="#4A1942"
                    hide-details
                  />
                </v-col>
                <v-col cols="12" md="4" class="d-flex align-center">
                  <v-switch
                    v-model="feedForm.enabled"
                    label="تفعيل المصدر للاستيراد الفوري"
                    color="success"
                    hide-details
                  />
                </v-col>
                <v-col cols="12" md="6" class="d-flex align-center">
                  <v-switch
                    v-model="feedForm.convert_usd_to_sar"
                    label="تحويل أسعار الدولار (USD) إلى الريال السعودي (SAR)"
                    color="#4A1942"
                    hide-details
                  />
                </v-col>
                <v-col cols="12"><v-textarea v-model="feedForm.mapping" label="خريطة الأعمدة المخصصة (JSON اختياري — متروكة فارغة تستخدم الأعمدة القياسية تلقائياً)" rows="2" placeholder='{"name":"title","price_sar":"price","affiliate_url":"url","category":"cat","brand":"brand","image_url":"image"}' variant="outlined" /></v-col>
              </v-row>
              <div class="d-flex flex-wrap ga-2">
                <v-btn color="#4A1942" class="text-white font-weight-bold" :loading="savingFeed" @click="createFeed">حفظ المصدر</v-btn>
              </div>
            </v-card>

            <h2 class="text-subtitle-1 font-weight-bold mb-2">مصادر الاستيراد</h2>
            <v-table class="admin-table mb-5"><thead><tr><th>المصدر</th><th>المتجر</th><th>النوع والصيغة</th><th>الإنشاء التلقائي</th><th>الحالة</th><th>آخر مزامنة</th><th>إجراءات</th></tr></thead>
              <tbody><tr v-for="feed in feeds" :key="feed.id">
                <td>{{ feed.name }}</td>
                <td>{{ feed.store_name }}</td>
                <td>{{ feed.source_url ? 'رابط HTTPS' : 'ملف' }} · {{ feed.format.toUpperCase() }}</td>
                <td><v-chip size="x-small" :color="feed.auto_create_products ? '#4A1942' : 'default'" variant="tonal">{{ feed.auto_create_products ? 'نعم' : 'تطابق فقط' }}</v-chip></td>
                <td><v-chip size="x-small" :color="feed.enabled ? 'success' : 'default'">{{ feed.enabled ? 'مفعّل' : 'متوقف' }}</v-chip></td>
                <td>{{ formatDate(feed.latest_run?.finished_at || feed.latest_run?.started_at) }}</td>
                <td class="text-no-wrap">
                  <v-btn v-if="canManageFeeds" size="small" variant="text" :loading="syncingFeedId === feed.id" @click="previewFeed(feed)">معاينة</v-btn>
                  <v-btn v-if="canManageFeeds" size="small" variant="text" @click="toggleFeed(feed)">{{ feed.enabled ? 'إيقاف' : 'تفعيل' }}</v-btn>
                  <v-btn v-if="canManageFeeds" size="small" color="#4A1942" variant="tonal" :disabled="!feed.enabled" :loading="syncingFeedId === feed.id" @click="runFeed(feed)">استيراد فوري</v-btn>
                </td>
              </tr><tr v-if="!feeds.length"><td colspan="7" class="text-center text-medium-emphasis py-4">لم تتم إضافة مصادر بعد.</td></tr></tbody>
            </v-table>
            <v-alert v-if="feedResult" :type="feedResult.records_rejected ? 'warning' : 'success'" variant="tonal" class="mb-4">
              السجلات: {{ feedResult.records_read }}، صالحة: {{ feedResult.records_valid }}، مرفوضة: {{ feedResult.records_rejected }}، منتجات جديدة: {{ feedResult.products_created || 0 }}، عروض جديدة: {{ feedResult.offers_created }}، عروض محدّثة: {{ feedResult.offers_updated }}.
              <div v-for="(message, index) in feedResult.errors || []" :key="index">{{ message }}</div>
            </v-alert>
            <h2 class="text-subtitle-1 font-weight-bold mb-2">سجل المزامنة</h2>
            <v-table class="admin-table"><thead><tr><th>المصدر</th><th>الحالة</th><th>قراءة</th><th>منتجات جديدة</th><th>عروض جديدة</th><th>مرفوضة</th><th>الوقت</th><th>الملخص</th></tr></thead>
              <tbody><tr v-for="run in runs" :key="run.id"><td>{{ run.source_name }}</td><td>{{ run.status }}</td><td>{{ run.records_read }}</td><td>{{ run.products_created || 0 }}</td><td>{{ run.offers_created }}</td><td>{{ run.records_rejected }}</td><td>{{ formatDate(run.started_at) }}</td><td>{{ run.error_summary || '—' }}</td></tr>
                <tr v-if="!runs.length"><td colspan="8" class="text-center text-medium-emphasis py-4">لا توجد عمليات مزامنة.</td></tr>
              </tbody>
            </v-table>
          </div>
        </v-window-item>
      </v-window>
    </v-card>

    <v-dialog v-model="storeDialog" max-width="720">
      <v-card class="pa-5">
        <h2 class="text-h6 font-weight-bold mb-4">{{ storeForm.id ? 'تعديل المتجر' : 'إضافة متجر' }}</h2>
        <v-row>
          <v-col cols="12" sm="6"><v-text-field v-model="storeForm.name" label="اسم العرض" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="storeForm.slug" label="المعرف" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="storeForm.merchant_key" label="مفتاح المتجر التجاري" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-select v-model="storeForm.network" :items="networkOptions" item-title="title" item-value="value" label="الشبكة" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="storeForm.website_url" label="رابط الموقع الرسمي HTTPS" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="storeForm.external_store_id" label="معرف خارجي (اختياري)" variant="outlined" /></v-col>
          <v-col cols="12"><v-text-field v-model="storeForm.allowed_domains_text" label="نطاقات التتبع المسموحة، افصل بفاصلة" variant="outlined" hint="مثال: tracking.example.com" persistent-hint /></v-col>
          <v-col cols="12"><v-file-input v-model="storeForm.logo_file" label="شعار المتجر (اختياري)" accept="image/*" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model.number="storeForm.price_freshness_hours" type="number" min="1" label="مدة حداثة السعر (ساعة)" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-switch v-model="storeForm.is_active" label="المتجر نشط" color="success" /></v-col>
        </v-row>
        <v-card-actions class="justify-end"><v-btn variant="text" @click="storeDialog = false">إلغاء</v-btn><v-btn color="primary" :loading="savingStore" @click="saveStore">حفظ</v-btn></v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog v-model="offerDialog" max-width="680">
      <v-card class="pa-5">
        <h2 class="text-h6 font-weight-bold mb-4">{{ offerForm.id ? 'تعديل العرض' : 'إضافة عرض متجر' }}</h2>
        <v-alert type="info" variant="tonal" density="compact" class="mb-4">استخدم رابط HTTPS موثوقاً، واربط العرض بمعرف منتج صحيح.</v-alert>
        <v-row>
          <v-col cols="12" sm="6"><v-text-field v-model.number="offerForm.product" type="number" label="رقم المنتج" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-select v-model="offerForm.store" :items="stores" item-title="name" item-value="id" label="المتجر" variant="outlined" /></v-col>
          <v-col cols="12"><v-text-field v-model="offerForm.affiliate_url" label="رابط التتبع HTTPS" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="offerForm.price_sar" type="number" min="0.01" step="0.01" label="السعر SAR" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="offerForm.original_price_sar" type="number" min="0" step="0.01" label="السعر السابق (اختياري)" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="offerForm.external_offer_id" label="معرف العرض الخارجي" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-select v-model="offerForm.in_stock" :items="stockOptions" item-title="title" item-value="value" label="التوفر" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="offerForm.coupon_code" label="كود الخصم" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="offerForm.coupon_description" label="وصف الخصم" variant="outlined" /></v-col>
        </v-row>
        <v-card-actions class="justify-end"><v-btn variant="text" @click="offerDialog = false">إلغاء</v-btn><v-btn color="#4A1942" class="text-white" :loading="savingOffer" @click="saveOffer">حفظ العرض</v-btn></v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog v-model="quickDialog" max-width="760">
      <v-card class="pa-5">
        <div class="d-flex justify-space-between align-center mb-3">
          <h2 class="text-h6 font-weight-bold mb-0">إضافة منتج أفلييت سريع</h2>
          <v-btn icon="mdi-close" variant="text" size="small" @click="quickDialog = false" />
        </div>
        <v-row>
          <v-col cols="12" sm="6"><v-text-field v-model="quickForm.name" label="اسم المنتج (عربي)" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="quickForm.name_en" label="اسم المنتج (إنجليزي)" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-select v-model="quickForm.category" :items="metaCategories" item-title="name" item-value="id" label="القسم" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-select v-model="quickForm.brand" :items="metaBrands" item-title="name" item-value="id" label="الماركة (اختياري)" variant="outlined" clearable /></v-col>
          <v-col cols="12" sm="6"><v-select v-model="quickForm.store" :items="stores" item-title="name" item-value="id" label="المتجر الشريك" variant="outlined" /></v-col>
          <v-col cols="12" sm="3"><v-text-field v-model="quickForm.price_sar" type="number" min="0.01" step="0.01" label="السعر SAR" variant="outlined" /></v-col>
          <v-col cols="12" sm="3"><v-text-field v-model="quickForm.original_price_sar" type="number" min="0" step="0.01" label="السعر السابق" variant="outlined" /></v-col>
          <v-col cols="12"><v-text-field v-model="quickForm.affiliate_url" label="رابط التتبع HTTPS" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="quickForm.image_url" label="رابط الصورة (HTTPS أو /assets/...)" variant="outlined" /></v-col>
          <v-col cols="12" sm="6"><v-text-field v-model="quickForm.coupon_code" label="كود الخصم (اختياري)" variant="outlined" /></v-col>
        </v-row>
        <v-card-actions class="justify-end">
          <v-btn variant="text" @click="quickDialog = false">إلغاء</v-btn>
          <v-btn color="#4A1942" class="text-white" :loading="savingQuick" @click="saveQuickProduct">حفظ ونشر العرض</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </div>
</template>

<script setup>
definePageMeta({ layout: 'admin', middleware: 'admin-auth', adminTitle: 'التسويق بالعمولة', requiredPerm: 'affiliate.view_affiliatestore' })
useSeoMeta({ title: 'التسويق بالعمولة — رَوْنَق', robots: 'noindex, nofollow' })
import { computed, onMounted, ref, watch } from 'vue'
import { useCatalogStore } from '~/stores/catalog'
import { useAdminAuthStore } from '~/stores/adminAuth'
import { adminAffiliateApi, adminCatalogApi } from '~/composables/useAdminApi'

const route = useRoute()
const catalogStore = useCatalogStore()
const adminAuth = useAdminAuthStore()
const pageSize = 24
const validTabs = ['stores', 'offers', 'analytics', 'feeds']
const tab = ref(validTabs.includes(String(route.query.tab)) ? String(route.query.tab) : 'stores')
const pageError = ref('')
const notice = ref('')
const loadingStores = ref(false)
const loadingOffers = ref(false)
const loadingAnalytics = ref(false)
const savingStore = ref(false)
const savingOffer = ref(false)
const savingFeed = ref(false)
const savingQuick = ref(false)
const syncingFeedId = ref(null)
const storeDialog = ref(false)
const offerDialog = ref(false)
const quickDialog = ref(false)
const storeSearch = ref('')
const offerSearch = ref('')
const stores = ref([])
const offers = ref([])
const feeds = ref([])
const clicks = ref([])
const runs = ref([])
const metaCategories = ref([])
const metaBrands = ref([])
const storeCount = ref(0)
const offerCount = ref(0)
const storePage = ref(1)
const offerPage = ref(1)
const feedResult = ref(null)
const previewedFeedIds = ref(new Set())
const analytics = ref({})
const analyticsFilters = ref({ start_date: '', end_date: '' })
const networkOptions = [
  { title: 'Admitad', value: 'admitad' }, { title: 'ArabClicks', value: 'arabclicks' },
  { title: 'Amazon Associates', value: 'amazon_associates' }, { title: 'برنامج مباشر', value: 'direct' }, { title: 'أخرى', value: 'other' },
]
const stockOptions = [
  { title: 'متوفر', value: true }, { title: 'غير متوفر', value: false }, { title: 'غير معروف', value: null },
]
const storeForm = ref(emptyStore())
const offerForm = ref(emptyOffer())
const quickForm = ref(emptyQuick())
const feedForm = ref(emptyFeedForm())
const canViewStores = computed(() => adminAuth.hasPermission('affiliate.view_affiliatestore'))
const canAddStores = computed(() => adminAuth.hasPermission('affiliate.add_affiliatestore'))
const canChangeStores = computed(() => adminAuth.hasPermission('affiliate.change_affiliatestore'))
const canDeleteStores = computed(() => adminAuth.hasPermission('affiliate.delete_affiliatestore'))
const canViewOffers = computed(() => adminAuth.hasPermission('affiliate.view_productoffer'))
const canAddOffers = computed(() => adminAuth.hasPermission('affiliate.add_productoffer'))
const canChangeOffers = computed(() => adminAuth.hasPermission('affiliate.change_productoffer'))
const canDeleteOffers = computed(() => adminAuth.hasPermission('affiliate.delete_productoffer'))
const canViewAnalytics = computed(() => adminAuth.hasPermission('affiliate.view_affiliate_analytics'))
const canViewClicks = computed(() => adminAuth.hasPermission('affiliate.view_clicklog'))
const canManageFeeds = computed(() => adminAuth.hasPermission('affiliate.manage_feeds'))
const filteredStores = computed(() => {
  const query = storeSearch.value.trim().toLowerCase()
  return query ? stores.value.filter((item) => `${item.name} ${item.merchant_key}`.toLowerCase().includes(query)) : stores.value
})

function emptyStore() {
  return { id: null, name: '', slug: '', merchant_key: '', network: 'other', external_store_id: '', website_url: '', allowed_domains_text: '', logo_file: null, price_freshness_hours: 24, is_active: true }
}

function emptyOffer() {
  return { id: null, product: null, store: null, affiliate_url: '', price_sar: '', original_price_sar: '', external_offer_id: '', in_stock: null, coupon_code: '', coupon_description: '', is_active: true }
}

function emptyQuick() {
  return { name: '', name_en: '', category: null, brand: null, store: null, affiliate_url: '', price_sar: '', original_price_sar: '', image_url: '', coupon_code: '' }
}

function emptyFeedForm() {
  return { store: null, name: '', format: 'csv', sourceMode: 'file', file: null, source_url: '', default_category: null, auto_create_products: true, convert_usd_to_sar: true, enabled: true, mapping: '' }
}

async function ensureCatalogMeta() {
  if (metaCategories.value.length) return
  try {
    const [catsRes, brandsRes] = await Promise.all([
      adminCatalogApi.categories.list({ page_size: 200 }),
      adminCatalogApi.brands.list({ page_size: 200 }),
    ])
    metaCategories.value = catsRes.data?.results ?? catsRes.data ?? []
    metaBrands.value = brandsRes.data?.results ?? brandsRes.data ?? []
  } catch {
    metaCategories.value = []
    metaBrands.value = []
  }
}

async function openQuickDialog() {
  pageError.value = ''
  quickForm.value = emptyQuick()
  await ensureCatalogMeta()
  quickDialog.value = true
}

async function saveQuickProduct() {
  pageError.value = ''
  if (!quickForm.value.name || !quickForm.value.category || !quickForm.value.store || !quickForm.value.affiliate_url || !quickForm.value.price_sar) {
    pageError.value = 'أدخل اسم المنتج والقسم والمتجر والرابط والسعر.'
    return
  }
  savingQuick.value = true
  try {
    const { data } = await adminAffiliateApi.quickCreateProduct({
      name: quickForm.value.name.trim(),
      name_en: quickForm.value.name_en.trim(),
      category: Number(quickForm.value.category),
      brand: quickForm.value.brand ? Number(quickForm.value.brand) : null,
      store: Number(quickForm.value.store),
      affiliate_url: quickForm.value.affiliate_url.trim(),
      price_sar: String(quickForm.value.price_sar),
      original_price_sar: quickForm.value.original_price_sar ? String(quickForm.value.original_price_sar) : null,
      image_url: quickForm.value.image_url.trim(),
      coupon_code: quickForm.value.coupon_code.trim(),
      in_stock: true,
    })
    quickDialog.value = false
    notice.value = `تم نشر "${data.product_name}" وعرضه في ${data.store_name}.`
    await Promise.allSettled([loadOffers(), loadStores()])
  } catch (error) { setError(error) } finally { savingQuick.value = false }
}

function rowsFrom(response) {
  return response.data?.results ?? response.data ?? []
}

function setError(error) {
  pageError.value = error?.response?.data?.detail || error?.userMessage || 'تعذر إكمال العملية.'
}

async function loadStores() {
  loadingStores.value = true
  try {
    const { data } = await adminAffiliateApi.stores.list({ page: storePage.value, search: storeSearch.value || undefined })
    stores.value = data.results ?? data
    storeCount.value = data.count ?? stores.value.length
  } catch (error) { setError(error) } finally { loadingStores.value = false }
}

async function loadOffers() {
  loadingOffers.value = true
  try {
    const { data } = await adminAffiliateApi.offers.list({ page: offerPage.value, search: offerSearch.value || undefined, ordering: '-updated_at' })
    offers.value = data.results ?? data
    offerCount.value = data.count ?? offers.value.length
  } catch (error) { setError(error) } finally { loadingOffers.value = false }
}

async function loadFeeds() {
  try {
    const [feedResponse, runResponse] = await Promise.all([adminAffiliateApi.feeds.list(), adminAffiliateApi.syncRuns.list()])
    feeds.value = rowsFrom(feedResponse)
    runs.value = rowsFrom(runResponse)
  } catch (error) { setError(error) }
}

async function loadAnalytics() {
  loadingAnalytics.value = true
  try {
    const params = Object.fromEntries(Object.entries(analyticsFilters.value).filter(([, value]) => value))
    const requests = []
    if (canViewAnalytics.value) requests.push(adminAffiliateApi.analytics(params).then(({ data }) => { analytics.value = data }))
    if (canViewClicks.value) requests.push(adminAffiliateApi.clicks.list({ page: 1, ordering: '-clicked_at' }).then((response) => { clicks.value = rowsFrom(response) }))
    await Promise.all(requests)
  } catch (error) { setError(error) } finally { loadingAnalytics.value = false }
}

function openStoreDialog(store = null) {
  storeForm.value = store ? {
    ...store,
    allowed_domains_text: (store.allowed_domains || []).join(', '),
    logo_file: null,
  } : emptyStore()
  storeDialog.value = true
}

function openOfferDialog(offer = null) {
  offerForm.value = offer ? {
    id: offer.id,
    product: offer.product,
    store: offer.store,
    affiliate_url: offer.affiliate_url,
    price_sar: offer.price_sar,
    original_price_sar: offer.original_price_sar || '',
    external_offer_id: offer.external_offer_id || '',
    in_stock: offer.in_stock,
    coupon_code: offer.coupon_code || '',
    coupon_description: offer.coupon_description || '',
    is_active: offer.is_active,
  } : emptyOffer()
  offerDialog.value = true
}

async function deactivateStore(store) {
  if (!window.confirm('سيتم إيقاف المتجر مع الإبقاء على عروضه وسجلاته. متابعة؟')) return
  try {
    await adminAffiliateApi.stores.remove(store.id)
    await loadStores()
  } catch (error) { setError(error) }
}

async function saveStore() {
  pageError.value = ''
  savingStore.value = true
  try {
    const payload = {
      name: storeForm.value.name.trim(), slug: storeForm.value.slug.trim(),
      merchant_key: storeForm.value.merchant_key.trim(), network: storeForm.value.network,
      external_store_id: storeForm.value.external_store_id.trim(), website_url: storeForm.value.website_url.trim(),
      allowed_domains: storeForm.value.allowed_domains_text.split(',').map((item) => item.trim()).filter(Boolean),
      price_freshness_hours: Number(storeForm.value.price_freshness_hours), is_active: storeForm.value.is_active,
    }
    const logo = Array.isArray(storeForm.value.logo_file) ? storeForm.value.logo_file[0] : storeForm.value.logo_file
    let requestPayload = payload
    if (logo instanceof File) {
      requestPayload = new FormData()
      Object.entries(payload).forEach(([key, value]) => {
        requestPayload.append(key, key === 'allowed_domains' ? JSON.stringify(value) : String(value ?? ''))
      })
      requestPayload.append('logo', logo)
    }
    if (storeForm.value.id) await adminAffiliateApi.stores.update(storeForm.value.id, requestPayload)
    else await adminAffiliateApi.stores.create(requestPayload)
    storeDialog.value = false
    notice.value = 'تم حفظ المتجر.'
    await loadStores()
  } catch (error) { setError(error) } finally { savingStore.value = false }
}

async function saveOffer() {
  pageError.value = ''
  savingOffer.value = true
  try {
    const payload = {
      ...offerForm.value,
      product: Number(offerForm.value.product),
      store: Number(offerForm.value.store),
      price_sar: String(offerForm.value.price_sar),
      original_price_sar: offerForm.value.original_price_sar ? String(offerForm.value.original_price_sar) : null,
    }
    if (offerForm.value.id) await adminAffiliateApi.offers.update(offerForm.value.id, payload)
    else await adminAffiliateApi.offers.create(payload)
    offerDialog.value = false
    offerForm.value = emptyOffer()
    notice.value = 'تم حفظ العرض.'
    await loadOffers()
  } catch (error) { setError(error) } finally { savingOffer.value = false }
}

async function deactivateOffer(offer) {
  if (!window.confirm('سيتم إيقاف العرض مع الإبقاء على سجلاته. متابعة؟')) return
  try {
    await adminAffiliateApi.offers.remove(offer.id)
    await loadOffers()
  } catch (error) { setError(error) }
}

async function createFeed() {
  pageError.value = ''
  const file = Array.isArray(feedForm.value.file) ? feedForm.value.file[0] : feedForm.value.file
  const hasFile = feedForm.value.sourceMode === 'file' && file instanceof File
  const hasUrl = feedForm.value.sourceMode === 'url' && Boolean(feedForm.value.source_url?.trim())
  if (!feedForm.value.store || !feedForm.value.name || (!hasFile && !hasUrl)) {
    pageError.value = 'اختر المتجر والاسم وأرفق ملفاً أو أدخل رابط HTTPS.'
    return
  }
  let fieldMapping = {}
  try { fieldMapping = feedForm.value.mapping ? JSON.parse(feedForm.value.mapping) : {} } catch {
    pageError.value = 'خريطة الحقول ليست JSON صالحاً.'
    return
  }
  savingFeed.value = true
  try {
    const payload = new FormData()
    payload.append('store', String(feedForm.value.store))
    payload.append('name', feedForm.value.name.trim())
    payload.append('format', feedForm.value.format)
    if (hasFile) payload.append('file', file)
    if (hasUrl) payload.append('source_url', feedForm.value.source_url.trim())
    if (feedForm.value.default_category) payload.append('default_category', String(feedForm.value.default_category))
    payload.append('auto_create_products', String(Boolean(feedForm.value.auto_create_products)))
    payload.append('convert_usd_to_sar', String(Boolean(feedForm.value.convert_usd_to_sar)))
    payload.append('enabled', String(Boolean(feedForm.value.enabled)))
    payload.append('field_mapping', JSON.stringify(fieldMapping))
    await adminAffiliateApi.feeds.create(payload)
    feedForm.value = emptyFeedForm()
    notice.value = 'تم حفظ مصدر الاستيراد. يمكنك معاينته أو تشغيل الاستيراد الفوري الآن.'
    await loadFeeds()
  } catch (error) { setError(error) } finally { savingFeed.value = false }
}

async function downloadTemplate(fmt) {
  pageError.value = ''
  try {
    const { data } = await adminAffiliateApi.downloadFeedTemplate(fmt)
    const blobUrl = URL.createObjectURL(data)
    const link = document.createElement('a')
    link.href = blobUrl
    link.download = `rawnaq-affiliate-feed-template.${fmt}`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(blobUrl)
  } catch (error) { setError(error) }
}

async function previewFeed(feed) {
  syncingFeedId.value = feed.id
  pageError.value = ''
  try {
    const { data } = await adminAffiliateApi.syncFeed(feed.id, true, true)
    feedResult.value = data
    previewedFeedIds.value = new Set(previewedFeedIds.value).add(feed.id)
    await loadFeeds()
  } catch (error) { setError(error) } finally { syncingFeedId.value = null }
}

async function toggleFeed(feed) {
  try {
    await adminAffiliateApi.feeds.update(feed.id, { enabled: !feed.enabled })
    notice.value = feed.enabled ? 'تم إيقاف المصدر.' : 'تم تفعيل المصدر.'
    await loadFeeds()
  } catch (error) { setError(error) }
}

async function runFeed(feed) {
  if (!window.confirm('سيتم استيراد السجلات الصالحة وإنشاء/تحديث المنتجات والعروض فوراً. متابعة؟')) return
  syncingFeedId.value = feed.id
  pageError.value = ''
  try {
    const { data } = await adminAffiliateApi.syncFeed(feed.id, false, true)
    feedResult.value = data
    notice.value = `اكتمل الاستيراد: ${data.products_created || 0} منتج جديد، ${data.offers_created || 0} عرض جديد، ${data.offers_updated || 0} عرض محدّث.`
    await Promise.allSettled([loadFeeds(), loadOffers(), loadStores()])
  } catch (error) { setError(error) } finally { syncingFeedId.value = null }
}

function barPercent(value, rows) {
  const max = Math.max(1, ...(rows || []).map((item) => Number(item.clicks || 0)))
  return Math.max(3, (Number(value) / max) * 100)
}

function formatSar(value) {
  return new Intl.NumberFormat('ar-SA', { style: 'currency', currency: 'SAR' }).format(Number(value || 0))
}

function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? '—' : new Intl.DateTimeFormat('ar-SA', { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}

watch(storePage, loadStores)
watch(offerPage, loadOffers)
watch(storeSearch, () => { storePage.value = 1; loadStores() })
watch(offerSearch, () => { offerPage.value = 1; loadOffers() })
watch(tab, (value) => {
  pageError.value = ''
  if (value === 'analytics' && (canViewAnalytics.value || canViewClicks.value)) loadAnalytics()
  if (value === 'feeds' && canManageFeeds.value) loadFeeds()
})

onMounted(async () => {
  const requests = [catalogStore.fetchStoreSettings()]
  if (canViewStores.value) requests.push(loadStores())
  if (canViewOffers.value) requests.push(loadOffers())
  if (canManageFeeds.value) requests.push(ensureCatalogMeta())
  if (tab.value === 'analytics' && (canViewAnalytics.value || canViewClicks.value)) requests.push(loadAnalytics())
  if (tab.value === 'feeds' && canManageFeeds.value) requests.push(loadFeeds())
  await Promise.allSettled(requests)
})
</script>

<style scoped>
.affiliate-admin { min-width: 0; }
.text-navy { color: var(--midad-primary, #4A1942); }
.search-field { max-width: 420px; width: 100%; }
.admin-table :deep(th) { white-space: nowrap; }
.admin-table :deep(td) { min-width: 90px; }
.stat-card strong { display: block; font-size: 1.8rem; margin-top: .4rem; }
</style>
