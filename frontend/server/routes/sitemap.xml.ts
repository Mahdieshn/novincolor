// Sitemap generated from the API: home, product list, every category and brand, and every active product.
// Persian slugs are percent-encoded, as in the page URLs.
interface Page<T> { next: string | null, results: T[] }

const MAX_PAGES = 100 // 100 pages x 100 products: a safety stop, the shop has about 300 products

const escapeXml = (value: string) =>
  value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

export default defineEventHandler(async (event) => {
  const { apiBase } = useRuntimeConfig(event)
  const origin = siteOrigin(event)

  try {
    const [categories, brands] = await Promise.all([
      $fetch<{ slug: string }[]>(`${apiBase}/api/categories/`),
      $fetch<{ slug: string }[]>(`${apiBase}/api/brands/`),
    ])

    const products: string[] = []
    for (let page = 1; page <= MAX_PAGES; page++) {
      const data = await $fetch<Page<{ slug: string }>>(`${apiBase}/api/products/`, {
        query: { page, page_size: 100 },
      })
      products.push(...data.results.map((p) => p.slug))
      if (!data.next) break
    }

    const paths = [
      '/',
      '/products',
      // Static pages (the old Persian privacy address redirects to /privacy).
      '/about-us',
      '/contact-us',
      '/faq',
      '/terms',
      '/privacy',
      ...categories.map((c) => `/product-category/${encodeURIComponent(c.slug)}`),
      ...brands.map((b) => `/brand/${encodeURIComponent(b.slug)}`),
      ...products.map((slug) => `/product/${encodeURIComponent(slug)}`),
    ]

    setHeader(event, 'Content-Type', 'application/xml; charset=utf-8')
    setHeader(event, 'Cache-Control', 'public, max-age=3600')
    return `<?xml version="1.0" encoding="UTF-8"?>\n`
      + `<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n`
      + paths.map((path) => `  <url><loc>${escapeXml(origin + path)}</loc></url>`).join('\n')
      + `\n</urlset>\n`
  } catch {
    // Never serve a half-empty sitemap: a 502 makes crawlers retry instead of dropping pages.
    throw createError({ statusCode: 502, statusMessage: 'Sitemap unavailable' })
  }
})
