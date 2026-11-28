<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Category } from '~/types/catalog'

withDefaults(defineProps<{
  categories?: Category[]
  isArabic?: boolean
}>(), {
  categories: () => [],
  isArabic: true,
})

const { t } = useI18n()
const failedImages = ref(new Set<string>())

const FALLBACK_ICONS: Record<string, string> = {
  skincare: 'mdi-bottle-tonic-outline',
  makeup: 'mdi-brush',
  perfumes: 'mdi-spray',
  haircare: 'mdi-hair-dryer',
  supplements: 'mdi-pill',
  fashion: 'mdi-tshirt-crew-outline',
  accessories: 'mdi-necklace',
  'baby-kids': 'mdi-baby-face-outline',
}

function getCategoryImage(category: Category): string {
  if (!category || failedImages.value.has(category.slug)) return ''
  return category.image || category.icon || ''
}

function markImageFailed(slug: string) {
  if (!slug) return
  const next = new Set(failedImages.value)
  next.add(slug)
  failedImages.value = next
}

function getFallbackIcon(category: Category): string {
  if (category?.icon_name) return category.icon_name
  return FALLBACK_ICONS[category?.slug] || 'mdi-flower-tulip-outline'
}
</script>

<template>
  <section class="category-circle-strip mb-8" :aria-label="t('nav.storeDepartments')">
    <div class="circle-track">
      <NuxtLink
        v-for="category in categories"
        :key="category.slug"
        :to="`/category/${category.slug}`"
        class="circle-item"
      >
        <span class="circle-frame">
          <img
            v-if="getCategoryImage(category)"
            :src="getCategoryImage(category)"
            :alt="category.image_alt || (!isArabic && category.name_en ? category.name_en : category.name)"
            loading="lazy"
            @error="markImageFailed(category.slug)"
          />
          <v-icon v-else size="32" color="#9E1F63">{{ getFallbackIcon(category) }}</v-icon>
        </span>
        <span class="circle-label">{{ !isArabic && category.name_en ? category.name_en : category.name }}</span>
      </NuxtLink>
    </div>
  </section>
</template>

<style scoped>
.category-circle-strip {
  width: 100%;
}

.circle-track {
  display: flex;
  gap: 14px;
  overflow-x: auto;
  padding-block: 4px 10px;
  scroll-snap-type: x proximity;
  scrollbar-width: none;
}

.circle-track::-webkit-scrollbar {
  display: none;
}

.circle-item {
  flex: 0 0 94px;
  scroll-snap-align: start;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-decoration: none;
  color: var(--midad-obsidian);
  text-align: center;
  gap: 8px;
}

.circle-frame {
  width: 82px;
  height: 82px;
  border-radius: 50%;
  border: 1px solid var(--jarir-border);
  background: #fdf6fa;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  transition: transform 0.2s ease, border-color 0.2s ease;
}

.circle-item:hover .circle-frame {
  transform: translateY(-2px);
  border-color: var(--midad-primary);
}

.circle-frame img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.circle-label {
  font-size: 0.78rem;
  font-weight: 700;
  line-height: 1.3;
}
</style>
