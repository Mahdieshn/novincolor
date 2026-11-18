<script setup lang="ts">
import type { HomeSection } from '~/types/homepage'
import { ArrowLeft, Plus, MessageCircle } from '@lucide/vue'

const props = defineProps<{ section: HomeSection }>()

const openId = ref<number | string | null>(props.section.items[0]?.id ?? null)
const isOpen = (id: number | string) => openId.value === id
const toggle = (id: number | string) => { openId.value = openId.value === id ? null : id }
</script>

<template>
  <section aria-labelledby="home-faq-title" class="grid gap-8 lg:grid-cols-[.7fr_1.3fr] lg:gap-16">
    <div><span class="mb-5 flex size-12 items-center justify-center rounded-2xl bg-muted text-primary"><MessageCircle class="size-6" :stroke-width="1.5" /></span><p class="home-eyebrow">{{ section.eyebrow }}</p><h2 id="home-faq-title" class="home-title">{{ section.title }}</h2><p class="mt-4 max-w-sm text-sm leading-8 text-muted-foreground">{{ section.description }}</p><NuxtLink v-if="section.link_label && section.link_url" :to="section.link_url" class="home-text-link mt-6">{{ section.link_label }} <ArrowLeft class="size-4" /></NuxtLink></div>
    <div class="space-y-3">
      <div v-for="item in section.items" :key="item.id" class="faq-item rounded-2xl border bg-card px-5 sm:px-6">
        <button type="button" class="flex w-full cursor-pointer items-center justify-between gap-4 py-5 text-start text-sm font-bold leading-7" :aria-expanded="isOpen(item.id)" :aria-controls="`faq-${item.id}`" @click="toggle(item.id)">
          <span>{{ item.title }}</span><Plus class="faq-plus size-4 shrink-0 text-primary" :class="{ 'rotate-45': isOpen(item.id) }" />
        </button>
        <Collapse :id="`faq-${item.id}`" :open="isOpen(item.id)"><p class="border-t pb-5 pt-4 text-sm leading-8 text-muted-foreground">{{ item.description }}</p></Collapse>
      </div>
    </div>
  </section>
</template>

<style scoped>
.faq-plus { transition: transform .3s; }
button:focus-visible { outline: 2px solid var(--ring); outline-offset: 4px; border-radius: 8px; }
</style>
