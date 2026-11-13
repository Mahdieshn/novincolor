import type { H3Event } from 'h3'

// Public address of the site, used for absolute URLs in robots.txt and the sitemap.
// Set NUXT_PUBLIC_SITE_URL in production (e.g. https://example.com): behind Nginx the request's
// own host and protocol may not be the public ones.
export function siteOrigin(event: H3Event): string {
  const configured = String(useRuntimeConfig(event).public.siteUrl ?? '').replace(/\/+$/, '')
  return configured || getRequestURL(event).origin
}
