<script setup lang="ts">
import { CircleCheck, CircleAlert, Info, TriangleAlert } from '@lucide/vue'
import { Badge } from '@/components/ui/badge'
import type { ToastType } from '~/composables/useToast'

// Mounted once in app.vue. Each message is a badge whose bottom line is the countdown timer;
// when the timer ends the badge is removed and fades out. Hovering pauses the timer.
const { toasts, dismiss } = useToast()

// The badge itself follows the theme (card colors); only the icon and timer line carry the type color.
const accent: Record<ToastType, { text: string; bg: string }> = {
  success: { text: 'text-green-600 dark:text-green-400', bg: 'bg-green-600 dark:bg-green-400' },
  error: { text: 'text-destructive', bg: 'bg-destructive' },
  info: { text: 'text-primary', bg: 'bg-primary' },
  warning: { text: 'text-amber-600 dark:text-amber-400', bg: 'bg-amber-600 dark:bg-amber-400' },
}
const icons = { success: CircleCheck, error: CircleAlert, info: Info, warning: TriangleAlert }
</script>

<template>
  <div class="pointer-events-none fixed inset-x-0 top-8 z-[100] sm:top-auto sm:bottom-10 flex flex-col items-center gap-2 px-4" aria-live="polite">
    <TransitionGroup name="toast">
      <Badge
        v-for="t in toasts"
        :key="t.id"
        :role="t.type === 'error' ? 'alert' : 'status'"
        variant="outline"
        class="pointer-events-auto relative max-w-full cursor-default whitespace-normal rounded-xl border bg-card px-4 py-3 text-sm font-medium text-card-foreground shadow-lg"
      >
        <component :is="icons[t.type]" :class="['!size-5 shrink-0', accent[t.type].text]" aria-hidden="true" />
        <span>{{ t.message }}</span>
        <span
          :class="['toast-timer absolute bottom-0 end-0 h-[3px]', accent[t.type].bg]"
          :style="{ animationDuration: `${t.duration}ms` }"
          @animationend="dismiss(t.id)"
        />
      </Badge>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-timer {
  width: 100%;
  animation: toast-countdown linear forwards;
}
.pointer-events-auto:hover .toast-timer {
  animation-play-state: paused;
}
@keyframes toast-countdown {
  to { width: 0; }
}
.toast-enter-active,
.toast-leave-active {
  transition: opacity 0.4s ease, transform 0.4s ease;
}
.toast-enter-from {
  opacity: 0;
  transform: translateY(-8px);
}
.toast-leave-to {
  opacity: 0;
}
/* Desktop shows toasts at the bottom, so they slide in from below. */
@media (min-width: 640px) {
  .toast-enter-from { transform: translateY(8px); }
}
@media (prefers-reduced-motion: reduce) {
  .toast-enter-active, .toast-leave-active { transition: opacity 0.2s ease; }
  .toast-enter-from { transform: none; }
}
</style>
