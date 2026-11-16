<script setup lang="ts">
import { ArrowUpLeft, Sparkles } from '@lucide/vue'
</script>

<template>
  <section aria-label="مجموعه‌های منتخب" class="grid gap-5 md:grid-cols-2">
    <NuxtLink to="/search?q=پولیش" class="collection dark-collection group">
      <img src="/images/home/collection-polish.webp" alt="دستگاه پولیش با پد نارنجی روی بدنهٔ براق خودرو" width="1536" height="1024" loading="lazy">
      <div class="collection-shade" />
      <div class="relative z-10 flex h-full flex-col items-start justify-between p-7 sm:p-9"><span class="collection-tag"><Sparkles class="size-3.5" /> جزئیات، تفاوت می‌سازند</span><div><p class="mb-2 text-xs text-white/70">وقت دوباره درخشیدن است</p><h2 class="font-display text-2xl font-bold leading-relaxed text-white sm:text-3xl">یک سطح تازه<br>از درخشش.</h2><span class="mt-5 inline-flex items-center gap-3 text-sm font-bold text-[#ffbc79]">کشف پولیش‌ها و واکس‌ها <ArrowUpLeft class="size-5 transition group-hover:-translate-x-1 group-hover:-translate-y-1" /></span></div></div>
    </NuxtLink>
    <NuxtLink to="/search?q=میکروفایبر" class="collection light-collection group">
      <img src="/images/home/collection-microfiber.webp" alt="بافت نرم حوله‌های میکروفایبر نارنجی و کرم روی سطح روشن" width="1536" height="1024" loading="lazy">
      <div class="collection-shade" />
      <div class="relative z-10 flex h-full flex-col items-start justify-between p-7 sm:p-9"><span class="collection-tag">همراهان کوچک، نتیجه‌های بزرگ</span><div><p class="mb-2 text-xs opacity-70">مراقبت خوب، ابزار خوب می‌خواهد</p><h2 class="font-display text-2xl font-bold leading-relaxed sm:text-3xl">برای آخرین<br>لمسِ تمیزی.</h2><span class="mt-5 inline-flex items-center gap-3 text-sm font-bold">دیدن دستمال‌های میکروفایبر <ArrowUpLeft class="size-5 transition group-hover:-translate-x-1 group-hover:-translate-y-1" /></span></div></div>
    </NuxtLink>
  </section>
</template>

<style scoped>
.collection { position: relative; isolation: isolate; min-height: 350px; overflow: hidden; border-radius: 1.75rem; }.collection img { position: absolute; z-index: -3; width: 100%; height: 100%; object-fit: cover; transition: transform .7s; }.collection:hover img { transform: scale(1.04); }.collection-shade { position: absolute; inset: 0; z-index: -2; }.dark-collection { background: #260b0e; color: #fff; }.dark-collection img { object-position: 25% center; }.dark-collection .collection-shade { background: linear-gradient(270deg, #260b0ef0, #260b0e35); }.light-collection { background: #efdfca; color: #3c2116; }.light-collection img { object-position: 15% center; }.light-collection .collection-shade { background: linear-gradient(270deg, #efe0cdef, #efe0cd30); }.collection-tag { display: inline-flex; align-items: center; gap: .5rem; border: 1px solid currentColor; border-radius: 30px; padding: 4px 12px; font-size: 10px; opacity: .8; }
@media(prefers-reduced-motion: reduce) { .collection img, .collection svg { transition: none; } }
</style>
