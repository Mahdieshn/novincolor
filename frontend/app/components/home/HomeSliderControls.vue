<script setup lang="ts">
import { ChevronLeft, ChevronRight, Pause, Play } from '@lucide/vue'

const props = withDefaults(defineProps<{
  count: number
  current: number
  variant?: 'hero' | 'products'
  loop?: boolean
  autoplay?: boolean
  paused?: boolean
  running?: boolean
}>(), { variant: 'products', loop: false })
const emit = defineEmits<{ select: [index: number]; toggle: [] }>()
function move(step: number) {
  const next = props.current + step
  emit('select', props.loop ? (next + props.count) % props.count : Math.max(0, Math.min(next, props.count - 1)))
}
</script>

<template>
  <div v-if="count > 1" class="slider-controls" :class="`slider-controls--${variant}`" role="group" aria-label="کنترل اسلایدر" dir="rtl" @keydown.left.prevent="move(1)" @keydown.right.prevent="move(-1)">
    <button v-if="autoplay" type="button" class="slider-arrow" data-autoplay-toggle :aria-label="paused ? 'ادامه پخش خودکار' : 'توقف پخش خودکار'" @click="emit('toggle')"><component :is="paused ? Play : Pause" aria-hidden="true" class="size-4" /></button>
    <button type="button" class="slider-arrow" aria-label="اسلاید قبلی" :disabled="!loop && current === 0" @click="move(-1)"><ChevronRight aria-hidden="true" class="size-5" /></button>
    <div class="slider-dots" role="group" aria-label="انتخاب اسلاید">
      <button v-for="index in count" :key="index" type="button" class="slider-dot" :class="{ active: current === index - 1 }" :aria-label="`نمایش اسلاید ${formatNumber(index)}`" :aria-current="current === index - 1 ? 'true' : undefined" @click="emit('select', index - 1)" />
    </div>
    <button type="button" class="slider-arrow" aria-label="اسلاید بعدی" :disabled="!loop && current === count - 1" @click="move(1)"><ChevronLeft aria-hidden="true" class="size-5" /></button>
    <span class="sr-only" :aria-live="running ? 'off' : 'polite'" aria-atomic="true">اسلاید {{ formatNumber(current + 1) }} از {{ formatNumber(count) }}</span>
  </div>
</template>

<style scoped>
.slider-controls { --dot-muted: color-mix(in srgb, var(--primary) 25%, transparent); --dot-active: var(--primary); --dot-width: 28px; display: flex; align-items: center; justify-content: center; gap: 12px; width: fit-content; max-width: 100%; margin-inline: auto; }
.slider-controls--hero { --dot-muted: #ffffff50; --dot-active: #ffae58; --dot-width: 30px; padding: 4px; border: 1px solid #ffffff20; border-radius: 999px; background: #260b0ee8; color: white; box-shadow: 0 4px 20px #00000018; }
.slider-arrow { display: grid; place-items: center; flex: 0 0 44px; width: 44px; height: 44px; border-radius: 50%; color: inherit; background: transparent; border: 1px solid transparent; cursor: pointer; transition: background .2s, border-color .2s, opacity .2s; }
.slider-arrow:not(:disabled):hover { background: color-mix(in srgb, var(--primary) 8%, transparent); border-color: color-mix(in srgb, var(--primary) 18%, transparent); }
.slider-controls--hero .slider-arrow:hover { background: #ffffff12; border-color: #ffffff25; }
.slider-arrow:not(:disabled):active { background: color-mix(in srgb, var(--primary) 15%, transparent); }
.slider-controls--hero .slider-arrow:active { background: #ffffff25; }
.slider-arrow:disabled { opacity: .3; cursor: default; }
.slider-dots { display: flex; align-items: center; gap: 0; min-width: 0; overflow-x: auto; padding: 4px; }
.slider-dot { position: relative; display: grid; place-items: center; flex: 0 0 24px; width: 24px; height: 36px; padding: 0; border-radius: 999px; cursor: pointer; background: transparent; }
.slider-dot::after { content: ''; position: absolute; width: 8px; height: 8px; border-radius: 999px; background: var(--dot-muted); transition: width .25s, background .25s; }
.slider-dot.active { flex-basis: 40px; width: 40px; }
.slider-dot.active::after { width: var(--dot-width); background: var(--dot-active); }
.slider-dot:not(.active):hover::after { background: var(--dot-active); }
.slider-arrow:focus-visible, .slider-dot:focus-visible { outline: 2px solid var(--dot-active); outline-offset: -2px; }
@media (prefers-reduced-motion: reduce) { .slider-arrow, .slider-dot::after { transition: none; } }
</style>
