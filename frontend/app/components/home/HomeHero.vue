<script setup lang="ts">
import type { CSSProperties } from 'vue'
import type { HomeSection } from '~/types/homepage'
import { getHomeBannerMobile } from '~/utils/homeBanner'
import banners from '~/assets/data/hero-banners.json'
import { NuxtLink } from '#components'

const props = defineProps<{ section: HomeSection }>()
const slides = computed(() => props.section.items)
const active = ref(0)
const sliderRoot = ref<HTMLElement | null>(null)
const { running } = useSliderAutoplay(sliderRoot, computed(() => slides.value.length), () => move(1))
const slide = computed(() => slides.value[active.value]!)
const artwork = computed(() => {
  const file = slide.value.image?.split('/').pop()?.replace('-desktop-v2.webp', '.webp')
  return banners[file as keyof typeof banners]
})
const mobileImage = computed(() => getHomeBannerMobile(slide.value.image))
const imageAlt = computed(() => {
  const description = slide.value.image_alt || `پیشنهاد نوین‌کالر، اسلاید ${formatNumber(active.value + 1)}`
  if (!mobileImage.value) return description
  return [slide.value.title, slide.value.accent, slide.value.link_label, description].filter(Boolean).join(' ')
})
const secondaryStyle = computed<CSSProperties | undefined>(() => {
  const rect = artwork.value?.secondary
  return rect && {
    '--secondary-left': `${rect.left}%`,
    '--secondary-top': `${rect.top}%`,
    '--secondary-width': `${rect.width}%`,
    '--secondary-height': `${rect.height}%`,
  }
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
    <div class="hero-artwork" :class="{ 'hero-artwork--mobile': mobileImage }" @touchstart.passive="onTouchStart" @touchend.passive="onTouchEnd" @touchcancel="touchStart = undefined">
      <component :is="slide.link_url ? NuxtLink : 'div'" :to="slide.link_url || undefined" class="hero-image-link" :aria-label="slide.link_url ? imageAlt : undefined">
        <picture v-if="slide.image" :key="slide.image">
          <source v-if="mobileImage" media="(max-width: 767px)" :srcset="mobileImage">
          <img :src="slide.image" :alt="imageAlt" :width="artwork ? artwork.width * 2 : 2496" :height="artwork ? artwork.height * 2 : 1276" fetchpriority="high" class="hero-photo">
        </picture>
        <span v-else class="hero-placeholder">{{ imageAlt }}</span>
      </component>
      <NuxtLink v-if="artwork && section.secondary_link_label && section.secondary_link_url" :to="section.secondary_link_url" class="hero-secondary-hotspot" :style="secondaryStyle" :aria-label="section.secondary_link_label" />
    </div>
    <div class="hero-controls">
      <HomeSliderControls :count="slides.length" :current="active" variant="hero" loop :running="running" @select="active = $event" />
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
.hero-secondary-hotspot { position: absolute; left: var(--secondary-left); top: var(--secondary-top); width: var(--secondary-width); height: var(--secondary-height); border-radius: 14px; }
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
@media(max-width: 767px) {
  /* The guide button spans x=535–843 and is centered at y=434 in the 1248 × 638 artwork. */
  .hero-artwork--mobile .hero-secondary-hotspot {
    left: calc(535 / 1248 * 100%);
    top: calc(434 / 638 * 100%);
    width: calc(308 / 1248 * 100%);
    height: calc(112 / 638 * 100%);
    min-height: 44px;
    transform: translateY(-50%);
  }
}
@media(prefers-reduced-motion: reduce) { *, *:hover, *::after { transition: none; } }
</style>
