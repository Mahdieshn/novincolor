<script setup lang="ts">
import { CircleCheck, CircleAlert, Info, TriangleAlert, X } from '@lucide/vue'
import { Badge } from '@/components/ui/badge'
import type { ToastItem, ToastType } from '~/composables/useToast'

// Mounted once in app.vue. Each message is a badge whose bottom line is the countdown timer;
// when the timer ends the badge is removed and fades out. Hovering pauses the timer, the close
// button or a sideways swipe dismisses it early.
const { toasts, dismiss } = useToast()

// The badge itself follows the theme (card colors); only the icon and timer line carry the type color.
const accent: Record<ToastType, { text: string; bg: string }> = {
  success: { text: 'text-green-600 dark:text-green-400', bg: 'bg-green-600 dark:bg-green-400' },
  error: { text: 'text-destructive', bg: 'bg-destructive' },
  info: { text: 'text-primary', bg: 'bg-primary' },
  warning: { text: 'text-amber-600 dark:text-amber-400', bg: 'bg-amber-600 dark:bg-amber-400' },
}
const icons = { success: CircleCheck, error: CircleAlert, info: Info, warning: TriangleAlert }

function runAction(t: ToastItem) {
  t.action?.onClick?.()
  dismiss(t.id)
}

// Swipe to dismiss: follow the finger sideways; past the threshold the toast is dismissed.
const SWIPE_DISMISS_PX = 70
const drag = reactive<{ id: number | null; startX: number; dx: number }>({ id: null, startX: 0, dx: 0 })

function onPointerDown(e: PointerEvent, t: ToastItem) {
  if ((e.target as HTMLElement).closest('button, a')) return
  drag.id = t.id
  drag.startX = e.clientX
  drag.dx = 0
  ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
}
function onPointerMove(e: PointerEvent, t: ToastItem) {
  if (drag.id === t.id) drag.dx = e.clientX - drag.startX
}
function onPointerEnd(t: ToastItem) {
  if (drag.id !== t.id) return
  const far = Math.abs(drag.dx) > SWIPE_DISMISS_PX
  drag.id = null
  drag.dx = 0
  if (far) dismiss(t.id)
}
const dragStyle = (t: ToastItem) =>
  drag.id === t.id && drag.dx ? { transform: `translateX(${drag.dx}px)`, opacity: String(1 - Math.min(Math.abs(drag.dx) / 200, 0.6)), transition: 'none' } : undefined
</script>

<template>
  <div class="pointer-events-none fixed inset-x-0 top-8 z-[100] sm:top-auto sm:bottom-10 flex flex-col items-center gap-2 px-4" aria-live="polite">
    <TransitionGroup name="toast">
      <Badge
        v-for="t in toasts"
        :key="t.id"
        :role="t.type === 'error' ? 'alert' : 'status'"
        variant="outline"
        :style="dragStyle(t)"
        :data-paused="drag.id === t.id ? '' : undefined"
        class="toast pointer-events-auto relative max-w-full cursor-default touch-pan-y select-none whitespace-normal rounded-xl border bg-card py-3 ps-4 pe-2 text-sm font-medium text-card-foreground shadow-lg"
        @pointerdown="onPointerDown($event, t)"
        @pointermove="onPointerMove($event, t)"
        @pointerup="onPointerEnd(t)"
        @pointercancel="onPointerEnd(t)"
      >
        <component :is="icons[t.type]" :class="['!size-5 shrink-0', accent[t.type].text]" aria-hidden="true" />
        <span>{{ t.message }}</span>

        <NuxtLink
          v-if="t.action?.to"
          :to="t.action.to"
          class="ms-1 shrink-0 rounded-sm font-semibold text-primary underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
          @click="dismiss(t.id)"
        >
          {{ t.action.label }}
        </NuxtLink>
        <button
          v-else-if="t.action"
          type="button"
          class="ms-1 shrink-0 cursor-pointer rounded-sm font-semibold text-primary underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
          @click="runAction(t)"
        >
          {{ t.action.label }}
        </button>

        <button
          type="button"
          class="ms-1 inline-flex size-6 shrink-0 cursor-pointer items-center justify-center rounded-full text-muted-foreground hover:bg-muted hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring"
          aria-label="بستن"
          @click="dismiss(t.id)"
        >
          <X class="!size-4" aria-hidden="true" />
        </button>

        <span
          v-if="t.duration > 0"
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
.toast:hover .toast-timer,
.toast:focus-within .toast-timer,
.toast[data-paused] .toast-timer {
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
