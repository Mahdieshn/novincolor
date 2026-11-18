<script setup lang="ts">
import { SlidersHorizontal } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { Skeleton } from '@/components/ui/skeleton'
import type { Paginated, ProductListItem } from '~/types/api'

const PAGE_SIZE = 24

// Filtered, paginated product grid shared by the category and search pages.
const props = defineProps<{ category?: string; q?: string; exact?: boolean }>()

// Preload for ProductFilters (same keys, fetched during SSR).
await useBrands()
await useCategories()

const { filters, activeCount, reset } = useProductFilters()
const filtersOpen = ref(false)

const query = computed(() => ({
  // Fixed by the page (category route) or chosen in the filter panel (/products, /search).
  category: props.category ? [props.category] : filters.value.category.length ? filters.value.category : undefined,
  q: props.q || undefined,
  exact: props.q && props.exact ? 1 : undefined,
  brand: filters.value.brand.length ? filters.value.brand : undefined,
  ordering: filters.value.ordering === 'default' ? undefined : filters.value.ordering,
  in_stock: filters.value.inStock ? 1 : undefined,
  featured: filters.value.featured ? 1 : undefined,
  min_price: filters.value.minPrice || undefined,
  max_price: filters.value.maxPrice || undefined,
  page: filters.value.page > 1 ? filters.value.page : undefined,
  page_size: PAGE_SIZE,
}))

const { data, status, error, refresh } = await useFetch<Paginated<ProductListItem>>('/api/products/', {
  query,
})

// A page past the end is a real 404 (good for SEO); other errors are shown inline.
if (error.value?.statusCode === 404) {
  throw createError({ statusCode: 404, statusMessage: 'صفحه پیدا نشد', fatal: true })
}

const totalPages = computed(() => Math.max(1, Math.ceil((data.value?.count ?? 0) / PAGE_SIZE)))
const errorMessage = computed(() => (error.value ? toApiError(error.value).message : ''))

const route = useRoute()
// Same search with the typo correction switched on or off (filters are kept, the page restarts).
function searchLink(exact: boolean) {
  return { path: route.path, query: { ...route.query, exact: exact ? '1' : undefined, page: undefined } }
}
watch(() => route.fullPath, () => { filtersOpen.value = false })
</script>

<template>
  <div class="grid gap-6 lg:grid-cols-[16rem_1fr]">
    <aside class="hidden lg:block">
      <div class="rounded-xl lg:sticky lg:top-24 border p-4">
        <h2 class="mb-4 font-bold">فیلترها</h2>
        <ProductFilters :with-category="!category" />
      </div>
    </aside>

    <section>
      <div class="mb-4 flex items-center justify-between gap-2">
        <!-- The total count is deliberately not shown. -->
        <span />

        <Sheet v-model:open="filtersOpen">
          <SheetTrigger as-child>
            <Button variant="outline" size="sm" class="lg:hidden">
              <SlidersHorizontal />
              فیلترها
              <span v-if="activeCount > 0">({{ formatNumber(activeCount) }})</span>
            </Button>
          </SheetTrigger>
          <SheetContent side="right" class="w-80 overflow-y-auto">
            <SheetHeader>
              <SheetTitle>فیلترها</SheetTitle>
            </SheetHeader>
            <div class="px-4 pb-6">
              <ProductFilters :with-category="!category" />
            </div>
          </SheetContent>
        </Sheet>
      </div>

      <p v-if="data?.search?.corrected && !exact" class="mb-4 rounded-xl bg-muted px-4 py-3 text-sm" role="status">
        نتایج پیدا شده برای «<strong>{{ data.search.corrected }}</strong>».
        <NuxtLink :to="searchLink(true)" class="font-medium text-primary underline-offset-4 hover:underline">
          نمایش نتایج «{{ data.search.query }}»
        </NuxtLink>
      </p>
      <p v-else-if="exact" class="mb-4 rounded-xl bg-muted px-4 py-3 text-sm" role="status">
        جستجوی دقیق «<strong>{{ q }}</strong>».
        <NuxtLink v-if="data?.search?.corrected" :to="searchLink(false)" class="font-medium text-primary underline-offset-4 hover:underline">
          نمایش نتایج «{{ data.search.corrected }}»
        </NuxtLink>
      </p>

      <div v-if="error" class="rounded-xl border border-destructive/40 p-6 text-center" role="alert">
        <p class="text-destructive">{{ errorMessage }}</p>
        <Button class="mt-3" variant="outline" size="sm" @click="refresh()">تلاش دوباره</Button>
      </div>

      <div v-else-if="status === 'pending' && !data" class="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-4">
        <Skeleton v-for="n in 8" :key="n" class="aspect-[3/4] rounded-xl" />
      </div>

      <div v-else-if="data && data.results.length === 0" class="rounded-xl border p-10 text-center">
        <p class="font-medium">محصولی پیدا نشد.</p>
        <Button v-if="activeCount > 0" class="mt-3" variant="outline" size="sm" @click="reset()">
          حذف فیلترها
        </Button>
      </div>

      <template v-else-if="data">
        <ul
          :key="route.fullPath.split('#')[0]"
          class="stagger-in grid grid-cols-2 gap-4 transition-opacity md:grid-cols-3 xl:grid-cols-4"
          :class="{ 'opacity-60': status === 'pending' }"
        >
          <li v-for="(product, i) in data.results" :key="product.id" :style="{ '--i': i }">
            <ProductCard :product="product" />
          </li>
        </ul>
        <ProductPagination :page="filters.page" :total-pages="totalPages" />
      </template>
    </section>
  </div>
</template>
