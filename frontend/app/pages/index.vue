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

// Paint-chip look for the category tiles: each tile gets a swatch colour from the brand palette.
const SWATCHES = [
  { bg: '#680001', ink: '#fff7ee' },
  { bg: '#ff9000', ink: '#3d0001' },
  { bg: '#2b1512', ink: '#fff7ee' },
  { bg: '#a33b00', ink: '#fff7ee' },
  { bg: '#e9d8c4', ink: '#3d0001' },
  { bg: '#8a1c1c', ink: '#fff7ee' },
]
const swatch = (i: number) => SWATCHES[i % SWATCHES.length]!
const chipCode = (i: number) => `NC ${new Intl.NumberFormat('fa-IR', { minimumIntegerDigits: 2 }).format(i + 1)}`

// The hero's paint fan: five chips opened around a common pivot.
const FAN = [
  { color: '#8a1c1c', angle: -40 },
  { color: '#e9d8c4', angle: -20 },
  { color: '#a33b00', angle: 0 },
  { color: '#fff7ee', angle: 20 },
  { color: '#ff9000', angle: 40 },
]
</script>

<template>
  <div class="grid gap-10 sm:gap-14">
    <section class="relative overflow-hidden rounded-3xl bg-brand-maroon text-brand-ivory">
      <div class="relative z-10 grid items-center gap-8 px-5 py-8 sm:px-10 sm:py-12 md:grid-cols-[1.2fr_1fr] md:py-16">
        <div>
          <p class="mb-3 text-sm font-medium tracking-wide text-brand-orange">فروشگاه اینترنتی</p>
          <h1 class="font-display text-4xl font-extrabold leading-tight text-white sm:text-6xl">نوین‌کالر</h1>
          <p class="mt-5 max-w-md text-lg leading-8 text-brand-ivory/85">
            رنگ و محصولات مراقبت از خودرو
          </p>
          <div class="mt-6 flex flex-wrap gap-3 sm:mt-8">
            <Button as-child variant="accent" size="lg"><NuxtLink to="/products">مشاهده همه محصولات</NuxtLink></Button>
            <Button
              as-child
              size="lg"
              variant="outline"
              class="border-white/30 bg-transparent text-white hover:bg-white/10 hover:text-white"
            >
              <a href="#categories">دسته‌بندی‌ها</a>
            </Button>
          </div>
        </div>

        <!-- Decorative paint fan: hidden from assistive tech. -->
        <div class="relative mx-auto h-40 w-56 md:me-14 md:h-72 md:w-80" aria-hidden="true">
          <div
            v-for="chip in FAN"
            :key="chip.angle"
            class="absolute bottom-0 start-1/2 h-36 w-11 -translate-x-1/2 rounded-t-2xl rounded-b-md border border-white/25 shadow-lg md:h-64 md:w-16"
            :style="{ backgroundColor: chip.color, transform: `translateX(-50%) rotate(${chip.angle}deg)`, transformOrigin: '50% 92%' }"
          >
            <span class="absolute inset-x-0 bottom-3 mx-auto block size-2.5 rounded-full bg-brand-maroon/80" />
          </div>
        </div>
      </div>
      <!-- A soft glow from the orange of the logo. -->
      <div class="pointer-events-none absolute -end-24 -top-24 size-80 rounded-full bg-brand-orange/20 blur-3xl" aria-hidden="true" />
    </section>

    <section v-if="categories?.length" id="categories" aria-labelledby="categories-title" class="scroll-mt-24">
      <div class="mb-5 flex items-end justify-between gap-3">
        <h2 id="categories-title" class="font-display text-2xl font-bold text-primary sm:text-3xl">دسته‌بندی‌ها</h2>
        <span class="mb-2 h-1 w-16 rounded-full bg-brand-orange" aria-hidden="true" />
      </div>
      <ul class="grid grid-cols-2 gap-4 md:grid-cols-3">
        <li v-for="(category, i) in categories" :key="category.id">
          <NuxtLink
            :to="categoryPath(category.slug)"
            class="group flex h-full flex-col overflow-hidden rounded-xl border bg-card shadow-sm transition duration-200 hover:-translate-y-1 hover:shadow-lg"
          >
            <div
              class="flex h-24 items-start justify-between p-3 text-xs font-medium"
              :style="{ backgroundColor: swatch(i).bg, color: swatch(i).ink }"
            >
              <bdi dir="ltr" class="opacity-80">{{ chipCode(i) }}</bdi>
              <span class="opacity-0 transition-opacity group-hover:opacity-100" aria-hidden="true">←</span>
            </div>
            <div class="grid gap-1 p-4">
              <span class="font-bold leading-7">{{ category.name }}</span>
              <span class="text-xs text-muted-foreground">{{ formatNumber(category.product_count) }} محصول</span>
            </div>
          </NuxtLink>
        </li>
      </ul>
    </section>

    <section v-if="newest?.results.length" id="newest" aria-labelledby="newest-title" class="scroll-mt-24">
      <div class="mb-5 flex items-end justify-between gap-3">
        <h2 id="newest-title" class="font-display text-2xl font-bold text-primary sm:text-3xl">جدیدترین محصولات</h2>
        <NuxtLink to="/products" class="mb-1 text-sm font-medium text-primary underline-offset-4 hover:underline">
          مشاهده همه ←
        </NuxtLink>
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
