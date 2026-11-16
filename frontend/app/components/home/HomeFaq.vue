<script setup lang="ts">
import type { HomeSection } from '~/types/homepage'
import { ArrowLeft, Plus, MessageCircle } from '@lucide/vue'

defineProps<{ section: HomeSection }>()
</script>

<template>
  <section aria-labelledby="home-faq-title" class="grid gap-8 lg:grid-cols-[.7fr_1.3fr] lg:gap-16">
    <div><span class="mb-5 flex size-12 items-center justify-center rounded-2xl bg-muted text-primary"><MessageCircle class="size-6" :stroke-width="1.5" /></span><p class="home-eyebrow">{{ section.eyebrow }}</p><h2 id="home-faq-title" class="home-title">{{ section.title }}</h2><p class="mt-4 max-w-sm text-sm leading-8 text-muted-foreground">{{ section.description }}</p><NuxtLink v-if="section.link_label && section.link_url" :to="section.link_url" class="home-text-link mt-6">{{ section.link_label }} <ArrowLeft class="size-4" /></NuxtLink></div>
    <div class="space-y-3"><details v-for="(item, index) in section.items" :key="item.id" class="faq-item rounded-2xl border bg-card px-5 sm:px-6" :open="index === 0"><summary class="flex cursor-pointer list-none items-center justify-between gap-4 py-5 text-sm font-bold leading-7"><span>{{ item.title }}</span><Plus class="faq-plus size-4 shrink-0 text-primary" /></summary><p class="border-t pb-5 pt-4 text-sm leading-8 text-muted-foreground">{{ item.description }}</p></details></div>
  </section>
</template>

<style scoped>
summary::-webkit-details-marker { display: none; }.faq-plus { transition: transform .2s; }.faq-item[open] .faq-plus { transform: rotate(45deg); }summary:focus-visible { outline: 2px solid var(--ring); outline-offset: 4px; border-radius: 8px; }
</style>
