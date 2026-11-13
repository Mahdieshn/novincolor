export function readCsrfCookie(): string {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)
  return match?.[1] ?? ''
}

// Client only: unsafe requests (POST/PATCH/DELETE) need the CSRF cookie and header,
// even for anonymous visitors. Fetches the cookie first if it is missing.
export function useApi() {
  async function api<T>(url: string, options: Parameters<typeof $fetch>[1] = {}) {
    if (!readCsrfCookie()) {
      await $fetch('/api/auth/csrf/')
    }
    return $fetch<T>(url, {
      ...options,
      headers: { ...(options.headers as Record<string, string>), 'X-CSRFToken': readCsrfCookie() },
    })
  }
  return { api }
}
