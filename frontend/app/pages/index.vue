<script setup lang="ts">
import type { Paginated, ProductListItem, PostListItem } from '~/types/api'
import type { HomeSection, HomeSectionKey } from '~/types/homepage'

const [{ data: home, error: homeError }, { data: categories }, { data: featured, error: featuredError, refresh: refreshFeatured }, { data: bestsellers }, { data: posts }, { data: brands }] = await Promise.all([
  useHomepage(),
  useCategories(),
  useFetch<Paginated<ProductListItem>>('/api/products/', { query: { featured: 1, in_stock: 1, page_size: 12 }, key: 'home:featured' }),
  useFetch<Paginated<ProductListItem>>('/api/products/', { query: { ordering: 'bestselling', in_stock: 1, page_size: 12 }, key: 'home:bestsellers' }),
  useFetch<Paginated<PostListItem>>('/api/posts/', { query: { page_size: 3 }, key: 'home:posts' }),
  useBrands(),
])
if (!home.value) throw createError({ statusCode: 503, statusMessage: 'محتوای صفحه در دسترس نیست؛ کمی بعد دوباره تلاش کنید.', cause: homeError.value, fatal: true })
const sections = computed(() => Object.fromEntries(home.value!.sections.map(section => [section.key, section])) as Partial<Record<HomeSectionKey, HomeSection>>)
useSeoMeta({ title: () => home.value?.seo_title, description: () => home.value?.seo_description })
</script>

<template>
  <div class="home-page space-y-14 pb-6 sm:space-y-20">
    <h1 v-if="!sections.hero?.items.length" class="sr-only">{{ home?.seo_title }}</h1>
    <div v-if="sections.hero?.items.length || sections.benefits?.items.length" class="space-y-5"><HomeHero v-if="sections.hero?.items.length" :section="sections.hero" /><HomeBenefits v-if="sections.benefits?.items.length" :section="sections.benefits" /></div>
    <HomeCategories v-reveal v-if="sections.categories" :section="sections.categories" :categories="categories || []" />
    <template v-if="sections.featured">
      <HomeProductSlider v-reveal v-if="featured?.results.length" :section="sections.featured" :products="featured.results" />
      <!-- No featured product picked yet: a retry card only when the request failed, otherwise the section stays hidden. -->
      <div v-else-if="featuredError" class="rounded-3xl border bg-card p-8 text-center"><h2 class="font-display text-xl font-bold">{{ sections.featured.title }}</h2><p class="my-4 text-sm text-muted-foreground">دریافت محصولات با مشکل روبه‌رو شد. دوباره تلاش کنید.</p><button type="button" class="home-action" @click="refreshFeatured()">تلاش دوباره</button></div>
    </template>
    <HomeCollections v-reveal v-if="sections.collections?.items.length" :section="sections.collections" />
    <HomeProductSlider v-reveal v-if="sections.bestsellers && bestsellers?.results.length" :section="sections.bestsellers" :products="bestsellers.results" />
    <HomeRoutine v-reveal v-if="sections.routine?.items.length" :section="sections.routine" />
    <HomeBrands v-reveal v-if="sections.brands" :section="sections.brands" :brands="brands || []" />
    <HomeJournal v-reveal v-if="sections.journal && posts?.results.length" :section="sections.journal" :posts="posts.results.slice(0, 3)" />
    <HomeFaq v-reveal v-if="sections.faq?.items.length" :section="sections.faq" />
    <HomeConsultation v-reveal v-if="sections.consultation" :section="sections.consultation" />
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
