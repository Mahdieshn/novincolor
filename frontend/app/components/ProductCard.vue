<script setup lang="ts">
import { Badge } from '@/components/ui/badge'
import type { ProductListItem } from '~/types/api'

defineProps<{ product: ProductListItem; compact?: boolean }>()
</script>

<template>
  <NuxtLink
    :to="productPath(product.slug)"
    class="group flex h-full flex-col overflow-hidden rounded-xl border-b-2 border-x border-t bg-card shadow-sm transition duration-200 hover:-translate-y-0.5 hover:border-b-brand-orange hover:shadow-lg"
  >
    <!-- Compact: a white frame plus multiply blending makes white photo backgrounds melt into it (no two-tone seam); transparent PNGs look the same. -->
    <div class="relative overflow-hidden" :class="compact ? 'aspect-[5/4] border-b bg-white' : 'aspect-square bg-muted'">
      <img
        v-if="product.image"
        :src="product.image.url"
        :alt="product.image.alt || product.name"
        width="400"
        height="400"
        loading="lazy"
        class="size-full transition-transform group-hover:scale-105"
        :class="[compact ? 'object-contain p-1.5 mix-blend-multiply' : 'object-cover', { 'opacity-50': !product.in_stock }]"
      >
      <div v-else class="flex size-full items-center justify-center text-sm text-muted-foreground">
        بدون تصویر
      </div>
      <Badge v-if="!product.in_stock" variant="secondary" class="absolute start-2 top-2">
        ناموجود
      </Badge>
    </div>
    <div class="flex flex-1 flex-col" :class="compact ? 'gap-1 p-2.5' : 'gap-2 p-3'">
      <p v-if="product.brand" class="text-xs text-muted-foreground">{{ product.brand.name }}</p>
      <h3 class="line-clamp-2 text-sm font-medium leading-6">{{ product.name }}</h3>
      <div class="mt-auto pt-1">
        <Price
          v-if="product.in_stock"
          :price="product.price"
          :sale-price="product.sale_price"
          :final-price="product.final_price"
        />
        <span v-else class="text-sm text-muted-foreground">ناموجود</span>
      </div>
    </div>
  </NuxtLink>
</template>
