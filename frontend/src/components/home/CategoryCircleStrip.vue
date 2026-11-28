<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'

defineProps({
  categories: { type: Array, default: () => [] },
  isArabic: { type: Boolean, default: true },
})

const { t } = useI18n()
const failedImages = ref(new Set())

const FALLBACK_ICONS = {
  skincare: 'mdi-bottle-tonic-outline',
  makeup: 'mdi-brush',
  perfumes: 'mdi-spray',
  haircare: 'mdi-hair-dryer',
  supplements: 'mdi-pill',
  fashion: 'mdi-tshirt-crew-outline',
  accessories: 'mdi-necklace',
  'baby-kids': 'mdi-baby-face-outline',
}

function getCategoryImage(category) {
  if (!category || failedImages.value.has(category.slug)) return ''
  return category.image || category.icon || ''
}

function markImageFailed(slug) {
  if (!slug) return
  const next = new Set(failedImages.value)
  next.add(slug)
  failedImages.value = next
}

function getFallbackIcon(category) {
  if (category?.icon_name) return category.icon_name
  return FALLBACK_ICONS[category?.slug] || 'mdi-flower-tulip-outline'
}
</script>

<template>
  <section class="category-circle-strip mb-8" :aria-label="t('nav.storeDepartments')">
    <div class="circle-track">
      <router-link
        v-for="category in categories"
        :key="category.slug"
        :to="`/category/${category.slug}`"
        class="circle-item"
      >
        <span class="circle-frame">
          <img
            v-if="getCategoryImage(category)"
            :src="getCategoryImage(category)"
            :alt="!isArabic && category.name_en ? category.name_en : category.name"
            loading="lazy"
            @error="markImageFailed(category.slug)"
          />
          <v-icon v-else size="32" color="#9E1F63">{{ getFallbackIcon(category) }}</v-icon>
        </span>
        <span class="circle-label">{{ !isArabic && category.name_en ? category.name_en : category.name }}</span>
      </router-link>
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
  background: var(--nice-blush-bg, #FBF5F7);
  border: 2px solid #F4DCE6;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
}

.circle-item:hover .circle-frame {
  transform: translateY(-3px);
  border-color: var(--midad-primary);
  box-shadow: 0 8px 18px rgba(158, 31, 99, 0.14);
}

.circle-frame img {
  width: 62px;
  height: 62px;
  object-fit: contain;
}

.circle-label {
  font-size: 0.78rem;
  font-weight: 700;
  line-height: 1.3;
  color: var(--midad-obsidian);
}

.circle-item:hover .circle-label {
  color: var(--midad-primary);
}

@media (max-width: 640px) {
  .circle-item {
    flex: 0 0 78px;
  }
  .circle-frame {
    width: 68px;
    height: 68px;
  }
  .circle-frame img {
    width: 50px;
    height: 50px;
  }
  .circle-label {
    font-size: 0.72rem;
  }
}
</style>
