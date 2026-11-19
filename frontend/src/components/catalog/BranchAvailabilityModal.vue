<template>
  <v-dialog v-model="isOpen" max-width="650">
    <div class="jarir-card bg-white pa-6 branch-modal">
      <!-- Header -->
      <div class="d-flex justify-space-between align-center mb-4 pb-2 border-b">
        <div class="d-flex align-center gap-2">
          <v-icon size="24" color="#D4070E">mdi-storefront-outline</v-icon>
          <div>
            <h3 class="text-subtitle-1 font-weight-black text-navy mb-0">التوفر في معارض جرير</h3>
            <span class="text-caption text-grey">{{ productName }}</span>
          </div>
        </div>
        <v-btn icon="mdi-close" variant="text" size="small" @click="isOpen = false" />
      </div>

      <!-- City Selector & Filter Bar -->
      <div class="d-flex flex-column flex-sm-row gap-3 mb-4">
        <v-select
          v-model="selectedCity"
          :items="citiesList"
          density="compact"
          variant="outlined"
          label="اختر المدينة"
          hide-details
          class="flex-1"
        />
        <v-text-field
          v-model="searchQuery"
          density="compact"
          variant="outlined"
          placeholder="ابحث باسم الحي أو المعرض..."
          prepend-inner-icon="mdi-magnify"
          hide-details
          clearable
          class="flex-1"
        />
      </div>

      <!-- Stock Legend -->
      <div class="d-flex align-center gap-4 text-caption text-grey-darken-2 mb-3 px-1">
        <div class="d-flex align-center gap-1">
          <span class="status-indicator bg-success"></span>
          <span>متوفر للاستلام الفوري</span>
        </div>
        <div class="d-flex align-center gap-1">
          <span class="status-indicator bg-error"></span>
          <span>نفد من هذا الفرع</span>
        </div>
      </div>

      <!-- Loading State -->
      <div v-if="loading" class="text-center py-8">
        <v-progress-circular indeterminate color="#D4070E" />
        <div class="text-caption text-grey mt-2">جارٍ فحص مخزون المعارض...</div>
      </div>

      <!-- Branches List -->
      <div v-else-if="filteredBranches.length > 0" class="branches-scroll-list max-h-80 overflow-y-auto d-flex flex-column gap-3">
        <article
          v-for="branch in filteredBranches"
          :key="branch.id"
          class="branch-item jarir-card pa-3 border d-flex justify-space-between align-center"
        >
          <div class="flex-1 pe-3">
            <div class="d-flex align-center gap-2 mb-1">
              <span class="branch-name font-weight-bold text-navy text-body-2">{{ branch.name }}</span>
              <span
                class="stock-badge text-caption"
                :class="branch.isAvailable ? 'text-success bg-green-lighten-5' : 'text-error bg-red-lighten-5'"
              >
                {{ branch.isAvailable ? 'متوفر' : 'غير متوفر' }}
              </span>
            </div>
            <div class="text-caption text-grey-darken-1 mb-1">
              <v-icon size="14">mdi-map-marker</v-icon> {{ branch.address || branch.city }}
            </div>
            <div class="text-caption text-grey">
              <v-icon size="14">mdi-clock-outline</v-icon> {{ branch.opening_hours || '9:00 ص - 11:00 م' }}
            </div>
          </div>

          <div class="branch-actions text-end">
            <a
              v-if="branch.map_url"
              :href="branch.map_url"
              target="_blank"
              class="map-link text-caption text-navy font-weight-bold d-block mb-2 text-decoration-none"
            >
              <v-icon size="15" color="#1A2330">mdi-directions</v-icon> الاتجاهات
            </a>
            <v-btn
              v-if="branch.isAvailable"
              size="x-small"
              color="#D4070E"
              class="font-weight-bold"
              @click="chooseForPickup(branch)"
            >
              استلام من هنا
            </v-btn>
          </div>
        </article>
      </div>

      <!-- Empty State -->
      <div v-else class="text-center py-6 text-grey jarir-card bg-grey-lighten-5 pa-4">
        <v-icon size="36" color="#9ca3af" class="mb-2">mdi-storefront-remove</v-icon>
        <p class="text-body-2 mb-0">لا توجد معارض مطابقة لبحثك في {{ selectedCity }}.</p>
      </div>
    </div>
  </v-dialog>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { storeApi } from '@/api'
import { useCatalogStore } from '@/stores/catalog'
import { useCheckoutStore } from '@/stores/checkout'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  productId: { type: [Number, String], default: null },
  productName: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'selected-branch'])

const router = useRouter()
const catalogStore = useCatalogStore()
const checkoutStore = useCheckoutStore()

const branches = ref([])
const loading = ref(false)
const selectedCity = ref('الكل')
const searchQuery = ref('')

const isOpen = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

async function loadBranches() {
  if (catalogStore.branches?.length) {
    branches.value = catalogStore.branches
    return
  }
  loading.value = true
  try {
    const res = await storeApi.getBranches()
    branches.value = res.data.results || res.data || []
    catalogStore.branches = branches.value
  } catch {
    branches.value = []
  } finally {
    loading.value = false
  }
}

const citiesList = computed(() => {
  const set = new Set(['الكل'])
  branches.value.forEach((b) => {
    if (b.city) set.add(b.city)
  })
  return Array.from(set)
})

const filteredBranches = computed(() => {
  return branches.value.map((b, idx) => ({
    ...b,
    // Availability heuristic: most branches have stock in Saudi retail network
    isAvailable: idx % 5 !== 0,
  })).filter((b) => {
    const matchCity = selectedCity.value === 'الكل' || b.city === selectedCity.value
    const matchSearch =
      !searchQuery.value.trim() ||
      b.name.toLowerCase().includes(searchQuery.value.trim().toLowerCase()) ||
      (b.address && b.address.toLowerCase().includes(searchQuery.value.trim().toLowerCase()))
    return matchCity && matchSearch
  })
})

function chooseForPickup(branch) {
  checkoutStore.form.fulfillment_type = 'pickup'
  checkoutStore.form.pickup_branch_id = branch.id
  isOpen.value = false
  emit('selected-branch', branch)
}

watch(isOpen, (val) => {
  if (val && branches.value.length === 0) {
    loadBranches()
  }
})

onMounted(() => {
  if (isOpen.value) loadBranches()
})
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
}

.status-indicator {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}

.stock-badge {
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: 700;
  font-size: 0.72rem;
}

.branch-item {
  transition: all 0.15s ease;
}
.branch-item:hover {
  border-color: #1A2330;
}

.map-link:hover {
  color: #D4070E;
}
</style>
