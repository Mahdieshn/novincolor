<script setup lang="ts">
import { Check } from '@lucide/vue'
import type { OrderStatus } from '~/types/api'

// Progress of one order along ORDER_STEPS: done steps are ticked, the current one is highlighted.
const props = defineProps<{ status: OrderStatus }>()
const current = computed(() => ORDER_STEPS.findIndex((s) => s.status === props.status))
</script>

<template>
  <ol class="mt-6 grid grid-cols-4" aria-label="مراحل سفارش">
    <li
      v-for="(step, i) in ORDER_STEPS" :key="step.status"
      class="relative flex flex-col items-center gap-2 text-center"
      :aria-current="i === current ? 'step' : undefined"
    >
      <!-- Line back to the previous step: starts at this step's centre and runs right (steps go right to left). -->
      <span
        v-if="i > 0"
        class="absolute left-1/2 top-[1.0625rem] h-0.5 w-full overflow-hidden bg-border"
        aria-hidden="true"
      >
        <span
          class="step-fill block h-full w-full bg-primary"
          :style="{ transform: i <= current ? 'scaleX(1)' : 'scaleX(0)', transitionDelay: `${i * 0.15}s` }"
        />
      </span>
      <span
        class="relative z-10 grid size-9 place-items-center rounded-full border-2 text-sm font-bold transition-colors duration-500"
        :class="i < current
          ? 'border-primary bg-primary text-primary-foreground'
          : i === current
            ? 'border-primary bg-card text-primary ring-4 ring-primary/15'
            : 'border-border bg-card text-muted-foreground'"
      >
        <Check v-if="i < current" class="size-4" aria-hidden="true" />
        <template v-else>{{ formatNumber(i + 1) }}</template>
      </span>
      <span class="text-[0.7rem] leading-4 sm:text-xs" :class="i === current ? 'font-bold' : 'text-muted-foreground'">
        {{ step.label }}
      </span>
    </li>
  </ol>
</template>

<style scoped>
/* The line runs right to left, so it grows from the right edge. */
.step-fill { transform-origin: right; transition: transform 0.6s ease; }
@media (prefers-reduced-motion: reduce) { .step-fill { transition: none; } }
</style>
