<script setup lang="ts">
const { activeCount } = useProductFilters()

// Filtered variants are many near-duplicate pages: keep them out of the index (links are still followed).
// Pagination alone does not count as a filter.
useSeoMeta({
  title: 'فروشگاه',
  description: 'فروشگاه نوین‌کالر: اسپری رنگ، پولیش، واکس و محصولات نظافت و نگهداری خودرو.',
  robots: () => (activeCount.value > 0 ? 'noindex, follow' : undefined),
})
</script>

<template>
  <ProductListing
    title="فروشگاه نوین‌کالر"
    description="اسپری رنگ، پولیش، واکس و محصولات نظافت و نگهداری خودرو"
  />
</template>
