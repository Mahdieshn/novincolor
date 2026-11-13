<script setup lang="ts">
const route = useRoute()
const slug = computed(() => String(route.params.slug))

const { data: categories } = await useCategories()
const category = computed(() => categories.value?.find((c) => c.slug === slug.value))

// Unknown category: a real 404 for the server (SEO). Skipped if the list itself failed to load.
if (categories.value && !category.value) {
  throw createError({ statusCode: 404, statusMessage: 'دسته‌بندی پیدا نشد', fatal: true })
}

useSeoMeta({
  title: () => category.value?.seo_title || category.value?.name,
  description: () => category.value?.seo_description || undefined,
})
</script>

<template>
  <div>
    <h1 class="mb-6 text-2xl font-bold">{{ category?.name ?? 'محصولات' }}</h1>
    <ProductListing :category="slug" />
  </div>
</template>
