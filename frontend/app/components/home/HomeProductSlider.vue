<script setup lang="ts">
import type { HomeSection } from '~/types/homepage'
import { ArrowLeft, Sparkles } from '@lucide/vue'
import type { ProductListItem } from '~/types/api'

const props = defineProps<{ products: ProductListItem[]; section: HomeSection }>()
const viewport = ref<HTMLElement | null>(null)
const track = ref<HTMLElement | null>(null)
const page = ref(0)
// Columns come from CSS container queries (see <style>), so the server renders the right grid with no layout jump;
// the script only reads the value back to know how many products make one page.
const perPage = ref(2)
const ready = ref(false)
const pageCount = computed(() => Math.ceil(props.products.length / perPage.value))
const sliderRoot = ref<HTMLElement | null>(null)
const { running } = useSliderAutoplay(sliderRoot, pageCount, () => goTo((page.value + 1) % pageCount.value))
function goTo(index: number) { page.value = Math.max(0, Math.min(index, pageCount.value - 1)) }
watch(pageCount, () => goTo(page.value))
let observer: ResizeObserver | undefined
onMounted(() => {
  if (!viewport.value || !track.value) return
  observer = new ResizeObserver(() => {
    const next = Number.parseInt(getComputedStyle(track.value!).getPropertyValue('--columns'), 10) || 2
    if (next !== perPage.value) {
      const firstProduct = page.value * perPage.value
      perPage.value = next
      page.value = Math.max(0, Math.min(Math.floor(firstProduct / next), Math.ceil(props.products.length / next) - 1))
    }
    ready.value = true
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
  <section ref="sliderRoot" :aria-labelledby="`${section.key}-title`" aria-roledescription="کاروسل" class="slider-section rounded-[1.75rem] p-4 sm:p-6">
    <div class="mb-4 flex flex-wrap items-end justify-between gap-x-4 gap-y-2">
      <div><p class="home-eyebrow">{{ section.eyebrow }}</p><h2 :id="`${section.key}-title`" class="home-title !mt-1 !text-[1.4rem] sm:!text-[1.6rem]">{{ section.title }} <Sparkles class="inline size-5 text-brand-orange" /></h2><p class="mt-1 text-sm text-muted-foreground">{{ section.description }}</p></div>
      <NuxtLink v-if="section.link_label && section.link_url" :to="section.link_url" class="inline-flex items-center gap-2 text-sm font-bold text-primary">{{ section.link_label }} <ArrowLeft class="size-4" /></NuxtLink>
    </div>
    <div ref="viewport" class="carousel-viewport overflow-hidden" @touchstart.passive="onTouchStart" @touchend.passive="onTouchEnd">
      <ul ref="track" class="carousel-track" :style="{ transform: `translateX(${page * 100}%)` }">
        <li v-for="(product, index) in products" :key="product.id" :inert="ready && Math.floor(index / perPage) !== page || undefined">
          <ProductCard :product="product" />
        </li>
      </ul>
    </div>
    <div v-if="ready && pageCount > 1" class="mt-3">
      <HomeSliderControls :count="pageCount" :current="page" :running="running" @select="goTo" />
    </div>
  </section>
</template>

<style scoped>
.slider-section { background: radial-gradient(circle at 5% 0%, color-mix(in srgb, var(--brand-orange) 12%, transparent) 0%, transparent 40%), color-mix(in srgb, var(--muted) 75%, var(--background)); border: 1px solid color-mix(in srgb, var(--brand-orange) 15%, var(--border)); }
.carousel-viewport { container-type: inline-size; }
.carousel-track { --columns: 2; display: flex; direction: rtl; margin-inline: -.375rem; transition: transform .5s cubic-bezier(.22, 1, .36, 1); }
.carousel-track > li { flex: 0 0 calc(100% / var(--columns)); min-width: 0; padding-inline: .375rem; }
@container (min-width: 520px) { .carousel-track { --columns: 3; } }
@container (min-width: 760px) { .carousel-track { --columns: 4; } }
@container (min-width: 1000px) { .carousel-track { --columns: 5; } }
@media (prefers-reduced-motion: reduce) { .carousel-track { transition: none; } }
</style>
