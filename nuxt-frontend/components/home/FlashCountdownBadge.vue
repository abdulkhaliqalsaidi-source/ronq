<script setup lang="ts">
import { computed, onMounted, onUnmounted, shallowRef } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'

const { isArabic } = useAppLocale()

function secondsUntilMidnight(): number {
  const now = new Date()
  const end = new Date(now)
  end.setHours(23, 59, 59, 999)
  return Math.max(0, Math.floor((end.getTime() - now.getTime()) / 1000))
}

// Keep deterministic initial SSR value so server & initial hydration match cleanly
const remainingSeconds = shallowRef(3600)
let timerId: ReturnType<typeof setInterval> | null = null

const parts = computed(() => {
  const total = remainingSeconds.value
  const hours = String(Math.floor(total / 3600)).padStart(2, '0')
  const minutes = String(Math.floor((total % 3600) / 60)).padStart(2, '0')
  const seconds = String(total % 60).padStart(2, '0')
  return { hours, minutes, seconds }
})

onMounted(() => {
  remainingSeconds.value = secondsUntilMidnight()
  timerId = setInterval(() => {
    remainingSeconds.value = remainingSeconds.value > 0 ? remainingSeconds.value - 1 : secondsUntilMidnight()
  }, 1000)
})

onUnmounted(() => {
  if (timerId !== null) clearInterval(timerId)
})
</script>

<template>
  <div class="flash-timer" aria-label="الوقت المتبقي للعروض">
    <span class="timer-label">{{ isArabic ? 'ينتهي خلال' : 'Ends in' }}</span>
    <div class="timer-boxes tabular-nums" dir="ltr">
      <span class="time-box">{{ parts.hours }}</span>
      <span class="time-sep">:</span>
      <span class="time-box">{{ parts.minutes }}</span>
      <span class="time-sep">:</span>
      <span class="time-box">{{ parts.seconds }}</span>
    </div>
  </div>
</template>

<style scoped>
.flash-timer {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.timer-label {
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--midad-primary);
}

.timer-boxes {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}

.time-box {
  background: #181818;
  color: #ffffff;
  font-size: 0.78rem;
  font-weight: 800;
  min-width: 28px;
  height: 26px;
  border-radius: 6px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding-inline: 4px;
}

.time-sep {
  color: #181818;
  font-weight: 900;
  font-size: 0.85rem;
}
</style>
