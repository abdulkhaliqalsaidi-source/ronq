<script setup>
import { formatCurrency } from '@/utils/currency';

defineProps({
  items: { type: Array, required: true },
  deliveryFee: { type: Number, default: null },
  estimatedTotal: { type: Number, required: true },
  hasZone: { type: Boolean, default: false },
  currency: { type: String, default: 'SAR' },
});
</script>

<template>
  <v-card rounded="lg" class="mb-4 pa-4 bg-grey-lighten-5">
    <h2 class="text-body-1 font-weight-bold mb-3">ملخص الطلب</h2>
    <div v-for="item in items" :key="item.product.id" class="d-flex justify-space-between mb-1">
      <span class="text-body-2">{{ item.product.name }} × {{ item.quantity }}</span>
      <span class="text-body-2 font-weight-medium">{{ formatCurrency(Number(item.product.price) * item.quantity, currency) }}</span>
    </div>
    <v-divider class="my-2" />
    <div class="d-flex justify-space-between mb-1">
      <span class="text-medium-emphasis">التوصيل</span>
      <span>{{ hasZone && deliveryFee !== null ? formatCurrency(deliveryFee, currency) : '—' }}</span>
    </div>
    <div class="d-flex justify-space-between font-weight-bold">
      <span>الإجمالي</span>
      <span class="text-primary text-h6">{{ formatCurrency(estimatedTotal, currency) }}</span>
    </div>
  </v-card>
</template>
