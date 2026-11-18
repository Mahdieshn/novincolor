// Global transient messages. Call `useToast().success('...')` anywhere; <AppToasts /> (mounted once in
// app.vue) renders them as a badge with a timer line, then fades them out.
export type ToastType = 'success' | 'error' | 'info' | 'warning'

export interface ToastItem {
  id: number
  type: ToastType
  message: string
  duration: number
}

export const DEFAULT_TOAST_DURATION = 3000

export function useToast() {
  const toasts = useState<ToastItem[]>('app-toasts', () => [])
  const nextId = useState<number>('app-toasts-id', () => 0)

  function show(message: string, type: ToastType = 'info', duration = DEFAULT_TOAST_DURATION) {
    if (!message) return
    // Same message already on screen: don't stack duplicates.
    if (toasts.value.some(t => t.message === message && t.type === type)) return
    toasts.value.push({ id: ++nextId.value, type, message, duration })
  }

  function dismiss(id: number) {
    toasts.value = toasts.value.filter(t => t.id !== id)
  }

  return {
    toasts,
    show,
    dismiss,
    success: (message: string, duration?: number) => show(message, 'success', duration),
    error: (message: string, duration?: number) => show(message, 'error', duration),
    info: (message: string, duration?: number) => show(message, 'info', duration),
    warning: (message: string, duration?: number) => show(message, 'warning', duration),
  }
}
