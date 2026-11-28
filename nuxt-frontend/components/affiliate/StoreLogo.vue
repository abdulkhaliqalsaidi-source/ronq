<script setup lang="ts">
import type { AffiliateStoreInfo } from '~/types/catalog'

defineProps<{
  store: AffiliateStoreInfo
}>()
</script>

<template>
  <div class="store-logo d-flex align-center ga-3" :aria-label="store.name">
    <v-avatar size="42" rounded="lg" color="grey-lighten-4">
      <v-img v-if="store.logo" :src="store.logo" :alt="store.name" cover />
      <v-icon v-else aria-hidden="true">mdi-store-outline</v-icon>
    </v-avatar>
    <div class="min-w-0">
      <strong class="text-body-2 text-navy d-block text-truncate">{{ store.name }}</strong>
      <span class="text-caption text-grey-darken-1">{{ store.network }}</span>
    </div>
  </div>
</template>

<style scoped>
.store-logo { min-width: 0; }
.text-navy { color: var(--midad-text, #2C1810); }
</style>
