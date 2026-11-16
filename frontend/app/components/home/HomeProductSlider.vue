<script setup lang="ts">
import { ArrowLeft, ChevronLeft, ChevronRight, Sparkles } from '@lucide/vue'
import type { ProductListItem } from '~/types/api'
defineProps<{ products: ProductListItem[] }>()
const track = ref<HTMLElement | null>(null)
function move(direction: number) {
  const el = track.value
  if (!el) return
  const card = el.querySelector<HTMLElement>('li')
  const step = card ? card.offsetWidth + 16 : el.clientWidth
  el.scrollBy({ left: direction * step, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' })
}
</script>
<template>
  <section aria-labelledby="newest-title" class="slider-section rounded-[2rem] p-5 sm:p-8 lg:p-10">
    <div class="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div><p class="text-xs font-bold tracking-wider text-[#ad5a32]">JUST ARRIVED / تازه‌ها</p><h2 id="newest-title" class="mt-3 font-display text-2xl font-bold sm:text-3xl">تازه‌های نوین‌کالر <Sparkles class="inline size-5 text-brand-orange" /></h2><p class="mt-2 text-sm text-muted-foreground">انتخاب‌های تازه برای درخشش هر روز شما.</p></div>
      <div class="flex items-center gap-2"><button type="button" class="slider-button" aria-label="محصولات قبلی" @click="move(1)"><ChevronRight class="size-5" /></button><button type="button" class="slider-button" aria-label="محصولات بعدی" @click="move(-1)"><ChevronLeft class="size-5" /></button><NuxtLink to="/products" class="ms-2 hidden items-center gap-2 text-sm font-bold text-primary sm:inline-flex">همه محصولات <ArrowLeft class="size-4" /></NuxtLink></div>
    </div>
    <ul ref="track" class="product-track flex snap-x snap-mandatory gap-4 overflow-x-auto pb-3" tabindex="0" aria-label="جدیدترین محصولات؛ برای دیدن محصولات بیشتر پیمایش کنید">
      <li v-for="product in products" :key="product.id" class="w-[70%] shrink-0 snap-start sm:w-[42%] md:w-[30%] lg:w-[23%]"><ProductCard :product="product" /></li>
    </ul>
    <NuxtLink to="/products" class="mt-4 inline-flex items-center gap-2 text-sm font-bold text-primary sm:hidden">همه محصولات <ArrowLeft class="size-4" /></NuxtLink>
  </section>
</template>
<style scoped>
.slider-section { background: radial-gradient(circle at 5% 0%, #f5d9b6 0%, transparent 35%), color-mix(in srgb, var(--muted) 75%, var(--background)); border: 1px solid color-mix(in srgb, var(--brand-orange) 15%, var(--border)); }
.slider-button { display: grid; place-items: center; width: 2.65rem; height: 2.65rem; border-radius: 50%; background: var(--card); border: 1px solid var(--border); color: var(--foreground); transition: transform .2s, background .2s; }.slider-button:hover { transform: translateY(-2px); background: var(--accent); }
.product-track { scrollbar-width: thin; scrollbar-color: #b97450 transparent; overscroll-behavior-inline: contain; }.product-track::-webkit-scrollbar { height: 4px; }.product-track::-webkit-scrollbar-thumb { background: #b97450; border-radius: 10px; }
@media (prefers-reduced-motion: reduce) { .slider-button { transition: none; } }
</style>
