<template>
  <v-navigation-drawer
    v-model="isOpen"
    temporary
    location="right"
    width="320"
    class="mobile-drawer"
  >
    <div class="drawer-header pa-4 bg-navy text-white d-flex align-center justify-space-between">
      <div class="d-flex align-center gap-2">
        <v-icon size="24" color="#D4070E">mdi-book-open-page-variant</v-icon>
        <div>
          <div class="font-weight-black text-body-1">مكتبة جرير</div>
          <div class="text-caption text-grey-lighten-2">ليست مجرد مكتبة</div>
        </div>
      </div>
      <v-btn icon="mdi-close" variant="text" size="small" color="white" @click="isOpen = false" />
    </div>

    <!-- Quick account status -->
    <div class="pa-3 bg-grey-lighten-4 border-b d-flex align-center justify-space-between">
      <div class="d-flex align-center gap-2">
        <v-icon size="20" color="#1A2330">mdi-account-circle-outline</v-icon>
        <span class="text-caption font-weight-bold">{{ userName || 'أهلاً بك في جرير' }}</span>
      </div>
      <router-link to="/account" class="text-caption text-jarir-red font-weight-bold text-decoration-none" @click="isOpen = false">
        {{ userName ? 'لوحة التحكم' : 'تسجيل الدخول' }}
      </router-link>
    </div>

    <!-- Categories List -->
    <v-list density="compact" class="py-2">
      <v-list-subheader class="font-weight-bold text-grey-darken-2">أقسام المتجر</v-list-subheader>
      
      <v-list-item to="/category/all?collection=deals" @click="isOpen = false" class="text-jarir-red font-weight-bold">
        <template #prepend><v-icon color="#D4070E" size="20">mdi-fire</v-icon></template>
        <v-list-item-title>عروض جرير الأسبوعية</v-list-item-title>
      </v-list-item>

      <!-- Dynamic Categories from Backend -->
      <v-list-item
        v-for="cat in categories"
        :key="cat.slug"
        :to="`/category/${cat.slug}`"
        @click="isOpen = false"
      >
        <template #prepend><v-icon size="20">mdi-chevron-left</v-icon></template>
        <v-list-item-title>{{ cat.name }}</v-list-item-title>
      </v-list-item>

      <v-divider class="my-2" />

      <v-list-subheader class="font-weight-bold text-grey-darken-2">خدمات جرير</v-list-subheader>

      <v-list-item to="/installments" @click="isOpen = false">
        <template #prepend><v-icon color="#059669" size="20">mdi-credit-card-clock-outline</v-icon></template>
        <v-list-item-title>خيارات التقسيط (0% فوائد)</v-list-item-title>
      </v-list-item>

      <v-list-item to="/branches" @click="isOpen = false">
        <template #prepend><v-icon size="20">mdi-map-marker-outline</v-icon></template>
        <v-list-item-title>معارض جرير (67 فرعاً)</v-list-item-title>
      </v-list-item>

      <v-list-item to="/warranty" @click="isOpen = false">
        <template #prepend><v-icon size="20">mdi-shield-check-outline</v-icon></template>
        <v-list-item-title>الضمان والصيانة</v-list-item-title>
      </v-list-item>

      <v-list-item to="/track" @click="isOpen = false">
        <template #prepend><v-icon size="20">mdi-truck-delivery-outline</v-icon></template>
        <v-list-item-title>تتبع الشحنة</v-list-item-title>
      </v-list-item>

      <v-list-item to="/customer-care" @click="isOpen = false">
        <template #prepend><v-icon size="20">mdi-help-circle-outline</v-icon></template>
        <v-list-item-title>مركز خدمة العملاء</v-list-item-title>
      </v-list-item>
    </v-list>
  </v-navigation-drawer>
</template>

<script setup>
import { computed, ref, onMounted } from 'vue'
import { useCatalogStore } from '@/stores/catalog'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['update:modelValue'])
const catalogStore = useCatalogStore()

const isOpen = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

const categories = computed(() => catalogStore.categories || [])
const userName = ref(localStorage.getItem('jarir_user_name') || '')

onMounted(() => {
  if (!catalogStore.categories.length) {
    catalogStore.fetchCategories()
  }
})
</script>

<style scoped>
.bg-navy {
  background: #1A2330 !important;
}

.text-jarir-red {
  color: #D4070E !important;
}
</style>
