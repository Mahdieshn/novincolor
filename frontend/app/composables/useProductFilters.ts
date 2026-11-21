import type { LocationQueryValue } from 'vue-router'

type QueryValue = LocationQueryValue | LocationQueryValue[] | undefined
type Facet = 'category' | 'brand'
type FacetDefaults = Partial<Record<Facet, string>>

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
export function useProductFilters(defaults: FacetDefaults = {}) {
  const route = useRoute()
  const router = useRouter()

  function selection(key: Facet) {
    const value = route.query[key]
    const initial = defaults[key]
    return value === undefined && initial ? [initial] : all(value)
  }

  const filters = computed(() => ({
    page: Math.max(1, Number.parseInt(first(route.query.page), 10) || 1),
    category: selection('category'),
    brand: selection('brand'),
    ordering: first(route.query.ordering) || 'default',
    inStock: first(route.query.in_stock) === '1',
    featured: first(route.query.featured) === '1',
    minPrice: first(route.query.min_price),
    maxPrice: first(route.query.max_price),
  }))

  function isDefaultSelection(key: Facet, values = filters.value[key]) {
    const initial = defaults[key]
    return initial ? values.length === 1 && values[0] === initial : values.length === 0
  }

  const isFiltered = computed(() => {
    const { inStock, featured, minPrice, maxPrice, ordering } = filters.value
    return !isDefaultSelection('category') || !isDefaultSelection('brand')
      || Boolean(inStock || featured || minPrice || maxPrice || ordering !== 'default')
  })

  // An empty facet query explicitly clears the route's default selection.
  function update(patch: Record<string, string | string[] | undefined>) {
    const query: Record<string, string | string[]> = {}
    for (const [key, value] of Object.entries({ ...route.query, page: undefined, ...patch })) {
      const values = all(value as QueryValue)
      if ((key === 'category' || key === 'brand') && defaults[key] && value !== undefined) {
        if (!isDefaultSelection(key, values)) query[key] = values.length > 1 ? values : values[0] ?? ''
        continue
      }
      if (values.length) query[key] = values.length === 1 ? values[0]! : values
    }
    return router.push({ query })
  }

  // Select or unselect one value of a multi-select filter.
  function toggle(key: Facet, value: string) {
    const current = filters.value[key]
    return update({ [key]: current.includes(value) ? current.filter((v) => v !== value) : [...current, value] })
  }

  // Keeps everything but the filters (e.g. `q` on the search page).
  function reset() {
    return update({ category: '', brand: '', ordering: undefined, in_stock: undefined, featured: undefined, min_price: undefined, max_price: undefined })
  }

  return { filters, isFiltered, isDefaultSelection, update, toggle, reset }
}
