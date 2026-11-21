<script setup lang="ts">
import { ArrowDownUp, ChevronLeft, PackageSearch, SlidersHorizontal, X } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Sheet, SheetClose, SheetContent, SheetDescription, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { Skeleton } from '@/components/ui/skeleton'
import type { Paginated, ProductListItem } from '~/types/api'

const PAGE_SIZE = 24

const props = defineProps<{ title: string; description?: string; category?: string; brand?: string; q?: string; exact?: boolean }>()

const [{ data: brands }, { data: categories }, { data: priceBounds }] = await Promise.all([
  useBrands(),
  useCategories(),
  useAsyncData('catalog:price-bounds', async (_app, { signal }) => {
    const [lowest, highest] = await Promise.all(['price', '-price'].map(ordering =>
      $fetch<Paginated<ProductListItem>>('/api/products/', { query: { ordering, page_size: 1 }, signal }),
    ))
    // Independent of the active filters, so the slider keeps its scale while results change.
    return { min: lowest?.results[0]?.final_price, max: highest?.results[0]?.final_price }
  }),
])

const { filters, update, toggle, reset } = useProductFilters()
const filtersOpen = ref(false)

const activeFilters = computed(() => {
  const f = filters.value
  const mapOptions = (key: 'category' | 'brand', options: { slug: string; name: string }[] | null | undefined) =>
    f[key].map(slug => ({
      key: `${key}:${slug}`,
      label: options?.find(option => option.slug === slug)?.name ?? slug,
      remove: () => toggle(key, slug),
    }))

  return [
    ...(props.category ? [] : mapOptions('category', categories.value)),
    ...(props.brand ? [] : mapOptions('brand', brands.value)),
    ...(f.inStock ? [{ key: 'stock', label: 'فقط کالاهای موجود', remove: () => update({ in_stock: undefined }) }] : []),
    ...(f.featured ? [{ key: 'featured', label: 'محصولات منتخب', remove: () => update({ featured: undefined }) }] : []),
    ...([
      { key: 'min_price', value: f.minPrice, prefix: 'از' },
      { key: 'max_price', value: f.maxPrice, prefix: 'تا' },
    ] as const).filter(price => price.value).map(({ key, value, prefix }) => ({
      key,
      label: `${prefix} ${/^\d+$/.test(value) ? formatToman(Number(value)) : value}`,
      remove: () => update({ [key]: undefined }),
    })),
  ]
})

const hasSelections = computed(() => activeFilters.value.length > 0 || filters.value.ordering !== 'default')

