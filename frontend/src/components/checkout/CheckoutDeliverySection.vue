<script setup>
import { formatCurrency } from '@/utils/currency';

const countryCode = defineModel('countryCode', { type: String, required: true });
const city = defineModel('city', { type: String, required: true });
const region = defineModel('region', { type: String, required: true });
const postalCode = defineModel('postalCode', { type: String, required: true });
const zoneId = defineModel('zoneId', { type: [Number, String], default: null });
const addressText = defineModel('addressText', { type: String, required: true });
const landmark = defineModel('landmark', { type: String, required: true });

const props = defineProps({
  countries: { type: Array, required: true },
  zones: { type: Array, required: true },
  deliveryFee: { type: Number, default: null },
  currency: { type: String, default: 'SAR' },
  isLoading: { type: Boolean, default: false },
  requiredRule: { type: Function, required: true },
});

const emit = defineEmits(['country-change']);

function changeCountry(value) {
  zoneId.value = null;
  emit('country-change', value);
}

function zoneTitle(zone) {
  return `${zone.name} — ${formatCurrency(zone.delivery_fee, props.currency)}`;
}
</script>

<template>
  <v-card rounded="lg" class="mb-4 pa-4">
    <h2 class="text-body-1 font-weight-bold mb-3">عنوان التوصيل</h2>
    <v-select
      v-model="countryCode"
      :items="countries"
      item-title="title"
      item-value="code"
      label="الدولة أو الإقليم"
      :rules="[requiredRule]"
      variant="outlined"
      density="compact"
      class="mb-3"
      autocomplete="country"
      id="field-country"
      @update:model-value="changeCountry"
    />

    <v-row dense>
      <v-col cols="12" sm="6">
        <v-text-field
          v-model="city"
          label="المدينة"
          :rules="[requiredRule]"
          variant="outlined"
          density="compact"
          autocomplete="address-level2"
          id="field-city"
        />
      </v-col>
      <v-col cols="12" sm="6">
        <v-text-field
          v-model="region"
          label="المنطقة أو الولاية (اختياري)"
          variant="outlined"
          density="compact"
          autocomplete="address-level1"
          id="field-region"
        />
      </v-col>
      <v-col cols="12">
        <v-text-field
          v-model="postalCode"
          label="الرمز البريدي (اختياري)"
          variant="outlined"
          density="compact"
          autocomplete="postal-code"
          id="field-postal-code"
          dir="ltr"
        />
      </v-col>
    </v-row>

    <v-alert v-if="zones.length === 0 && !isLoading" type="warning" variant="tonal" density="compact" class="mb-3">
      لا توجد رسوم توصيل مفعّلة لهذه الوجهة حالياً. اختر دولة أخرى أو تواصل مع المتجر.
    </v-alert>

    <v-select
      v-model="zoneId"
      :items="zones"
      :item-title="zoneTitle"
      item-value="id"
      label="خيار التوصيل"
      :rules="[requiredRule]"
      variant="outlined"
      density="compact"
      class="mb-3"
      id="field-zone"
      :disabled="zones.length === 0"
      :loading="isLoading"
    />

    <v-alert v-if="deliveryFee !== null" type="info" density="compact" class="mb-3" variant="tonal">
      رسوم التوصيل: <strong>{{ formatCurrency(deliveryFee, currency) }}</strong>
    </v-alert>

    <v-textarea
      v-model="addressText"
      label="العنوان التفصيلي"
      placeholder="الشارع، رقم المبنى، الشقة..."
      :rules="[requiredRule]"
      variant="outlined"
      density="compact"
      rows="2"
      class="mb-3"
      autocomplete="street-address"
      id="field-address"
    />
    <v-text-field
      v-model="landmark"
      label="أقرب معلم (اختياري)"
      variant="outlined"
      density="compact"
      id="field-landmark"
    />
  </v-card>
</template>
