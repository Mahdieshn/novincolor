import type { Province } from '~/types/api'

// Standard provinces and their cities (about 1000 rows, fetched once and shared by key).
export function useProvinces() {
  return useFetch<Province[]>('/api/provinces/', { key: 'core:provinces' })
}
