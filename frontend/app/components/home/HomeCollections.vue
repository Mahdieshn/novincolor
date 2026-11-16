<script setup lang="ts">
import { ArrowUpLeft, Sparkles } from '@lucide/vue'
import type { HomeSection } from '~/types/homepage'
defineProps<{ section: HomeSection }>()
</script>

<template>
  <section :aria-label="section.title" class="grid gap-5 md:grid-cols-2">
    <NuxtLink v-for="(item, index) in section.items" :key="item.id" :to="item.link_url || undefined" class="collection group" :class="index % 2 === 0 ? 'dark-collection' : 'light-collection'">
      <img v-if="item.image" :src="item.image" :alt="item.image_alt || item.title" width="1536" height="1024" loading="lazy">
      <div class="collection-shade" />
      <div class="relative z-10 flex h-full flex-col items-start justify-between p-7 sm:p-9"><span v-if="item.badge" class="collection-tag"><Sparkles v-if="index % 2 === 0" class="size-3.5" /> {{ item.badge }}</span><div><p class="mb-2 text-xs opacity-70">{{ item.eyebrow }}</p><h2 class="whitespace-pre-line font-display text-2xl font-bold leading-relaxed sm:text-3xl">{{ item.title }}</h2><span v-if="item.link_label" class="mt-5 inline-flex items-center gap-3 text-sm font-bold" :class="{ 'text-[#ffbc79]': index % 2 === 0 }">{{ item.link_label }} <ArrowUpLeft class="size-5 transition group-hover:-translate-x-1 group-hover:-translate-y-1" /></span></div></div>
    </NuxtLink>
  </section>
</template>

<style scoped>
.collection { position: relative; isolation: isolate; min-height: 350px; overflow: hidden; border-radius: 1.75rem; }.collection img { position: absolute; z-index: -3; width: 100%; height: 100%; object-fit: cover; transition: transform .7s; }.collection:hover img { transform: scale(1.04); }.collection-shade { position: absolute; inset: 0; z-index: -2; }.dark-collection { background: #260b0e; color: #fff; }.dark-collection img { object-position: 25% center; }.dark-collection .collection-shade { background: linear-gradient(270deg, #260b0ef0, #260b0e35); }.light-collection { background: #efdfca; color: #3c2116; }.light-collection img { object-position: 15% center; }.light-collection .collection-shade { background: linear-gradient(270deg, #efe0cdef, #efe0cd30); }.collection-tag { display: inline-flex; align-items: center; gap: .5rem; border: 1px solid currentColor; border-radius: 30px; padding: 4px 12px; font-size: 10px; opacity: .8; }
@media(prefers-reduced-motion: reduce) { .collection img, .collection svg { transition: none; } }
</style>
