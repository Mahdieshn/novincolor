<script setup lang="ts">
import type { HomeSection } from '~/types/homepage'
import { ArrowLeft, MessagesSquare, ArrowUpLeft } from '@lucide/vue'
defineProps<{ section: HomeSection }>()
</script>

<template>
  <section class="consultation relative overflow-hidden rounded-[2rem] px-7 py-10 text-white sm:px-12 sm:py-12" aria-labelledby="consultation-title">
    <div class="relative z-10 flex flex-col justify-between gap-8 md:flex-row md:items-center"><div class="flex items-start gap-5"><span class="hidden size-16 shrink-0 items-center justify-center rounded-2xl border border-white/20 bg-white/5 sm:flex"><MessagesSquare class="size-8 text-[#ffc185]" :stroke-width="1.3" /></span><div><p class="text-xs text-[#ffc185]">{{ section.eyebrow }}</p><h2 id="consultation-title" class="mt-3 font-display text-xl font-bold sm:text-2xl">{{ section.title }}</h2><p class="mt-3 text-sm leading-7 text-white/65">{{ section.description }}</p></div></div><div class="flex shrink-0 flex-wrap gap-3"><NuxtLink v-if="section.link_label && section.link_url" :to="section.link_url" class="inline-flex items-center gap-3 rounded-xl bg-[#ffb56a] px-5 py-3 text-sm font-bold text-[#35110a] transition hover:bg-[#ffca92]">{{ section.link_label }} <ArrowUpLeft class="size-4" /></NuxtLink><NuxtLink v-if="section.secondary_link_label && section.secondary_link_url" :to="section.secondary_link_url" class="inline-flex items-center gap-2 px-3 py-3 text-xs text-white/80 hover:text-white">{{ section.secondary_link_label }} <ArrowLeft class="size-4" /></NuxtLink></div></div>
  </section>
</template>

<style scoped>
.consultation { background: radial-gradient(ellipse at 10% 100%, #a34e2b99, transparent 55%), #420e13; }.consultation::before { content: ''; position: absolute; width: 330px; height: 330px; border: 1px solid #ffffff0f; border-radius: 50%; inset-inline-end: 40px; top: -200px; box-shadow: 0 0 0 45px #ffffff04, 0 0 0 90px #ffffff03; }
</style>
