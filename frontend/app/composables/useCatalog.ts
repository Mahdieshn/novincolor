import type { Brand, Category } from '~/types/api'

// Public catalog lookups. Fetched during SSR and shared (same key) between
// the header, the footer and the pages, so each is requested once per page load.
export function useCategories() {
  return useFetch<Category[]>('/api/categories/', { key: 'catalog:categories' })
}

export function useBrands() {
  return useFetch<Brand[]>('/api/brands/', { key: 'catalog:brands' })
}
