<script setup lang="ts">
import type { Paginated, ProductListItem, PostListItem } from '~/types/api'

useSeoMeta({ title: 'فروشگاه اینترنتی رنگ و محصولات مراقبت از خودرو', description: 'خرید آنلاین اسپری رنگ، پولیش، واکس و محصولات نظافت و نگهداری خودرو از نوین‌کالر.' })
const [{ data: categories }, { data: newest }, { data: posts }] = await Promise.all([
  useCategories(),
  useFetch<Paginated<ProductListItem>>('/api/products/', { query: { ordering: 'newest', in_stock: 1, page_size: 12 }, key: 'home:newest' }),
  useFetch<Paginated<PostListItem>>('/api/posts/', { query: { page_size: 3 }, key: 'home:posts' }),
])
</script>

<template>
  <div class="space-y-16 pb-8 sm:space-y-24">
    <HomeHero />
    <HomeCategories :categories="categories || []" />
    <HomeProductSlider v-if="newest?.results.length" :products="newest.results" />
    <HomeDiscover :categories="categories || []" />
    <HomeJournal v-if="posts?.results.length" :posts="posts.results.slice(0, 3)" />
  </div>
</template>
