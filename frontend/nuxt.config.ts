// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  ssr: true,
  runtimeConfig: {
    // Overridable with NUXT_API_BASE at runtime (Django address).
    apiBase: 'http://127.0.0.1:8000',
  },
  // In dev, mirror the production Nginx layout: /api and /admin go to Django.
  routeRules: {
    '/api/**': { proxy: 'http://127.0.0.1:8000/api/**' },
    '/admin/**': { proxy: 'http://127.0.0.1:8000/admin/**' },
    '/static/**': { proxy: 'http://127.0.0.1:8000/static/**' },
  },
})
