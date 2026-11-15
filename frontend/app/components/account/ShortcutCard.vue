<script setup lang="ts">
import { ChevronLeft } from '@lucide/vue'
import type { Component } from 'vue'

// A link card for the dashboard: round icon on the right, a small label with the body below it, chevron on the left.
defineProps<{ to: string; label: string; icon: Component }>()
</script>

<template>
  <NuxtLink :to="to" class="flex items-start gap-3 rounded-2xl border bg-card p-4 transition-colors hover:bg-muted/50">
    <span class="grid size-10 shrink-0 place-items-center rounded-full bg-primary/10 text-primary dark:text-brand-orange" aria-hidden="true">
      <component :is="icon" class="size-5" />
    </span>
    <span class="min-w-0 grow">
      <span class="block text-xs leading-5 text-muted-foreground">{{ label }}</span>
      <slot />
    </span>
    <ChevronLeft class="mt-3 size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
  </NuxtLink>
</template>
