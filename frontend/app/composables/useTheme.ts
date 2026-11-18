// Light/dark theme. The `dark` class on <html> is set before the first paint by the inline script in
// app.vue (saved choice, else the system preference), so there is no flash. This only flips it.
export const THEME_STORAGE_KEY = 'theme'

// Runs inline in <head>: keep it tiny and self-contained.
export const THEME_INIT_SCRIPT = `try{var t=localStorage.getItem('${THEME_STORAGE_KEY}');var d=t?t==='dark':matchMedia('(prefers-color-scheme: dark)').matches;document.documentElement.classList.toggle('dark',d)}catch(e){}`

export function useTheme() {
  function apply(next: 'light' | 'dark') {
    document.documentElement.classList.toggle('dark', next === 'dark')
    try {
      localStorage.setItem(THEME_STORAGE_KEY, next)
    } catch {
      // storage blocked: the choice then only lasts for this page session
    }
  }

  // Pass the click event to get a circular reveal growing out of the button.
  function toggle(event?: MouseEvent) {
    const root = document.documentElement
    const next = root.classList.contains('dark') ? 'light' : 'dark'
    const doc = document as Document & { startViewTransition?: (cb: () => void) => { ready: Promise<void> } }
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches

    if (!doc.startViewTransition || reduce) {
      apply(next)
      return
    }

    const target = event?.currentTarget as HTMLElement | null
    const rect = target?.getBoundingClientRect()
    const x = rect ? rect.left + rect.width / 2 : innerWidth / 2
    const y = rect ? rect.top + rect.height / 2 : 0
    const radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y))

    const transition = doc.startViewTransition(() => apply(next))
    transition.ready
      .then(() => {
        root.animate(
          { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${radius}px at ${x}px ${y}px)`] },
          { duration: 550, easing: 'cubic-bezier(.4,0,.2,1)', pseudoElement: '::view-transition-new(root)' },
        )
      })
      .catch(() => {})
  }
  return { toggle }
}
