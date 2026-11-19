<script setup>
const paymentMethodId = defineModel('paymentMethodId', { type: [Number, String], default: null });
const referenceNumber = defineModel('referenceNumber', { type: String, required: true });
const receiptImage = defineModel('receiptImage', { default: null });

defineProps({
  methods: { type: Array, required: true },
  selectedMethod: { type: Object, default: null },
  isWalletPayment: { type: Boolean, default: false },
  requiredRule: { type: Function, required: true },
});

const emit = defineEmits(['copy-account']);
</script>

<template>
  <v-card rounded="lg" class="mb-4 pa-4">
    <h2 class="text-body-1 font-weight-bold mb-3">طريقة الدفع</h2>
    <v-radio-group v-model="paymentMethodId" :rules="[requiredRule]" id="field-payment-method">
      <v-radio
        v-for="method in methods"
        :key="method.id"
        :label="method.name"
        :value="method.id"
        :id="`payment-method-${method.id}`"
      />
    </v-radio-group>

    <template v-if="isWalletPayment && selectedMethod">
      <v-divider class="my-3" />
      <v-alert type="info" variant="tonal" density="compact" class="mb-3">
        {{ selectedMethod.instructions || 'حوّل المبلغ إلى الرقم التالي:' }}
      </v-alert>
      <div class="d-flex align-center gap-2 mb-3">
        <v-chip color="primary" variant="elevated" class="text-h6 pa-4">{{ selectedMethod.account_number }}</v-chip>
        <v-btn icon="mdi-content-copy" variant="text" size="small" aria-label="نسخ رقم الحساب" @click="emit('copy-account')" />
      </div>
      <v-text-field v-model="referenceNumber" label="رقم العملية (اختياري)" variant="outlined" density="compact" class="mb-3" id="field-reference-number" />
      <v-file-input
        v-model="receiptImage"
        label="صورة الإيصال (اختياري)"
        accept="image/*"
        variant="outlined"
        density="compact"
        prepend-icon="mdi-camera"
        id="field-receipt-image"
      />
    </template>
  </v-card>
</template>
