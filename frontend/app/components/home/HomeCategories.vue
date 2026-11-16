<script setup lang="ts">
import { ArrowLeft, ArrowUpLeft } from '@lucide/vue'
import type { Category } from '~/types/api'
defineProps<{ categories: Category[] }>()
const swatches = ['#b34424', '#dc8d48', '#8d2e2a', '#d8b496', '#74302b', '#c96735']
const number = (i: number) => new Intl.NumberFormat('fa-IR', { minimumIntegerDigits: 2 }).format(i + 1)
</script>
<template>
<section v-if="categories?.length" id="categories" aria-labelledby="categories-title" class="scroll-mt-24">
      <div class="mb-7 flex flex-wrap items-end justify-between gap-4 sm:mb-9"><div><p class="section-eyebrow">EXPLORE / دسته‌بندی‌ها</p><h2 id="categories-title" class="mt-3 font-display text-2xl font-bold sm:text-3xl">از کجا شروع کنیم؟</h2><p class="mt-2 text-sm text-muted-foreground">دنیای محصولات نوین‌کالر را کشف کنید.</p></div><NuxtLink to="/products" class="section-link">همه محصولات <ArrowLeft class="size-4" /></NuxtLink></div>
      <ul class="grid grid-cols-2 gap-3 md:grid-cols-3 lg:gap-5"><li v-for="(category, i) in categories" :key="category.id"><NuxtLink :to="categoryPath(category.slug)" class="category-card group relative flex min-h-44 h-full flex-col justify-between overflow-hidden rounded-[1.6rem] p-5 sm:min-h-52 sm:p-6" :style="{ '--swatch': swatches[i % swatches.length] }"><div class="flex items-start justify-between"><span class="category-number">{{ number(i) }} / NC</span><span class="category-arrow"><ArrowUpLeft class="size-4" /></span></div><div class="relative z-10"><h3 class="font-display text-base font-bold leading-7 sm:text-lg">{{ category.name }}</h3><p class="mt-1 text-xs text-muted-foreground">{{ formatNumber(category.product_count) }} محصول</p></div><span class="category-orb" aria-hidden="true" /></NuxtLink></li></ul>
    </section>
</template>
<style scoped>
.section-eyebrow { color: #a65332; font-size: .7rem; font-weight: 700; letter-spacing: .08em; }.section-link { display: inline-flex; align-items: center; gap: .6rem; font-size: .8rem; font-weight: 700; color: var(--primary); }.section-link:hover { opacity: .7; }
.category-card { border: 1px solid color-mix(in srgb, var(--swatch) 20%, transparent); background: linear-gradient(145deg, color-mix(in srgb, var(--swatch) 11%, var(--card)), var(--card) 80%); transition: transform .25s, box-shadow .25s; }.category-card:hover { transform: translateY(-5px); box-shadow: 0 18px 40px #5f28101a; }.category-number { font-size: .7rem; direction: ltr; color: var(--swatch); }.category-arrow { display: grid; place-items: center; width: 2.25rem; height: 2.25rem; border-radius: 50%; border: 1px solid color-mix(in srgb, var(--swatch) 25%, transparent); background: color-mix(in srgb, var(--card) 70%, transparent); color: var(--swatch); transition: transform .25s; }.category-card:hover .category-arrow { transform: translate(-3px, -3px); }.category-orb { position: absolute; width: 9rem; height: 9rem; left: -2rem; bottom: -3.5rem; border-radius: 50%; background: radial-gradient(circle at 30% 25%, color-mix(in srgb, var(--swatch) 35%, transparent), color-mix(in srgb, var(--swatch) 8%, transparent) 65%, transparent 70%); }
@media (prefers-reduced-motion: reduce) { .category-card, .category-arrow, .hero-cta { transition: none; } }
</style>
