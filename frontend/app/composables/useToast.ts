// Global transient messages. Call `useToast().success('...')` anywhere; <AppToasts /> (mounted once in
// app.vue) renders them as a badge with a timer line, then fades them out.
export type ToastType = 'success' | 'error' | 'info' | 'warning'

export interface ToastAction {
  label: string
  to?: string // navigates (and closes the toast)
  onClick?: () => void
}

export interface ToastOptions {
  duration?: number // ms; 0 keeps the toast until it is dismissed
  action?: ToastAction
}

export interface ToastItem {
  id: number
  type: ToastType
  message: string
  duration: number
  action?: ToastAction
}

export const DEFAULT_TOAST_DURATION = 3000

export function useToast() {
  const toasts = useState<ToastItem[]>('app-toasts', () => [])
  const nextId = useState<number>('app-toasts-id', () => 0)

  // Returns the toast id (or 0 when nothing was added) so callers can dismiss it later.
  function show(message: string, type: ToastType = 'info', options: number | ToastOptions = {}): number {
    if (!message) return 0
    const opts = typeof options === 'number' ? { duration: options } : options
    // Same message already on screen: don't stack duplicates.
    const existing = toasts.value.find(t => t.message === message && t.type === type)
    if (existing) return existing.id
    const id = ++nextId.value
    toasts.value.push({ id, type, message, duration: opts.duration ?? DEFAULT_TOAST_DURATION, action: opts.action })
    return id
  }

  function dismiss(id: number) {
    toasts.value = toasts.value.filter(t => t.id !== id)
  }

  return {
    toasts,
    show,
    dismiss,
    success: (message: string, options?: number | ToastOptions) => show(message, 'success', options),
    error: (message: string, options?: number | ToastOptions) => show(message, 'error', options),
    info: (message: string, options?: number | ToastOptions) => show(message, 'info', options),
    warning: (message: string, options?: number | ToastOptions) => show(message, 'warning', options),
  }
}
