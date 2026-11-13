<script setup lang="ts">
// Shows the price the customer pays; the regular price is struck through only while on sale.
const props = defineProps<{
  price: number
  salePrice: number | null
  finalPrice: number
}>()

const discountPercent = computed(() =>
  props.salePrice !== null && props.price > 0
    ? Math.round((1 - props.finalPrice / props.price) * 100)
    : 0,
)
</script>

<template>
  <div class="flex flex-wrap items-center gap-x-2 gap-y-1">
    <span class="font-bold">{{ formatToman(finalPrice) }}</span>
    <template v-if="salePrice !== null">
      <del class="text-sm text-muted-foreground">{{ formatNumber(price) }}</del>
      <span v-if="discountPercent > 0" class="rounded bg-destructive px-1.5 py-0.5 text-xs text-white">
        {{ formatNumber(discountPercent) }}٪
      </span>
    </template>
  </div>
</template>
