<script setup lang="ts">
import type { ImageRef } from '~/types/api'

// images[0] is the main image. Fixed aspect box avoids layout shift.
const props = defineProps<{ images: ImageRef[]; name: string }>()

const selected = ref(0)
watch(() => props.images, () => { selected.value = 0 })

const current = computed(() => props.images[selected.value])
</script>

<template>
  <div class="grid gap-3">
    <div class="aspect-square overflow-hidden rounded-xl border bg-muted">
      <img
        v-if="current"
        :key="current.url"
        :src="current.url"
        :alt="current.alt || name"
        width="800"
        height="800"
        class="size-full object-contain"
      >
      <div v-else class="flex size-full items-center justify-center text-sm text-muted-foreground">
        بدون تصویر
      </div>
    </div>

    <ul v-if="images.length > 1" class="flex gap-2 overflow-x-auto pb-1 md:flex-wrap" aria-label="تصاویر محصول">
      <li v-for="(image, index) in images" :key="image.url" class="shrink-0">
        <button
          type="button"
          class="size-16 overflow-hidden rounded-lg border bg-muted outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
          :class="index === selected ? 'ring-2 ring-primary' : 'opacity-70 hover:opacity-100'"
          :aria-label="`نمایش تصویر ${index + 1}`"
          :aria-current="index === selected"
          @click="selected = index"
        >
          <img :src="image.url" :alt="image.alt || name" width="64" height="64" loading="lazy" class="size-full object-cover">
        </button>
      </li>
    </ul>
  </div>
</template>
