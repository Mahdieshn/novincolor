<script setup lang="ts">
import { Badge } from '@/components/ui/badge'
import type { ProductListItem } from '~/types/api'

const props = defineProps<{ product: ProductListItem; compact?: boolean }>()

const discountPercent = computed(() =>
  props.product.in_stock && props.product.sale_price !== null && props.product.price > 0
    ? Math.round((1 - props.product.final_price / props.product.price) * 100)
    : 0,
)
</script>

<template>
  <NuxtLink
    :to="productPath(product.slug)"
    class="group relative flex h-full flex-col overflow-hidden rounded-xl border bg-card shadow-sm transition-[transform,box-shadow] duration-300 ease-out hover:-translate-y-1 hover:shadow-lg motion-reduce:transition-none motion-reduce:hover:translate-y-0"
  >
    <!-- Accent line that grows from the centre on hover. -->
    <span
      aria-hidden="true"
      class="absolute inset-x-0 bottom-0 z-10 h-0.5 origin-center scale-x-0 bg-brand-orange transition-transform duration-300 ease-out group-hover:scale-x-100 motion-reduce:transition-none"
    />
    <!-- Compact: a white frame plus multiply blending makes white photo backgrounds melt into it (no two-tone seam); transparent PNGs look the same. -->
    <div class="relative overflow-hidden" :class="compact ? 'aspect-[5/4] border-b bg-white' : 'aspect-square bg-muted'">
      <img
        v-if="product.image"
        :src="product.image.url"
        :alt="product.image.alt || product.name"
        width="400"
        height="400"
        loading="lazy"
        class="size-full transition-transform duration-500 ease-out group-hover:scale-105 motion-reduce:transition-none motion-reduce:group-hover:scale-100"
        :class="[compact ? 'object-contain p-1.5 mix-blend-multiply' : 'object-cover', { 'opacity-60 grayscale': !product.in_stock }]"
      >
      <div v-else class="flex size-full items-center justify-center text-sm text-muted-foreground">
        بدون تصویر
      </div>
      <Badge v-if="!product.in_stock" variant="secondary" class="absolute start-2 top-2">
        ناموجود
      </Badge>
      <span
        v-else-if="discountPercent > 0"
        class="absolute start-2 top-2 rounded-full bg-brand-orange px-2 py-0.5 text-xs font-bold text-brand-deep shadow-sm"
      >
        {{ formatNumber(discountPercent) }}٪
      </span>
    </div>
    <div class="flex flex-1 flex-col" :class="compact ? 'gap-1 p-2.5' : 'gap-1.5 p-3'">
      <p v-if="product.brand" class="text-[11px] font-medium tracking-wide text-muted-foreground">{{ product.brand.name }}</p>
      <h3 class="line-clamp-2 min-h-12 text-sm font-medium leading-6">{{ product.name }}</h3>
      <div class="mt-auto pt-1 text-[15px]">
        <Price
          v-if="product.in_stock"
          hide-discount
          :price="product.price"
          :sale-price="product.sale_price"
          :final-price="product.final_price"
        />
      </div>
    </div>
  </NuxtLink>
</template>
