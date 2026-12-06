<script setup lang="ts">
import { ImageOff } from '@lucide/vue'
import { useResizeObserver } from '@vueuse/core'
import type { OrderListItem } from '~/types/api'

const props = defineProps<{ items: OrderListItem['items_preview'] }>()
const row = useTemplateRef<HTMLDivElement>('row')
const slots = ref(1)

useResizeObserver(row, ([entry]) => {
  if (!row.value) return
  const { gridAutoColumns, columnGap } = getComputedStyle(row.value)
  const tileWidth = Number.parseFloat(gridAutoColumns)
  const gap = Number.parseFloat(columnGap)
  slots.value = Math.max(1, Math.floor((entry.contentRect.width + gap) / (tileWidth + gap)))
})

const visibleCount = computed(() => props.items.length > slots.value ? slots.value - 1 : props.items.length)
const remainingCount = computed(() => props.items.length - visibleCount.value)

function hideBrokenImage(event: Event) {
  if (event.currentTarget instanceof HTMLImageElement) event.currentTarget.hidden = true
}
</script>

<template>
  <div ref="row" class="grid min-w-0 auto-cols-11 grid-flow-col justify-start gap-1.5 sm:auto-cols-13">
    <span
      v-for="(item, index) in items.slice(0, visibleCount)"
      :key="index"
      class="relative grid aspect-square place-items-center overflow-hidden rounded-md border bg-muted text-muted-foreground"
      :title="item.name"
    >
      <ImageOff class="absolute size-4" aria-hidden="true" />
      <span class="sr-only">{{ item.name }}</span>
      <img
        v-if="item.image_url"
        :src="item.image_url"
        alt=""
        width="52"
        height="52"
        loading="lazy"
        class="relative size-full bg-white object-contain"
        @error="hideBrokenImage"
      >
    </span>
    <span
      v-if="remainingCount"
      class="grid aspect-square place-items-center rounded-md border bg-muted text-xs font-semibold text-muted-foreground"
    >
      <bdi dir="ltr" aria-hidden="true">+{{ formatNumber(remainingCount) }}</bdi>
      <span class="sr-only">{{ formatNumber(remainingCount) }} قلم دیگر</span>
    </span>
  </div>
</template>
