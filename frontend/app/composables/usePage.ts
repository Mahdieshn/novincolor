import type { ContactInfo, StaticPage } from '~/types/content'

// A static page (about-us, contact, faq, terms, privacy). Fetched during SSR; an unknown page is a 404.
export async function useStaticPage(slug: string) {
  const { data: page, error } = await useFetch<StaticPage>(`/api/pages/${slug}/`, { key: `page:${slug}` })
  if (!page.value) {
    throw createError({ statusCode: error.value?.statusCode === 404 ? 404 : 503, statusMessage: 'صفحه پیدا نشد', fatal: true })
  }
  useSeoMeta({ title: () => page.value?.seo_title, description: () => page.value?.description })
  return page as Ref<StaticPage>
}

// Shop contact details, shared (same key) between the footer and the contact page.
export function useContact() {
  return useFetch<ContactInfo>('/api/contact/', { key: 'site:contact' })
}
