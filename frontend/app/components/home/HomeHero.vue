<script setup lang="ts">
import type { CSSProperties } from 'vue'
import type { HomeSection } from '~/types/homepage'
import banners from '~/assets/data/hero-banners.json'
import { NuxtLink } from '#components'

const props = defineProps<{ section: HomeSection }>()
const slides = computed(() => props.section.items)
const active = ref(0)
const sliderRoot = ref<HTMLElement | null>(null)
const { paused, running, autoplayAvailable, toggle } = useSliderAutoplay(sliderRoot, computed(() => slides.value.length), () => move(1))
const slide = computed(() => slides.value[active.value]!)
const artwork = computed(() => banners[slide.value.image?.split('/').pop() as keyof typeof banners])
const imageAlt = computed(() => slide.value.image_alt || `پیشنهاد نوین‌کالر، اسلاید ${formatNumber(active.value + 1)}`)
const secondaryStyle = computed<CSSProperties | undefined>(() => {
  const rect = artwork.value?.secondary
  return rect && { left: `${rect.left}%`, top: `${rect.top}%`, width: `${rect.width}%`, height: `${rect.height}%` }
})
watch(() => slides.value.length, (count) => { active.value = Math.max(0, Math.min(active.value, count - 1)) })
function move(step: number) { active.value = (active.value + step + slides.value.length) % slides.value.length }
let touchStart: { x: number; y: number } | undefined
function onTouchStart(event: TouchEvent) {
  const touch = event.touches.length === 1 ? event.touches[0] : undefined
  touchStart = touch ? { x: touch.clientX, y: touch.clientY } : undefined
}
function onTouchEnd(event: TouchEvent) {
  const start = touchStart
  touchStart = undefined
  const touch = event.changedTouches[0]
  if (!start || !touch) return
  const dx = touch.clientX - start.x
  const dy = touch.clientY - start.y
  if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) move(dx > 0 ? 1 : -1)
}
</script>

<template>
  <section ref="sliderRoot" class="home-hero" aria-label="پیشنهادهای نوین‌کالر" aria-roledescription="اسلایدر">
    <h1 class="sr-only">{{ section.title || 'رنگ و محصولات مراقبت خودرو از نوین‌کالر' }}</h1>
    <div class="hero-artwork" @touchstart.passive="onTouchStart" @touchend.passive="onTouchEnd" @touchcancel="touchStart = undefined">
      <component :is="slide.link_url ? NuxtLink : 'div'" :to="slide.link_url || undefined" class="hero-image-link" :aria-label="slide.link_url ? imageAlt : undefined">
        <img v-if="slide.image" :key="slide.image" :src="slide.image" :alt="imageAlt" :width="artwork ? artwork.width * 2 : 2496" :height="artwork ? artwork.height * 2 : 1276" fetchpriority="high" class="hero-photo">
        <span v-else class="hero-placeholder">{{ imageAlt }}</span>
      </component>
      <NuxtLink v-if="artwork && section.secondary_link_label && section.secondary_link_url" :to="section.secondary_link_url" class="hero-secondary-hotspot" :style="secondaryStyle" :aria-label="section.secondary_link_label" />
    </div>
    <div class="hero-controls">
      <HomeSliderControls :count="slides.length" :current="active" variant="hero" loop :autoplay="autoplayAvailable" :paused="paused" :running="running" @toggle="toggle" @select="active = $event" />
    </div>
    <NuxtLink v-if="!artwork && section.secondary_link_label && section.secondary_link_url" :to="section.secondary_link_url" class="hero-secondary-link">{{ section.secondary_link_label }}</NuxtLink>
  </section>
</template>

<style scoped>
.home-hero { position: relative; overflow: hidden; border-radius: 2rem; background: #260b0e; color: white; }
.hero-artwork { position: relative; }
.hero-image-link { display: block; }
.hero-photo { display: block; width: 100%; height: auto; }
.hero-placeholder { display: grid; place-items: center; min-height: 200px; padding: 2rem; }
.hero-secondary-hotspot { position: absolute; border-radius: 14px; }
.hero-controls { position: absolute; bottom: 20px; inset-inline: 16px; }
.hero-secondary-link { display: block; padding: 12px 20px; text-align: center; font-size: .8rem; }
.home-hero:has(.hero-secondary-link) .hero-controls { position: relative; inset: auto; margin-top: 12px; }
button:focus-visible, a:focus-visible { outline: 2px solid #ffae58; outline-offset: 3px; }
.hero-image-link:focus-visible { outline-offset: -4px; }
@media(max-width: 800px) {
  .home-hero { border-radius: 1.5rem; }
  .hero-controls { position: relative; inset: auto; padding: 8px 16px; }
  .hero-secondary-hotspot { min-width: 24px; min-height: 24px; border-radius: 6px; }
}
@media(prefers-reduced-motion: reduce) { *, *:hover, *::after { transition: none; } }
</style>
