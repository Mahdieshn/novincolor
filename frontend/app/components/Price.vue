<script setup lang="ts">
// Shows the price the customer pays; the regular price is struck through only while on sale.
const props = defineProps<{
  price: number
  salePrice: number | null
  finalPrice: number
  hideDiscount?: boolean // when the discount pill is shown elsewhere (e.g. on a product image)
  variant?: 'default' | 'catalog'
}>()

const discountPercent = computed(() =>
  props.salePrice !== null && props.price > 0
    ? Math.round((1 - props.finalPrice / props.price) * 100)
    : 0,
)
</script>

<template>
  <div
    class="flex"
    :class="variant === 'catalog'
      ? 'min-w-0 flex-col items-start gap-0.5'
      : 'flex-wrap items-center gap-x-2 gap-y-1'"
  >
    <span v-if="variant === 'catalog'" class="inline-flex min-w-0 flex-wrap items-baseline gap-x-1">
      <span class="wrap-anywhere text-sm leading-tight font-extrabold text-primary tabular-nums min-[375px]:text-base sm:text-lg">{{ formatNumber(finalPrice) }}</span>
      <span class="text-[11px] font-medium text-muted-foreground">تومان</span>
    </span>
    <span v-else class="font-bold text-primary">{{ formatToman(finalPrice) }}</span>
    <template v-if="salePrice !== null">
      <del class="text-muted-foreground" :class="variant === 'catalog' ? 'text-xs tabular-nums' : 'text-sm'">{{ formatNumber(price) }}</del>
      <span v-if="discountPercent > 0 && !hideDiscount" class="rounded-full bg-brand-orange px-2 py-0.5 text-xs font-bold text-brand-deep">
        {{ formatNumber(discountPercent) }}٪
      </span>
    </template>
  </div>
</template>
