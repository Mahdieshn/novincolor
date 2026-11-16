<script setup lang="ts">
import { ArrowLeft, ArrowUpLeft, Palette, Sparkles, Droplets } from '@lucide/vue'
import type { Category } from '~/types/api'
defineProps<{ categories: Category[] }>()
</script>
<template>
  <section aria-labelledby="discover-title" class="grid gap-4 lg:grid-cols-[1.05fr_1fr]">
    <div class="discover-main relative overflow-hidden rounded-[2rem] p-7 text-white sm:p-10">
      <div class="relative z-10 flex h-full min-h-64 flex-col items-start justify-between gap-8"><div><p class="text-xs font-bold tracking-widest text-[#ffc185]">THE ART OF CARE</p><h2 id="discover-title" class="mt-4 font-display text-2xl font-bold leading-relaxed sm:text-3xl">زیبایی، از انتخاب<br>درست شروع می‌شود.</h2><p class="mt-3 max-w-sm text-sm leading-8 text-white/70">برای هر مرحله از رنگ و مراقبت، چیزی برای کشف کردن هست.</p></div><NuxtLink to="/products" class="glass-link">محصولات را کشف کنید <ArrowLeft class="size-4" /></NuxtLink></div><div class="discover-orb" aria-hidden="true"><Palette class="size-16 text-white/30" /></div>
    </div>
    <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-1">
      <NuxtLink v-for="(category, i) in categories.slice(0, 2)" :key="category.id" :to="categoryPath(category.slug)" class="discover-tile group flex min-h-36 items-center justify-between gap-5 rounded-[2rem] p-6 sm:p-8"><div class="flex items-center gap-4"><span class="tile-icon"><Sparkles v-if="i === 0" class="size-6" /><Droplets v-else class="size-6" /></span><div><p class="text-xs text-muted-foreground">یک انتخاب تازه</p><h3 class="mt-2 font-display text-lg font-bold">{{ category.name }}</h3><p class="mt-1 text-xs text-muted-foreground">{{ formatNumber(category.product_count) }} محصول برای کشف</p></div></div><ArrowUpLeft class="size-5 shrink-0 text-primary transition group-hover:-translate-x-1 group-hover:-translate-y-1" /></NuxtLink>
      <NuxtLink v-if="!categories.length" to="/products" class="discover-tile flex items-center gap-4 rounded-[2rem] p-8"><span class="tile-icon"><Sparkles /></span><span class="font-bold">محصولات نوین‌کالر را ببینید</span><ArrowLeft class="ms-auto size-5" /></NuxtLink>
    </div>
  </section>
</template>
<style scoped>
.discover-main { background: radial-gradient(circle at 15% 70%, #b8572c, transparent 42%), linear-gradient(125deg, #3f0b0b, #741a17); }.discover-orb { position: absolute; left: -3rem; bottom: -4rem; display: grid; place-items: center; width: 17rem; height: 17rem; border: 1px solid #ffffff35; border-radius: 50%; background: radial-gradient(circle at 30% 20%, #ffffff30, #ffffff05 70%); box-shadow: inset 0 2px 10px #ffffff20; }.glass-link { display: inline-flex; align-items: center; gap: .75rem; border: 1px solid #ffffff40; background: #ffffff18; backdrop-filter: blur(20px); border-radius: 999px; padding: .8rem 1.2rem; font-size: .8rem; }.discover-tile { border: 1px solid var(--border); background: linear-gradient(125deg, var(--card), var(--muted)); transition: transform .2s; }.discover-tile:hover { transform: translateY(-3px); }.tile-icon { display: grid; place-items: center; width: 3.5rem; height: 3.5rem; border-radius: 1.2rem; color: #a84d2a; background: color-mix(in srgb, #edaa70 23%, var(--card)); }
</style>
