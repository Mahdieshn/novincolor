import type { LocationQueryValue } from 'vue-router'

function first(value: LocationQueryValue | LocationQueryValue[] | undefined): string {
  const v = Array.isArray(value) ? value[0] : value
  return v ?? ''
}

export const ORDERINGS = [
  { value: 'default', label: 'پیش‌فرض' },
  { value: 'newest', label: 'جدیدترین' },
  { value: 'price', label: 'ارزان‌ترین' },
  { value: '-price', label: 'گران‌ترین' },
] as const

// Product list filters live in the URL query string, so a filtered list is
// shareable, survives refresh and works with SSR.
export function useProductFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed(() => ({
    page: Math.max(1, Number.parseInt(first(route.query.page), 10) || 1),
    // Only set on /products and /search; category pages take the category from the route instead.
    category: first(route.query.category),
    brand: first(route.query.brand),
    ordering: first(route.query.ordering) || 'default',
    inStock: first(route.query.in_stock) === '1',
    minPrice: first(route.query.min_price),
    maxPrice: first(route.query.max_price),
  }))

  const activeCount = computed(() => {
    const f = filters.value
    return [f.category, f.brand, f.inStock, f.minPrice, f.maxPrice, f.ordering !== 'default'].filter(Boolean).length
  })

  // Merge `patch` into the current query; empty values remove the key.
  // Any change except page itself goes back to page 1.
  function update(patch: Record<string, string | undefined>) {
    const query: Record<string, string> = {}
    for (const [key, value] of Object.entries({ ...route.query, page: undefined, ...patch })) {
      const v = first(value as LocationQueryValue | LocationQueryValue[] | undefined)
      if (v) query[key] = v
    }
    return router.push({ query })
  }

  // Keeps everything but the filters (e.g. `q` on the search page).
  function reset() {
    return update({ category: undefined, brand: undefined, ordering: undefined, in_stock: undefined, min_price: undefined, max_price: undefined })
  }

  return { filters, activeCount, update, reset }
}
