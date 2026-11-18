import type { LocationQueryValue } from 'vue-router'

type QueryValue = LocationQueryValue | LocationQueryValue[] | undefined

function first(value: QueryValue): string {
  const v = Array.isArray(value) ? value[0] : value
  return v ?? ''
}

// Every non-empty value of a repeatable parameter (?brand=a&brand=b), without duplicates.
function all(value: QueryValue): string[] {
  const values = Array.isArray(value) ? value : [value]
  return [...new Set(values.filter((v): v is string => typeof v === 'string' && v !== ''))]
}

export const ORDERINGS = [
  { value: 'default', label: 'پیش‌فرض' },
  { value: 'newest', label: 'جدیدترین' },
  { value: 'bestselling', label: 'پرفروش‌ترین' },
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
    // Several values are allowed (any of them). `category` is only set on /products and /search;
    // category pages take their category from the route instead.
    category: all(route.query.category),
    brand: all(route.query.brand),
    ordering: first(route.query.ordering) || 'default',
    inStock: first(route.query.in_stock) === '1',
    featured: first(route.query.featured) === '1',
    minPrice: first(route.query.min_price),
    maxPrice: first(route.query.max_price),
  }))

  // Number of selected options (each chosen category/brand counts).
  const activeCount = computed(() => {
    const f = filters.value
    return f.category.length + f.brand.length
      + [f.inStock, f.featured, f.minPrice, f.maxPrice, f.ordering !== 'default'].filter(Boolean).length
  })

  // Merge `patch` into the current query; empty values remove the key.
  // Any change except page itself goes back to page 1.
  function update(patch: Record<string, string | string[] | undefined>) {
    const query: Record<string, string | string[]> = {}
    for (const [key, value] of Object.entries({ ...route.query, page: undefined, ...patch })) {
      const values = all(value as QueryValue)
      if (values.length) query[key] = values.length === 1 ? values[0]! : values
    }
    return router.push({ query })
  }

  // Select or unselect one value of a multi-select filter.
  function toggle(key: 'category' | 'brand', value: string) {
    const current = filters.value[key]
    return update({ [key]: current.includes(value) ? current.filter((v) => v !== value) : [...current, value] })
  }

  // Keeps everything but the filters (e.g. `q` on the search page).
  function reset() {
    return update({ category: undefined, brand: undefined, ordering: undefined, in_stock: undefined, featured: undefined, min_price: undefined, max_price: undefined })
  }

  return { filters, activeCount, update, toggle, reset }
}
