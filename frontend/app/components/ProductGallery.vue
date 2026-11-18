<script setup lang="ts">
import { ChevronLeft, ChevronRight, ImageOff, X, ZoomIn } from '@lucide/vue'
import { DialogClose, DialogContent, DialogOverlay, DialogPortal, DialogRoot, DialogTitle, DialogTrigger } from 'reka-ui'
import { Button, buttonVariants } from '@/components/ui/button'
import type { ImageRef } from '~/types/api'

const props = defineProps<{ images: ImageRef[]; name: string }>()

const selected = ref(0)
watch(() => props.images, () => { selected.value = 0 })

const current = computed(() => props.images[selected.value])

function moveImage(direction: number) {
  selected.value = (selected.value + direction + props.images.length) % props.images.length
}
</script>

<template>
  <div class="mx-auto w-full max-w-[14.5rem] self-start sm:max-w-72 min-[56rem]:max-w-xs">
    <DialogRoot v-if="current">
      <DialogTrigger
        type="button"
        class="group relative grid aspect-square w-full cursor-zoom-in place-items-center overflow-hidden rounded-2xl focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring"
        aria-label="بزرگ‌نمایی تصویر محصول"
      >
        <TransitionGroup name="fade-swap">
          <img
            :key="current.url"
            :src="current.url"
            :alt="current.alt || name"
            width="800"
            height="800"
            fetchpriority="high"
            class="col-start-1 row-start-1 size-full object-scale-down"
          >
        </TransitionGroup>
        <span aria-hidden="true" class="absolute end-2 bottom-2 grid size-10 place-items-center rounded-full border bg-card text-foreground shadow-sm group-hover:text-primary">
          <ZoomIn class="size-5" />
        </span>
      </DialogTrigger>

      <DialogPortal>
        <DialogOverlay class="fixed inset-0 z-50 bg-brand-deep/80" />
        <DialogContent
          dir="rtl"
          :aria-describedby="undefined"
          class="fixed top-1/2 left-1/2 z-50 grid max-h-[calc(100dvh-1.5rem)] w-[min(calc(100vw-1.5rem),52rem)] -translate-x-1/2 -translate-y-1/2 gap-3 overflow-auto rounded-2xl border bg-card p-3 text-foreground sm:p-5"
        >
          <div class="flex items-center justify-between gap-3">
            <DialogTitle class="min-w-0 wrap-anywhere font-display text-sm font-bold sm:text-base">{{ name }}</DialogTitle>
            <DialogClose :class="buttonVariants({ variant: 'ghost', size: 'icon-lg' })" aria-label="بستن تصویر بزرگ">
              <X aria-hidden="true" class="size-5" />
            </DialogClose>
          </div>

          <div class="flex h-[min(65dvh,38rem)] items-center justify-center overflow-hidden rounded-xl bg-muted">
            <img :src="current.url" :alt="current.alt || name" width="800" height="800" class="size-full object-scale-down">
          </div>

          <div v-if="images.length > 1" class="flex items-center justify-center gap-3">
            <Button type="button" variant="outline" size="icon-lg" aria-label="تصویر قبلی" @click="moveImage(-1)">
              <ChevronRight aria-hidden="true" class="size-5" />
            </Button>
            <span class="min-w-16 text-center text-sm tabular-nums text-muted-foreground" role="status">
              {{ formatNumber(selected + 1) }} از {{ formatNumber(images.length) }}
            </span>
            <Button type="button" variant="outline" size="icon-lg" aria-label="تصویر بعدی" @click="moveImage(1)">
              <ChevronLeft aria-hidden="true" class="size-5" />
            </Button>
          </div>
        </DialogContent>
      </DialogPortal>
    </DialogRoot>

    <div v-else class="grid aspect-square place-items-center rounded-2xl border bg-muted px-3 text-center">
      <div class="grid justify-items-center gap-2 text-sm text-muted-foreground">
        <ImageOff aria-hidden="true" class="size-8" />
        تصویر محصول در دسترس نیست
      </div>
    </div>

    <ul v-if="images.length > 1" class="mt-2 flex gap-2 overflow-x-auto p-1" aria-label="تصاویر محصول">
      <li v-for="(image, index) in images" :key="index" class="shrink-0">
        <button
          type="button"
          class="block size-14 cursor-pointer overflow-hidden rounded-xl border bg-card p-1 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
          :class="index === selected ? 'ring-2 ring-primary ring-offset-1 ring-offset-background' : 'hover:border-primary'"
          :aria-label="`نمایش تصویر ${formatNumber(index + 1)}`"
          :aria-current="index === selected ? 'true' : undefined"
          @click="selected = index"
        >
          <img :src="image.url" alt="" width="56" height="56" loading="lazy" class="size-full rounded-lg object-scale-down">
        </button>
      </li>
    </ul>
  </div>
</template>
