<script setup lang="ts">
import { Badge } from '@/components/ui/badge'
import type { ProductListItem } from '~/types/api'

defineProps<{ product: ProductListItem }>()
</script>

<template>
  <NuxtLink
    :to="productPath(product.slug)"
    class="group flex h-full flex-col overflow-hidden rounded-xl border-b-2 border-x border-t bg-card shadow-sm transition duration-200 hover:-translate-y-0.5 hover:border-b-brand-orange hover:shadow-lg"
  >
    <div class="relative aspect-square overflow-hidden bg-muted">
      <img
        v-if="product.image"
        :src="product.image.url"
        :alt="product.image.alt || product.name"
        width="400"
        height="400"
        loading="lazy"
        class="size-full object-cover transition-transform group-hover:scale-105"
        :class="{ 'opacity-50': !product.in_stock }"
      >
      <div v-else class="flex size-full items-center justify-center text-sm text-muted-foreground">
        بدون تصویر
      </div>
      <Badge v-if="!product.in_stock" variant="secondary" class="absolute start-2 top-2">
        ناموجود
      </Badge>
    </div>
    <div class="flex flex-1 flex-col gap-2 p-3">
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
