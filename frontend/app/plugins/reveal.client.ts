// v-reveal: fades an element up when it first scrolls into view. Anything already on screen at
// load (or users who prefer reduced motion) is left alone, so nothing flashes or stays hidden.
export default defineNuxtPlugin((nuxtApp) => {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const observer = reduced || !('IntersectionObserver' in window)
    ? null
    : new IntersectionObserver((entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue
          const el = entry.target as HTMLElement
          observer!.unobserve(el)
          el.dataset.reveal = 'shown'
          setTimeout(() => delete el.dataset.reveal, 700)
        }
      }, { rootMargin: '0px 0px -8% 0px' })

  nuxtApp.vueApp.directive('reveal', {
    mounted(el: HTMLElement) {
      if (!observer || el.getBoundingClientRect().top < window.innerHeight) return
      el.dataset.reveal = 'hidden'
      observer.observe(el)
    },
    unmounted(el: HTMLElement) { observer?.unobserve(el) },
  })
})
