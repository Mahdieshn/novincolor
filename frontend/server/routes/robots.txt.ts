// Pages that must not be indexed (they also carry <meta name="robots" content="noindex">).
const disallowed = ['/cart', '/checkout', '/account', '/order', '/payment', '/login', '/search', '/api/', '/admin/']

export default defineEventHandler((event) => {
  setHeader(event, 'Content-Type', 'text/plain; charset=utf-8')
  setHeader(event, 'Cache-Control', 'public, max-age=3600')
  return [
    'User-agent: *',
    ...disallowed.map((path) => `Disallow: ${path}`),
    '',
    `Sitemap: ${siteOrigin(event)}/sitemap.xml`,
    '',
  ].join('\n')
})
