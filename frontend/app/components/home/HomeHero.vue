<script setup lang="ts">
import type { CSSProperties } from 'vue'
import type { HomeSection } from '~/types/homepage'
import banners from '~/assets/data/hero-banners.json'
import { NuxtLink } from '#components'

const props = defineProps<{ section: HomeSection }>()
const slides = computed(() => props.section.items)
const active = ref(0)
const sliderRoot = ref<HTMLElement | null>(null)
const { running } = useSliderAutoplay(sliderRoot, computed(() => slides.value.length), () => move(1))
const slide = computed(() => slides.value[active.value]!)
const image = computed(() => slide.value.image || slide.value.mobile_image)
const desktopArtwork = computed(() => {
  const file = initialFilename(slide.value.image)?.replace('-desktop-v2.webp', '.webp')
  return banners[file as keyof typeof banners]
})
const mobileArtwork = computed(() => {
  const file = initialFilename(slide.value.mobile_image)
  if (!file || !/^(hero-car|care-essentials|hero-paint)-mobile-v1\.webp$/.test(file)) return
  return { left: 535 / 1248 * 100, top: 378 / 638 * 100, width: 308 / 1248 * 100, height: 112 / 638 * 100 }
})
const desktopGuide = computed(() => slide.value.image ? desktopArtwork.value?.secondary : mobileArtwork.value)
const mobileGuide = computed(() => slide.value.mobile_image ? mobileArtwork.value : desktopGuide.value)
const hasGuideLink = computed(() => Boolean(props.section.secondary_link_label && props.section.secondary_link_url))
const imageAlt = computed(() => {
  const description = slide.value.image_alt || `پیشنهاد نوین‌کالر، اسلاید ${formatNumber(active.value + 1)}`
  if (!desktopArtwork.value || (slide.value.mobile_image && !mobileArtwork.value)) return description
  return [slide.value.title, slide.value.accent, slide.value.link_label, description].filter(Boolean).join(' ')
})
const secondaryStyle = computed<CSSProperties>(() => ({
  ...guideStyle('desktop', desktopGuide.value),
  ...guideStyle('mobile', mobileGuide.value),
}))
function initialFilename(url: string | null) {
  return url?.startsWith('/media/homepage/initial/') ? url.split('/').pop() : undefined
}
function guideStyle(viewport: 'desktop' | 'mobile', bounds?: { left: number; top: number; width: number; height: number }) {
  if (!bounds) return
  return {
    [`--${viewport}-left`]: `${bounds.left}%`,
    [`--${viewport}-top`]: `${bounds.top + bounds.height / 2}%`,
    [`--${viewport}-width`]: `${bounds.width}%`,
    [`--${viewport}-height`]: `${bounds.height}%`,
  }
}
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
        <picture v-if="image" :key="slide.id">
          <source v-if="slide.image && slide.mobile_image" media="(max-width: 767px)" :srcset="slide.mobile_image">
          <img :src="image" :alt="imageAlt" :width="(desktopArtwork?.width ?? 1248) * 2" :height="(desktopArtwork?.height ?? 638) * 2" fetchpriority="high" class="hero-photo">
        </picture>
        <span v-else class="hero-placeholder">{{ imageAlt }}</span>
      </component>
      <NuxtLink v-if="hasGuideLink && (desktopGuide || mobileGuide)" :to="section.secondary_link_url" class="hero-secondary-hotspot" :class="{ 'hero-mobile-only': !desktopGuide, 'hero-desktop-only': !mobileGuide }" :style="secondaryStyle" :aria-label="section.secondary_link_label" />
    </div>
    <div class="hero-controls">
      <HomeSliderControls :count="slides.length" :current="active" variant="hero" loop :running="running" @select="active = $event" />
    </div>
    <NuxtLink v-if="hasGuideLink && (!desktopGuide || !mobileGuide)" :to="section.secondary_link_url" class="hero-secondary-link" :class="{ 'hero-mobile-only': desktopGuide, 'hero-desktop-only': mobileGuide }">{{ section.secondary_link_label }}</NuxtLink>
  </section>
</template>

<style scoped>
.home-hero { position: relative; overflow: hidden; border-radius: 2rem; background: #260b0e; color: white; }
.hero-artwork { position: relative; }
.hero-image-link { display: block; }
.hero-photo { display: block; width: 100%; height: auto; }
.hero-placeholder { display: grid; place-items: center; min-height: 200px; padding: 2rem; }
.hero-secondary-hotspot { position: absolute; left: var(--desktop-left); top: var(--desktop-top); width: var(--desktop-width); height: var(--desktop-height); transform: translateY(-50%); border-radius: 14px; }
.hero-controls { position: absolute; bottom: 20px; inset-inline: 16px; }
.hero-secondary-link { display: block; padding: 12px 20px; text-align: center; font-size: .8rem; }
.home-hero:has(.hero-secondary-link:not(.hero-mobile-only)) .hero-controls { position: relative; inset: auto; margin-top: 12px; }
button:focus-visible, a:focus-visible { outline: 2px solid #ffae58; outline-offset: 3px; }
.hero-image-link:focus-visible { outline-offset: -4px; }
@media(max-width: 800px) {
  .home-hero { border-radius: 1.5rem; }
  .hero-controls { position: relative; inset: auto; padding: 8px 16px; }
  .hero-secondary-hotspot { min-width: 24px; min-height: 24px; border-radius: 6px; }
}
@media(max-width: 767px) {
  .hero-secondary-hotspot {
    left: var(--mobile-left);
    top: var(--mobile-top);
    width: var(--mobile-width);
    height: var(--mobile-height);
    min-height: 44px;
  }
  .hero-desktop-only { display: none; }
}
@media(min-width: 768px) { .hero-mobile-only { display: none; } }
@media(prefers-reduced-motion: reduce) { *, *:hover, *::after { transition: none; } }
</style>
