import type { HomePageContent } from '~/types/homepage'

export function useHomepage() {
  return useFetch<HomePageContent>('/api/homepage/', { key: 'page:homepage' })
}
