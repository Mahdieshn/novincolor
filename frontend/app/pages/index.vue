<script setup lang="ts">
import type { Paginated, ProductListItem, PostListItem } from '~/types/api'

useSeoMeta({ title: 'فروشگاه اینترنتی رنگ و محصولات مراقبت از خودرو', description: 'خرید آنلاین اسپری رنگ، پولیش، واکس و محصولات نظافت و نگهداری خودرو از نوین‌کالر.' })
const [{ data: categories }, { data: newest, error: productsError, refresh: refreshProducts }, { data: posts }, { data: brands }] = await Promise.all([
  useCategories(),
  useFetch<Paginated<ProductListItem>>('/api/products/', { query: { ordering: 'newest', in_stock: 1, page_size: 12 }, key: 'home:newest' }),
  useFetch<Paginated<PostListItem>>('/api/posts/', { query: { page_size: 3 }, key: 'home:posts' }),
  useBrands(),
])
</script>

<template>
  <div class="home-page space-y-14 pb-6 sm:space-y-20">
    <div class="space-y-5"><HomeHero /><HomeBenefits /></div>
    <HomeCategories :categories="categories || []" />
    <HomeProductSlider v-if="newest?.results.length" :products="newest.results" />
    <div v-else class="rounded-3xl border bg-card p-8 text-center"><h2 class="font-display text-xl font-bold">تازه‌های فروشگاه</h2><p class="my-4 text-sm text-muted-foreground">{{ productsError ? 'دریافت محصولات با مشکل روبه‌رو شد. دوباره تلاش کنید.' : 'برای کشف محصولات و بررسی موجودی، به فروشگاه سر بزنید.' }}</p><button v-if="productsError" type="button" class="home-action" @click="refreshProducts()">تلاش دوباره</button><NuxtLink v-else to="/products" class="home-action">رفتن به فروشگاه</NuxtLink></div>
    <HomeCollections />
    <HomeRoutine />
    <HomeBrands :brands="brands || []" />
    <HomeJournal v-if="posts?.results.length" :posts="posts.results.slice(0, 3)" />
    <HomeFaq />
    <HomeConsultation />
  </div>
</template>

<style>
.home-page .home-eyebrow { color: var(--primary); font-size: .72rem; font-weight: 600; }
.home-page .home-title { margin-top: .75rem; font-family: var(--font-display); font-size: clamp(1.4rem, 2.7vw, 1.9rem); line-height: 1.7; font-weight: 750; }
.home-page .home-action { display: inline-flex; align-items: center; justify-content: center; gap: .75rem; border-radius: 12px; background: var(--primary); color: var(--primary-foreground); padding: 12px 20px; font-size: .8rem; font-weight: 600; cursor: pointer; transition: opacity .2s; }
.home-page .home-action:hover { opacity: .85; }
.home-page .home-text-link { display: inline-flex; align-items: center; gap: .5rem; color: var(--primary); font-size: .8rem; font-weight: 600; }
.home-page a:focus-visible, .home-page button:focus-visible { outline: 2px solid var(--ring); outline-offset: 4px; }
</style>
