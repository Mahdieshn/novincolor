<script setup lang="ts">
import type { HomeSection } from '~/types/homepage'
import { ArrowUpLeft } from '@lucide/vue'
import type { Brand } from '~/types/api'
defineProps<{ brands: Brand[]; section: HomeSection }>()
</script>

<template>
  <section v-if="brands.length" aria-labelledby="brands-title" class="rounded-3xl border px-6 py-8 sm:px-9">
    <div class="flex flex-wrap items-end justify-between gap-4"><div><p class="home-eyebrow">{{ section.eyebrow }}</p><h2 id="brands-title" class="mt-2 font-display text-xl font-bold">{{ section.title }}</h2></div><NuxtLink v-if="section.link_label && section.link_url" :to="section.link_url" class="home-text-link">{{ section.link_label }} <ArrowUpLeft class="size-4" /></NuxtLink></div>
    <ul class="brand-grid mt-7 grid gap-3"><li v-for="brand in brands.slice(0, 12)" :key="brand.id"><NuxtLink :to="{ path: '/products', query: { brand: brand.slug } }" class="flex h-24 items-center justify-center rounded-2xl bg-card p-5 text-center font-display text-base font-bold text-muted-foreground transition hover:bg-muted hover:text-primary"><img v-if="brand.image" :src="brand.image" :alt="brand.name" width="150" height="60" loading="lazy" class="max-h-12 w-auto max-w-full object-contain"><span v-else>{{ brand.name }}</span></NuxtLink></li></ul>
  </section>
</template>

<style scoped>
.brand-grid { grid-template-columns: repeat(auto-fit, minmax(min(130px, 100%), 1fr)); }
</style>
