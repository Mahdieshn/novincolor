<script setup lang="ts">
import type { HomeSection } from '~/types/homepage'
import { ArrowLeft, ArrowUpLeft } from '@lucide/vue'
import type { Category } from '~/types/api'
defineProps<{ categories: Category[]; section: HomeSection }>()
function iconStyle(url: string) {
  const mask = `url(${JSON.stringify(url)})`
  return { maskImage: mask, WebkitMaskImage: mask }
}
const swatches = ['#a85a34', '#587162', '#8e4245', '#8a6f48', '#61577c', '#4f7882']
</script>

<template>
  <section v-if="categories.length" id="categories" aria-labelledby="categories-title" class="scroll-mt-32">
    <div class="mb-7 flex flex-wrap items-end justify-between gap-4 sm:mb-9"><div><p class="home-eyebrow">{{ section.eyebrow }}</p><h2 id="categories-title" class="home-title">{{ section.title }}</h2><p class="mt-2 text-sm text-muted-foreground">{{ section.description }}</p></div><NuxtLink v-if="section.link_label && section.link_url" :to="section.link_url" class="home-text-link">{{ section.link_label }} <ArrowLeft class="size-4" /></NuxtLink></div>
    <ul class="grid grid-cols-2 gap-3 lg:grid-cols-4 lg:gap-4"><li v-for="(category, index) in categories" :key="category.id"><NuxtLink :to="categoryPath(category.slug)" class="category-card group" :style="{ '--swatch': swatches[index % swatches.length] }"><div class="flex items-start justify-between"><span class="category-icon"><img v-if="category.image" :src="category.image" :alt="category.name" loading="lazy" width="60" height="60" class="size-full rounded-xl object-cover"><span v-else-if="category.icon_url" class="category-svg size-7" :style="iconStyle(category.icon_url)" aria-hidden="true" /></span><ArrowUpLeft class="size-4 opacity-50 transition group-hover:-translate-x-1 group-hover:-translate-y-1" /></div><div class="relative z-10 mt-7"><h3 class="font-display text-sm font-bold leading-7 sm:text-base">{{ category.name }}</h3><p class="mt-2 text-xs text-muted-foreground">{{ formatNumber(category.product_count) }} محصول برای کشف</p></div><span v-if="category.icon_url" class="category-svg category-watermark" :style="iconStyle(category.icon_url)" aria-hidden="true" /></NuxtLink></li></ul>
  </section>
</template>

<style scoped>
.category-svg { display: block; background-color: currentColor; mask-repeat: no-repeat; mask-position: center; mask-size: contain; -webkit-mask-repeat: no-repeat; -webkit-mask-position: center; -webkit-mask-size: contain; }
.category-card { position: relative; display: block; height: 100%; min-height: 215px; overflow: hidden; padding: 24px; border: 1px solid color-mix(in srgb, var(--swatch) 20%, var(--border)); border-radius: 24px; background: linear-gradient(145deg, color-mix(in srgb, var(--swatch) 9%, var(--card)), var(--card)); transition: transform .25s, box-shadow .25s; }.category-card:hover { transform: translateY(-5px); box-shadow: 0 18px 40px #5f281012; }.category-icon { display: grid; place-items: center; width: 54px; height: 54px; border-radius: 17px; color: var(--swatch); background: color-mix(in srgb, var(--swatch) 12%, var(--card)); }.category-watermark { position: absolute; width: 120px; height: 120px; inset-inline-end: -24px; bottom: -30px; color: var(--swatch); opacity: .09; transform: rotate(-20deg); }@media(max-width: 420px) { .category-card { padding: 18px; min-height: 210px; } }@media(prefers-reduced-motion: reduce) { .category-card, .category-card svg { transition: none; } }
</style>