const query = computed(() => ({
  // The listing route can fix a category or brand independently of the URL filters.
  category: props.category ? [props.category] : filters.value.category.length ? filters.value.category : undefined,
  q: props.q || undefined,
  exact: props.q && props.exact ? 1 : undefined,
  brand: props.brand ? [props.brand] : filters.value.brand.length ? filters.value.brand : undefined,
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
watch(() => route.path, () => { filtersOpen.value = false })
</script>

<template>
  <div>
    <nav class="mb-4 flex items-center gap-2 text-sm text-muted-foreground" aria-label="مسیر صفحه">
      <NuxtLink to="/" class="rounded-sm hover:text-primary focus-visible:outline-2">خانه</NuxtLink>
      <ChevronLeft class="size-3.5 shrink-0" aria-hidden="true" />
      <template v-if="category || brand || q">
        <NuxtLink to="/products" class="shrink-0 rounded-sm hover:text-primary focus-visible:outline-2">فروشگاه</NuxtLink>
        <ChevronLeft class="size-3.5 shrink-0" aria-hidden="true" />
      </template>
      <span class="min-w-0 truncate font-medium text-foreground" aria-current="page">{{ q ? 'جستجو' : title }}</span>
    </nav>

    <header class="catalog-banner relative isolate mb-5 overflow-hidden rounded-2xl bg-surface-brand-deep px-5 py-7 sm:mb-7 sm:px-8 sm:py-9">
      <div class="catalog-swatches pointer-events-none absolute inset-y-0 end-0 -z-10 w-2/3 sm:w-1/2" aria-hidden="true" />
      <div class="relative max-w-xl">
        <h1 class="wrap-anywhere text-2xl leading-[1.65] font-extrabold text-brand-ivory sm:text-4xl">{{ title }}</h1>
        <p v-if="description" class="mt-1 max-w-md text-sm leading-7 text-brand-ivory/85 sm:mt-2 sm:text-base">{{ description }}</p>
      </div>
    </header>

    <div class="grid items-start gap-5 lg:grid-cols-[15.5rem_minmax(0,1fr)] lg:gap-6">
      <aside aria-labelledby="catalog-filter-title" class="sticky top-32 hidden max-h-[calc(100dvh-9rem)] overflow-y-auto rounded-2xl border bg-card lg:block">
        <div class="sticky top-0 z-10 flex items-center gap-2 border-b bg-card px-4 py-3.5">
          <SlidersHorizontal class="size-4 text-primary" aria-hidden="true" />
          <h2 id="catalog-filter-title" class="font-bold">فیلترها</h2>
        </div>
        <ProductFilters :with-category="!category" :hide-brand="!!brand" :price-bounds="priceBounds" />
      </aside>

      <section class="min-w-0" aria-label="فهرست محصولات">
        <div class="mb-4 flex flex-wrap items-center justify-between gap-x-3 gap-y-2 rounded-xl border bg-card p-2.5 sm:px-3.5">
          <p class="flex min-h-10 items-center gap-2 px-1 text-sm font-medium" role="status">
            <template v-if="data && !error">
              <span class="font-extrabold text-primary">{{ formatNumber(data.count) }}</span>
              <span>محصول</span>
            </template>
            <span v-else>محصولات</span>
          </p>

          <div class="flex flex-wrap items-center gap-2">
            <Sheet v-model:open="filtersOpen">
              <SheetTrigger as-child>
                <Button variant="outline" class="h-11 rounded-lg bg-background px-3 lg:hidden">
                  <SlidersHorizontal aria-hidden="true" />
                  فیلترها
                  <span v-if="activeFilters.length" class="rounded bg-primary px-1.5 leading-5 text-primary-foreground">{{ formatNumber(activeFilters.length) }}</span>
                </Button>
              </SheetTrigger>
              <SheetContent
                side="bottom"
                :show-close="false"
                class="mx-auto max-h-[min(88dvh,45rem)] max-w-xl gap-0 rounded-t-3xl motion-reduce:transition-none motion-reduce:data-[state=open]:animate-none motion-reduce:data-[state=closed]:animate-none"
                dir="rtl"
              >
                <SheetHeader class="flex flex-row items-center justify-between gap-3 border-b px-5 py-3">
                  <SheetTitle class="flex items-center gap-2 text-base">
                    <SlidersHorizontal class="size-4 text-primary" aria-hidden="true" />
                    فیلترها
                  </SheetTitle>
                  <SheetDescription class="sr-only">فیلترهای فهرست محصولات را انتخاب کنید.</SheetDescription>
                  <SheetClose as-child>
                    <Button variant="ghost" size="icon" class="size-11" aria-label="بستن فیلترها"><X /></Button>
                  </SheetClose>
                </SheetHeader>
                <div class="min-h-0 flex-1 overflow-y-auto overscroll-contain px-1">
                  <ProductFilters :with-category="!category" :hide-brand="!!brand" :price-bounds="priceBounds" />
                </div>
                <div class="border-t px-5 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">
                  <SheetClose as-child>
                    <Button class="h-11 w-full">نمایش محصولات</Button>
                  </SheetClose>
                </div>
              </SheetContent>
            </Sheet>

            <Select
              :model-value="filters.ordering"
              @update:model-value="(value) => update({ ordering: value === 'default' ? undefined : String(value) })"
            >
              <SelectTrigger aria-label="مرتب‌سازی محصولات" class="cursor-pointer rounded-lg bg-background px-2.5 shadow-none hover:bg-accent data-[size=default]:h-11 sm:px-3">
                <ArrowDownUp class="size-4 text-primary" aria-hidden="true" />
                <SelectValue placeholder="مرتب‌سازی" />
              </SelectTrigger>
              <SelectContent position="popper" align="end">
                <SelectItem v-for="option in ORDERINGS" :key="option.value" :value="option.value">{{ option.label }}</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        <div v-if="hasSelections" class="mb-4 flex flex-wrap items-center gap-2" aria-label="فیلترهای اعمال‌شده">
          <Button
            v-for="filter in activeFilters"
            :key="filter.key"
            variant="secondary"
            size="sm"
            class="h-auto min-h-9 max-w-full rounded-full whitespace-normal"
            :aria-label="`حذف فیلتر ${filter.label}`"
            @click="filter.remove()"
          >
            <span class="wrap-anywhere">{{ filter.label }}</span>
            <X class="size-3.5" aria-hidden="true" />
          </Button>
          <Button variant="ghost" size="sm" class="min-h-9 text-primary" @click="reset()">پاک کردن همه</Button>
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

        <div v-if="error" class="rounded-2xl border border-destructive/40 bg-card p-8 text-center" role="alert">
          <p class="text-destructive">{{ errorMessage }}</p>
          <Button class="mt-3" variant="outline" size="sm" @click="refresh()">تلاش دوباره</Button>
        </div>

        <div v-else-if="status === 'pending' && !data" class="catalog-grid" role="status" aria-label="در حال دریافت محصولات">
          <div v-for="n in 8" :key="n" class="overflow-hidden rounded-xl border bg-card" aria-hidden="true">
            <Skeleton class="aspect-square rounded-none" />
            <div class="grid h-27 content-between p-2.5 sm:p-3">
              <Skeleton class="h-3 w-1/3" />
              <Skeleton class="h-4 w-4/5" />
              <Skeleton class="h-12 w-full rounded-lg" />
            </div>
          </div>
        </div>

        <div v-else-if="data && data.results.length === 0" class="grid min-h-64 justify-items-center gap-3 rounded-2xl border bg-card px-5 py-10 text-center">
          <span class="grid size-14 place-items-center rounded-2xl bg-muted text-primary"><PackageSearch class="size-6" aria-hidden="true" /></span>
          <h2 class="font-display text-lg font-bold">محصولی پیدا نشد</h2>
          <p v-if="activeFilters.length" class="text-sm text-muted-foreground">فیلترها را تغییر دهید تا محصولات بیشتری ببینید.</p>
          <p v-else-if="q" class="text-sm text-muted-foreground">عبارت دیگری را در کادر جستجو وارد کنید.</p>
          <Button v-if="hasSelections" variant="outline" @click="reset()">پاک کردن فیلترها</Button>
          <Button v-else-if="category || brand || q" as-child variant="outline"><NuxtLink to="/products">مشاهده همه محصولات</NuxtLink></Button>
        </div>

        <template v-else-if="data">
          <ul
            class="catalog-grid transition-opacity motion-reduce:transition-none"
            :class="{ 'opacity-65': status === 'pending' }"
            :aria-busy="status === 'pending'"
          >
            <li v-for="product in data.results" :key="product.id" class="min-w-0">
              <ProductCard :product="product" />
            </li>
          </ul>
          <ProductPagination :page="filters.page" :total-pages="totalPages" />
        </template>
      </section>
    </div>
  </div>
</template>

<style scoped>
@reference "../assets/css/tailwind.css";

.catalog-grid {
  @apply grid grid-cols-2 items-stretch gap-2.5 sm:gap-4 md:grid-cols-3 xl:grid-cols-4;
}

.catalog-banner {
  background-image: linear-gradient(105deg, var(--surface-brand), var(--surface-brand-deep) 70%);
}

.catalog-swatches {
  background: linear-gradient(121deg,
    var(--brand-orange) 0 9%, #c45424 9% 22%, #9d3524 22% 42%,
    #812019 42% 61%, var(--brand-maroon) 61% 79%, transparent 79%);
  mask-image: linear-gradient(to right, black, transparent);
  opacity: .45;
}

@media (min-width: 640px) {
  .catalog-swatches { opacity: .8; }
}
</style>
