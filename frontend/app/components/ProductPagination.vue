<script setup lang="ts">
import { ChevronLeft, ChevronRight } from '@lucide/vue'
import { Button } from '@/components/ui/button'

const props = defineProps<{ page: number; totalPages: number }>()
const route = useRoute()

// Real links (not buttons) so every page is crawlable and works without JS.
function pageLocation(page: number) {
  const query = { ...route.query }
  if (page <= 1) delete query.page
  else query.page = String(page)
  return { path: route.path, query }
}

const pages = computed(() => {
  const { page, totalPages } = props
  const set = new Set([1, totalPages, page - 1, page, page + 1])
  const list = [...set].filter((p) => p >= 1 && p <= totalPages).sort((a, b) => a - b)
  const out: (number | null)[] = []
  list.forEach((p, i) => {
    if (i > 0 && p - list[i - 1]! > 1) out.push(null)
    out.push(p)
  })
  return out
})
</script>

<template>
  <nav v-if="totalPages > 1" class="mt-8 flex flex-wrap items-center justify-center gap-1" aria-label="صفحه‌بندی">
    <Button v-if="page > 1" as-child variant="outline" size="icon" aria-label="صفحه قبل">
      <NuxtLink :to="pageLocation(page - 1)" rel="prev"><ChevronRight /></NuxtLink>
    </Button>
    <template v-for="(p, i) in pages" :key="i">
      <span v-if="p === null" class="px-1 text-muted-foreground">…</span>
      <Button v-else as-child :variant="p === page ? 'default' : 'outline'" size="icon">
        <NuxtLink :to="pageLocation(p)" :aria-current="p === page ? 'page' : undefined">
          {{ formatNumber(p) }}
        </NuxtLink>
      </Button>
    </template>
    <Button v-if="page < totalPages" as-child variant="outline" size="icon" aria-label="صفحه بعد">
      <NuxtLink :to="pageLocation(page + 1)" rel="next"><ChevronLeft /></NuxtLink>
    </Button>
  </nav>
</template>
