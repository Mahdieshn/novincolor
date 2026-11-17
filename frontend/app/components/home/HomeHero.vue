<script setup lang="ts">
import type { CSSProperties } from 'vue'
import type { HomeSection } from '~/types/homepage'
import { ChevronLeft, ChevronRight } from '@lucide/vue'
import banners from '~/assets/data/hero-banners.json'
import { NuxtLink } from '#components'

const props = defineProps<{ section: HomeSection }>()
const slides = computed(() => props.section.items)
const active = ref(0)
const slide = computed(() => slides.value[active.value]!)
const artwork = computed(() => banners[slide.value.image?.split('/').pop() as keyof typeof banners])
const imageAlt = computed(() => [slide.value.title, slide.value.accent, slide.value.description, slide.value.image_alt].filter(Boolean).join(' '))
const secondaryStyle = computed<CSSProperties | undefined>(() => {
  const rect = artwork.value?.secondary
  return rect && { left: `${rect.left}%`, top: `${rect.top}%`, width: `${rect.width}%`, height: `${rect.height}%` }
})
watch(() => slides.value.length, (count) => { active.value = Math.max(0, Math.min(active.value, count - 1)) })
function move(step: number) { active.value = (active.value + step + slides.value.length) % slides.value.length }
</script>

<template>
  <section class="home-hero" aria-label="پیشنهادهای نوین‌کالر" aria-roledescription="اسلایدر" @keydown.left.prevent="move(1)" @keydown.right.prevent="move(-1)">
    <h1 class="sr-only">{{ section.title || 'رنگ و محصولات مراقبت خودرو از نوین‌کالر' }}</h1>
    <div class="hero-artwork" aria-live="polite" aria-atomic="true">
      <component :is="slide.link_url ? NuxtLink : 'div'" :to="slide.link_url || undefined" class="hero-image-link" :aria-label="slide.link_url ? `${slide.link_label}: ${slide.title} ${slide.accent}` : undefined">
        <img v-if="slide.image" :key="slide.image" :src="slide.image" :alt="imageAlt" :width="artwork ? artwork.width * 2 : 2496" :height="artwork ? artwork.height * 2 : 1276" fetchpriority="high" class="hero-photo">
        <span v-else class="hero-placeholder">{{ slide.title }} {{ slide.accent }}</span>
      </component>
      <NuxtLink v-if="artwork && section.secondary_link_label && section.secondary_link_url" :to="section.secondary_link_url" class="hero-secondary-hotspot" :style="secondaryStyle" :aria-label="section.secondary_link_label" />
    </div>
    <div class="hero-controls">
      <div class="flex items-center gap-2" aria-label="انتخاب اسلاید"><button v-for="(item, index) in slides" :key="item.id" type="button" class="hero-dot" :class="{ active: active === index }" :aria-label="`اسلاید ${formatNumber(index + 1)}: ${item.title} ${item.accent}`" :aria-current="active === index ? 'true' : undefined" @click="active = index" /></div>
      <NuxtLink v-if="!artwork && section.secondary_link_label && section.secondary_link_url" :to="section.secondary_link_url" class="text-xs">{{ section.secondary_link_label }}</NuxtLink>
      <div class="flex items-center gap-3"><span class="text-xs text-white/65">{{ formatNumber(active + 1) }} / {{ formatNumber(slides.length) }}</span><button type="button" class="hero-arrow" aria-label="اسلاید قبلی" @click="move(-1)"><ChevronRight class="size-4" /></button><button type="button" class="hero-arrow" aria-label="اسلاید بعدی" @click="move(1)"><ChevronLeft class="size-4" /></button></div>
    </div>
  </section>
</template>

<style scoped>
.home-hero { position: relative; overflow: hidden; border-radius: 2rem; background: #260b0e; color: white; }
.hero-artwork { position: relative; }
.hero-image-link { display: block; }
.hero-photo { display: block; width: 100%; height: auto; }
.hero-placeholder { display: grid; place-items: center; min-height: 200px; padding: 2rem; }
.hero-secondary-hotspot { position: absolute; border-radius: 14px; }
.hero-controls { position: absolute; bottom: 0; inset-inline: 40px; border-top: 1px solid #ffffff25; display: flex; align-items: center; justify-content: space-between; padding-block: 18px; }
.hero-arrow { display: grid; place-items: center; width: 34px; height: 34px; border: 1px solid #ffffff40; border-radius: 50%; cursor: pointer; }.hero-arrow:hover { background: #ffffff20; }
.hero-dot { position: relative; display: grid; place-items: center; width: 8px; height: 8px; padding: 0; cursor: pointer; }.hero-dot::before { content: ''; position: absolute; width: 24px; height: 34px; }.hero-dot::after { content: ''; width: 8px; height: 8px; background: #ffffff50; border-radius: 20px; transition: width .2s; }.hero-dot.active { width: 30px; }.hero-dot.active::after { width: 30px; background: #ffae58; }
button:focus-visible, a:focus-visible { outline: 2px solid #ffae58; outline-offset: 3px; }
.hero-image-link:focus-visible { outline-offset: -4px; }
@media(max-width: 800px) {
  .home-hero { border-radius: 1.5rem; }
  .hero-controls { position: relative; inset: auto; margin-inline: 16px; padding-block: 6px; min-height: 56px; gap: 12px; }
  .hero-arrow { width: 44px; height: 44px; }
  .hero-dot { width: 24px; height: 44px; }
  .hero-secondary-hotspot { min-width: 24px; min-height: 24px; border-radius: 6px; }
}
@media(prefers-reduced-motion: reduce) { *, *:hover, *::after { transition: none; } }
</style>
