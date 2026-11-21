<script setup>
import { computed } from 'vue'
import { useCatalogStore } from '@/stores/catalog'

const catalogStore = useCatalogStore()
const isYemenMode = computed(() => catalogStore.storeSettings?.operating_country === 'YE')

const customerName = defineModel('customerName', { type: String, required: true });
const phone = defineModel('phone', { type: String, required: true });

defineProps({
  requiredRule: { type: Function, required: true },
  phoneRule: { type: Function, required: true },
});
</script>

<template>
  <v-card rounded="lg" class="mb-4 pa-4">
    <h2 class="text-body-1 font-weight-bold mb-3">بيانات العميل</h2>
    <v-text-field
      v-model="customerName"
      label="الاسم الكامل"
      :rules="[requiredRule]"
      variant="outlined"
      density="compact"
      class="mb-3"
      id="field-name"
      autocomplete="name"
    />
    <v-text-field
      v-model="phone"
      label="رقم الهاتف بصيغته الدولية"
      :placeholder="isYemenMode ? '+9677XXXXXXXX' : '+9665XXXXXXXX'"
      :hint="isYemenMode ? 'أدخل رقم الهاتف اليمني مع رمز الدولة ‎+967 أو الرقم المحلي.' : 'أضف رمز الدولة، مثل ‎+966 أو ‎+1. يقبل أرقام السعودية المحلية أيضاً.'"
      persistent-hint
      :rules="[requiredRule, phoneRule]"
      variant="outlined"
      density="compact"
      type="tel"
      autocomplete="tel"
      id="field-phone"
      dir="ltr"
    />
  </v-card>
</template>
