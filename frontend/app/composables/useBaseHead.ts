// Document-level settings shared by app.vue and error.vue (the error page renders outside app.vue).
export function useBaseHead() {
  useHead({
    htmlAttrs: { lang: 'fa', dir: 'rtl' },
    titleTemplate: (title) => (title ? `${title} | نوین‌کالر` : 'نوین‌کالر'),
    link: [
      { rel: 'icon', href: '/favicon.ico?v=2', sizes: '16x16 32x32 48x48' },
      { rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg?v=2', sizes: 'any' },
    ],
    meta: [
      { name: 'viewport', content: 'width=device-width, initial-scale=1, viewport-fit=cover' },
      { name: 'theme-color', content: '#680001' },
      { name: 'color-scheme', content: 'light dark' },
    ],
    // Applies the saved/system theme before the first paint (no light flash on dark).
    script: [{ innerHTML: THEME_INIT_SCRIPT, tagPosition: 'head', tagPriority: 'critical' }],
  })
}
