// Light/dark theme. The `dark` class on <html> is set before the first paint by the inline script in
// app.vue (saved choice, else the system preference), so there is no flash. This only flips it.
export const THEME_STORAGE_KEY = 'theme'

// Runs inline in <head>: keep it tiny and self-contained.
export const THEME_INIT_SCRIPT = `try{var t=localStorage.getItem('${THEME_STORAGE_KEY}');var d=t?t==='dark':matchMedia('(prefers-color-scheme: dark)').matches;document.documentElement.classList.toggle('dark',d)}catch(e){}`

export function useTheme() {
  function toggle() {
    const root = document.documentElement
    const next = root.classList.contains('dark') ? 'light' : 'dark'
    root.classList.toggle('dark', next === 'dark')
    try {
      localStorage.setItem(THEME_STORAGE_KEY, next)
    } catch {
      // storage blocked: the choice then only lasts for this page session
    }
  }
  return { toggle }
}
