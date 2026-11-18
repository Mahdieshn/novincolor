<script setup lang="ts">
// Shows the price the customer pays; the regular price is struck through only while on sale.
const props = defineProps<{
  price: number
  salePrice: number | null
  finalPrice: number
  hideDiscount?: boolean // when the discount pill is shown elsewhere (e.g. on a product image)
}>()

const discountPercent = computed(() =>
  props.salePrice !== null && props.price > 0
    ? Math.round((1 - props.finalPrice / props.price) * 100)
    : 0,
)
</script>

<template>
  <div class="flex flex-wrap items-center gap-x-2 gap-y-1">
    <span class="font-bold text-primary">{{ formatToman(finalPrice) }}</span>
    <template v-if="salePrice !== null">
      <del class="text-sm text-muted-foreground">{{ formatNumber(price) }}</del>
      <span v-if="discountPercent > 0 && !hideDiscount" class="rounded-full bg-brand-orange px-2 py-0.5 text-xs font-bold text-brand-deep">
        {{ formatNumber(discountPercent) }}٪
      </span>
    </template>
  </div>
</template>
