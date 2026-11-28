<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import { useCatalogStore } from '~/stores/catalog'

const props = withDefaults(defineProps<{
  modelValue?: boolean
}>(), {
  modelValue: false,
})

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
}>()

const { isArabic } = useAppLocale()
const catalogStore = useCatalogStore()

const isOpen = computed({
  get: () => props.modelValue,
  set: (val: boolean) => emit('update:modelValue', val),
})

const categories = computed(() => (catalogStore.categories || []).filter((c) => !c.parent))

onMounted(() => {
  if (!catalogStore.categories.length) {
    void catalogStore.fetchCategories()
  }
})
</script>

<template>
  <v-navigation-drawer
    v-model="isOpen"
    temporary
    location="start"
    width="320"
    class="mobile-drawer"
  >
    <div class="drawer-header pa-4 d-flex align-center justify-space-between">
      <div class="d-flex align-center ga-3">
        <v-icon size="24" color="#D81B60">mdi-flower-tulip-outline</v-icon>
        <div>
          <div class="font-weight-black text-body-1 text-white">{{ $t('brand.name') }}</div>
          <div class="text-caption drawer-sub">{{ $t('brand.slogan') }}</div>
        </div>
      </div>
      <v-btn
        icon="mdi-close"
        variant="text"
        size="small"
        color="white"
        aria-label="إغلاق القائمة"
        @click="isOpen = false"
      />
    </div>

    <v-list density="compact" class="py-2">
      <v-list-subheader class="font-weight-bold text-grey-darken-2">{{ $t('nav.storeDepartments') }}</v-list-subheader>

      <v-list-item
        v-for="cat in categories"
        :key="cat.slug"
        :to="`/category/${cat.slug}`"
        @click="isOpen = false"
      >
        <template #prepend><v-icon size="20" color="#9E1F63">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon></template>
        <v-list-item-title class="font-weight-bold text-body-2">{{ !isArabic && cat.name_en ? cat.name_en : cat.name }}</v-list-item-title>
      </v-list-item>

      <v-divider class="my-2" />

      <v-list-subheader class="font-weight-bold text-grey-darken-2">{{ $t('nav.midadServices') }}</v-list-subheader>

      <v-list-item to="/blog" @click="isOpen = false">
        <template #prepend><v-icon color="#9E1F63" size="20">mdi-book-open-page-variant-outline</v-icon></template>
        <v-list-item-title>{{ $t('nav.blog') }}</v-list-item-title>
      </v-list-item>

      <v-list-item to="/wishlist" @click="isOpen = false">
        <template #prepend><v-icon color="#D81B60" size="20">mdi-heart-outline</v-icon></template>
        <v-list-item-title>{{ $t('nav.wishlist') }}</v-list-item-title>
      </v-list-item>

      <v-list-item to="/compare" @click="isOpen = false">
        <template #prepend><v-icon color="#9E1F63" size="20">mdi-scale-balance</v-icon></template>
        <v-list-item-title>{{ $t('nav.compare') }}</v-list-item-title>
      </v-list-item>

      <v-list-item to="/customer-care" @click="isOpen = false">
        <template #prepend><v-icon color="#181818" size="20">mdi-help-circle-outline</v-icon></template>
        <v-list-item-title>{{ $t('nav.customerCare') }}</v-list-item-title>
      </v-list-item>
    </v-list>
  </v-navigation-drawer>
</template>

<style scoped>
.drawer-header {
  background: #181818;
}
.drawer-sub {
  color: #F4C8DA;
}
</style>
