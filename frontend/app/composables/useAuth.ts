export interface AuthUser {
  id: number
  phone: string
  first_name: string
  last_name: string
  email: string
  is_staff: boolean
}

export interface ApiError {
  message: string
  retryAfter?: number
}

function readCsrfCookie(): string {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)
  return match?.[1] ?? ''
}

// Turns a failed Django/DRF response into a message that can be shown to the user.
export function toApiError(error: any): ApiError {
  const data = error?.data
  const firstField = data && typeof data === 'object'
    ? Object.values(data).flat().find((value) => typeof value === 'string')
    : undefined
  return {
    message: data?.detail ?? (firstField as string | undefined) ?? 'خطایی رخ داد. دوباره تلاش کنید.',
    retryAfter: data?.retry_after,
  }
}

export function useAuth() {
  const user = useState<AuthUser | null>('auth:user', () => null)

  // Runs on the server during SSR: useRequestFetch forwards the browser's cookies to Django.
  async function fetchUser() {
    const requestFetch = useRequestFetch()
    try {
      user.value = await requestFetch<AuthUser>('/api/auth/me/')
    } catch {
      user.value = null
    }
  }

  // Client only: unsafe requests need the CSRF cookie and header.
  async function api<T>(url: string, options: Parameters<typeof $fetch>[1] = {}) {
    if (!readCsrfCookie()) {
      await $fetch('/api/auth/csrf/')
    }
    return $fetch<T>(url, {
      ...options,
      headers: { ...(options.headers as Record<string, string>), 'X-CSRFToken': readCsrfCookie() },
    })
  }

  const requestOtp = (phone: string) =>
    api<{ cooldown: number }>('/api/auth/otp/request/', { method: 'POST', body: { phone } })

  async function verifyOtp(phone: string, code: string) {
    const result = await api<{ user: AuthUser; created: boolean }>('/api/auth/otp/verify/', {
      method: 'POST',
      body: { phone, code },
    })
    user.value = result.user
    return result
  }

  async function updateProfile(fields: Partial<Pick<AuthUser, 'first_name' | 'last_name' | 'email'>>) {
    user.value = await api<AuthUser>('/api/auth/me/', { method: 'PATCH', body: fields })
  }

  async function logout() {
    await api('/api/auth/logout/', { method: 'POST' })
    user.value = null
  }

  return { user, fetchUser, requestOtp, verifyOtp, updateProfile, logout }
}
