// Forward /api, /admin, /static and /media to Django, keeping the exact path
// (including the trailing slash) and passing redirects/cookies to the browser as-is.
// In production Nginx does this before the request reaches Nuxt; this keeps
// local development and server-side fetches working the same way.
const proxiedPrefixes = ['/api/', '/admin/', '/static/', '/media/']

export default defineEventHandler((event) => {
  const path = event.path
  if (!proxiedPrefixes.some((prefix) => path.startsWith(prefix))) {
    return
  }
  const { apiBase } = useRuntimeConfig(event)
  return proxyRequest(event, `${apiBase}${path}`, {
    fetchOptions: { redirect: 'manual' },
  })
})
