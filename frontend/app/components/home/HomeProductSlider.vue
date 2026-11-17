<script setup lang="ts">
import type { HomeSection } from '~/types/homepage'
import { ArrowLeft, Sparkles } from '@lucide/vue'
import type { ProductListItem } from '~/types/api'

const props = defineProps<{ products: ProductListItem[]; section: HomeSection }>()
const viewport = ref<HTMLElement | null>(null)
const page = ref(0)
const perPage = ref(2)
const pages = computed(() => {
  const groups: ProductListItem[][] = []
  for (let i = 0; i < props.products.length; i += perPage.value) groups.push(props.products.slice(i, i + perPage.value))
  return groups
})
const pageCount = computed(() => pages.value.length)
const sliderRoot = ref<HTMLElement | null>(null)
const { paused, running, autoplayAvailable, toggle } = useSliderAutoplay(sliderRoot, pageCount, () => goTo((page.value + 1) % pageCount.value))
function goTo(index: number) { page.value = Math.max(0, Math.min(index, pageCount.value - 1)) }
watch(pageCount, () => goTo(page.value))
let observer: ResizeObserver | undefined
onMounted(() => {
  if (!viewport.value) return
  observer = new ResizeObserver(([entry]) => {
    if (!entry) return
    const width = entry.contentRect.width
    const next = width >= 900 ? 4 : width >= 600 ? 3 : 2
    if (next !== perPage.value) {
      const firstProduct = page.value * perPage.value
      perPage.value = next
      page.value = Math.max(0, Math.min(Math.floor(firstProduct / next), Math.ceil(props.products.length / next) - 1))
    }
  })
  observer.observe(viewport.value)
})
onBeforeUnmount(() => observer?.disconnect())
let touchStartX = 0
let touchStartY = 0
function onTouchStart(event: TouchEvent) {
  const touch = event.touches[0]
  if (touch) { touchStartX = touch.clientX; touchStartY = touch.clientY }
}
function onTouchEnd(event: TouchEvent) {
  const touch = event.changedTouches[0]
  if (!touch) return
  const dx = touch.clientX - touchStartX
  const dy = touch.clientY - touchStartY
  if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) goTo(page.value + (dx > 0 ? 1 : -1))
}
</script>

<template>
  <section ref="sliderRoot" aria-labelledby="newest-title" aria-roledescription="کاروسل" class="slider-section rounded-[2rem] p-5 sm:p-8 lg:p-10">
    <div class="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div><p class="home-eyebrow">{{ section.eyebrow }}</p><h2 id="newest-title" class="home-title">{{ section.title }} <Sparkles class="inline size-5 text-brand-orange" /></h2><p class="mt-2 text-sm text-muted-foreground">{{ section.description }}</p></div>
      <NuxtLink v-if="section.link_label && section.link_url" :to="section.link_url" class="inline-flex items-center gap-2 text-sm font-bold text-primary">{{ section.link_label }} <ArrowLeft class="size-4" /></NuxtLink>
    </div>
    <div ref="viewport" class="overflow-hidden" @touchstart.passive="onTouchStart" @touchend.passive="onTouchEnd">
      <div class="carousel-track" :style="{ transform: `translateX(${page * 100}%)` }">
        <ul v-for="(group, index) in pages" :key="index" class="carousel-page" :style="{ '--columns': perPage }" :inert="index !== page || undefined" :aria-hidden="index !== page ? 'true' : undefined" :aria-label="`گروه ${index + 1} از ${pageCount}`">
          <li v-for="product in group" :key="product.id"><ProductCard :product="product" /></li>
        </ul>
      </div>
    </div>
    <div v-if="pageCount > 1" class="mt-6">
      <HomeSliderControls :count="pageCount" :current="page" :autoplay="autoplayAvailable" :paused="paused" :running="running" @toggle="toggle" @select="goTo" />
    </div>
  </section>
</template>

<style scoped>
.slider-section { background: radial-gradient(circle at 5% 0%, color-mix(in srgb, var(--brand-orange) 12%, transparent) 0%, transparent 40%), color-mix(in srgb, var(--muted) 75%, var(--background)); border: 1px solid color-mix(in srgb, var(--brand-orange) 15%, var(--border)); }
.carousel-track { display: flex; direction: rtl; transition: transform .5s cubic-bezier(.22, 1, .36, 1); }
.carousel-page { display: grid; grid-template-columns: repeat(var(--columns), minmax(0, 1fr)); gap: 1rem; flex: 0 0 100%; min-width: 0; }
@media (prefers-reduced-motion: reduce) { .carousel-track { transition: none; } }
</style>
