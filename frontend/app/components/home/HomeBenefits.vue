<script setup lang="ts">
import type { HomeSection } from '~/types/homepage'

defineProps<{ section: HomeSection }>()
</script>

<template>
  <div class="grid grid-cols-2 gap-x-5 gap-y-7 rounded-3xl border bg-card px-5 py-7 lg:grid-cols-4 lg:px-8">
    <NuxtLink v-for="item in section.items" :key="item.id" :to="item.link_url" class="group flex flex-col items-center gap-3 text-center sm:flex-row sm:text-start">
      <span class="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-muted text-primary transition group-hover:bg-accent"><component :is="homeIcon(item.icon)" class="size-5" :stroke-width="1.5" /></span>
      <div><p class="text-xs font-bold sm:text-sm">{{ item.title }}</p><p class="mt-1 text-[10px] leading-5 text-muted-foreground sm:text-xs">{{ item.description }}</p></div>
    </NuxtLink>
  </div>
</template>
