<script setup lang="ts">
definePageMeta({ key: route => route.path })

const route = useRoute()
const slug = String(route.params.slug)
const { data: brands, error } = await useBrands()

if (error.value || !brands.value) {
  throw createError({ statusCode: 503, statusMessage: 'Brands unavailable', fatal: true })
}

const brand = brands.value.find(item => item.slug === slug)
if (!brand) {
  throw createError({ statusCode: 404, statusMessage: 'برند پیدا نشد', fatal: true })
}

const title = `محصولات ${brand.name}`
const description = `مشاهده محصولات برند ${brand.name} در فروشگاه نوین‌کالر.`
const { filters, isFiltered } = useProductFilters({ brand: brand.slug })
const requestOrigin = useRequestURL().origin
const siteOrigin = useRuntimeConfig().public.siteUrl.replace(/\/+$/, '') || requestOrigin

useSeoMeta({
  title,
  description,
  robots: () => isFiltered.value ? 'noindex, follow' : undefined,
})

useHead(() => {
  const page = filters.value.page
  const url = `${siteOrigin}${brandPath(brand.slug)}${page > 1 ? `?page=${page}` : ''}`
  return { link: isFiltered.value ? [] : [{ rel: 'canonical', href: url }] }
})
</script>

<template>
  <ProductListing :title="title" :brand="brand.slug" />
</template>
