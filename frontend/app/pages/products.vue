<script setup lang="ts">
const { activeCount } = useProductFilters()

// Filtered variants are many near-duplicate pages: keep them out of the index (links are still followed).
// Pagination alone does not count as a filter.
useSeoMeta({
  title: 'همه محصولات',
  description: 'همه محصولات نوین‌کالر: اسپری رنگ، پولیش، واکس و محصولات نظافت و نگهداری خودرو.',
  robots: () => (activeCount.value > 0 ? 'noindex, follow' : undefined),
})
</script>

<template>
  <div>
    <h1 class="mb-6 text-2xl font-bold">همه محصولات</h1>
    <ProductListing />
  </div>
</template>
