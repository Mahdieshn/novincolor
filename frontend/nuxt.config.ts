import tailwindcss from '@tailwindcss/vite'

// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  ssr: true,
  modules: ['shadcn-nuxt'],
  css: ['~/assets/css/tailwind.css'],
  vite: {
    plugins: [tailwindcss()],
  },
  shadcn: {
    prefix: '',
    componentDir: '@/components/ui',
  },
  runtimeConfig: {
    // Overridable with NUXT_API_BASE at runtime (Django address).
    apiBase: 'http://127.0.0.1:8000',
    public: {
      // Comma-separated gateway codes the shop enables; must match the backend's PAYMENT_GATEWAYS.
      // The backend has no endpoint that lists them. Default: the fake "dev" bank while developing
      // (the backend only enables it with DEBUG=True), "saderat" in a production build.
      // Override with NUXT_PUBLIC_PAYMENT_GATEWAYS (e.g. "saderat,kish").
      paymentGateways: process.env.NODE_ENV === 'production' ? 'saderat' : 'dev',
    },
  },
})
