<script setup lang="ts">
import { Button } from '@/components/ui/button'
import type { Paginated, ProductListItem } from '~/types/api'

useSeoMeta({
  title: 'فروشگاه اینترنتی رنگ و محصولات مراقبت از خودرو',
  description: 'خرید آنلاین اسپری رنگ، پولیش، واکس و محصولات نظافت و نگهداری خودرو از نوین‌کالر.',
})

const { data: categories } = await useCategories()

// Newest in-stock products. A failure here must not break the whole home page.
const { data: newest } = await useFetch<Paginated<ProductListItem>>('/api/products/', {
  query: { ordering: 'newest', in_stock: 1, page_size: 8 },
  key: 'home:newest',
})
</script>

<template>
  <div class="grid gap-12">
    <section class="rounded-2xl bg-muted/50 px-6 py-12 text-center sm:py-16">
      <h1 class="text-3xl font-bold leading-snug sm:text-4xl">نوین‌کالر</h1>
      <p class="mx-auto mt-3 max-w-xl text-muted-foreground">
        فروشگاه اینترنتی رنگ و محصولات مراقبت از خودرو
      </p>
      <div class="mt-6 flex flex-wrap justify-center gap-2">
        <Button as-child size="lg"><a href="#categories">مشاهده دسته‌بندی‌ها</a></Button>
        <Button as-child size="lg" variant="outline"><a href="#newest">جدیدترین محصولات</a></Button>
      </div>
    </section>

    <section v-if="categories?.length" id="categories" aria-labelledby="categories-title">
      <h2 id="categories-title" class="mb-4 text-xl font-bold">دسته‌بندی‌ها</h2>
      <ul class="grid grid-cols-2 gap-3 md:grid-cols-3">
        <li v-for="category in categories" :key="category.id">
          <NuxtLink
            :to="categoryPath(category.slug)"
            class="flex h-full flex-col justify-between gap-2 rounded-xl border p-4 transition-shadow hover:shadow-md"
          >
            <span class="font-medium leading-7">{{ category.name }}</span>
            <span class="text-xs text-muted-foreground">{{ formatNumber(category.product_count) }} محصول</span>
          </NuxtLink>
        </li>
      </ul>
    </section>

    <section v-if="newest?.results.length" id="newest" aria-labelledby="newest-title">
      <div class="mb-4 flex items-center justify-between gap-2">
        <h2 id="newest-title" class="text-xl font-bold">جدیدترین محصولات</h2>
        <NuxtLink to="/products" class="text-sm text-muted-foreground hover:text-foreground">مشاهده همه محصولات ←</NuxtLink>
      </div>
      <ul class="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-4">
        <li v-for="product in newest.results" :key="product.id">
          <ProductCard :product="product" />
        </li>
      </ul>
    </section>

    <p v-if="!categories?.length && !newest?.results.length" class="text-center text-muted-foreground">
      محصولی برای نمایش وجود ندارد.
    </p>
  </div>
</template>
