import type { CartLine, CartValidation } from '~/types/api'

export function lineHas(line: CartLine | undefined, code: CartLine['problems'][number]['code']): boolean {
  return !!line?.problems.some((p) => p.code === code)
}

// Validates the client cart against the server (real prices, stock, problems per line).
// The server never changes quantities itself; the UI decides. Must be called in a component's setup.
export function useCartValidation() {
  const { items, ready, setQuantity } = useCart()
  const { api } = useApi()

  const result = ref<CartValidation | null>(null)
  const loading = ref(false)
  const errorMessage = ref('')
  const notices = ref<string[]>([])

  const lines = computed(() => {
    const byProduct = new Map<number, CartLine>(result.value?.items.map((l) => [l.product, l]))
    return items.value.map((item) => ({ item, line: byProduct.get(item.product) }))
  })

  // Checkout must be blocked while any line is unavailable, out of stock or over stock.
  const blocked = computed(() =>
    !result.value
    || lines.value.some(({ line }) =>
      !line || lineHas(line, 'unavailable') || lineHas(line, 'out_of_stock') || lineHas(line, 'insufficient_stock')),
  )
  const priceChanged = computed(() => lines.value.some(({ line }) => lineHas(line, 'price_changed')))

  let seq = 0
  async function validate() {
    if (!items.value.length) {
      result.value = null
      return
    }
    const id = ++seq
    loading.value = true
    errorMessage.value = ''
    try {
      const res = await api<CartValidation>('/api/cart/validate/', {
        method: 'POST',
        body: { items: items.value.map(({ product, quantity, price }) => ({ product, quantity, price })) },
      })
      if (id !== seq) return
      result.value = res
      // Over stock: lower to what is available and tell the shopper.
      for (const line of res.items) {
        if (lineHas(line, 'insufficient_stock') && line.max_quantity > 0) {
          setQuantity(line.product, line.max_quantity)
          notices.value.push(`تعداد «${line.name}» به ${formatNumber(line.max_quantity)} (حداکثر موجودی) کاهش یافت.`)
        }
      }
    } catch (e) {
      if (id === seq) errorMessage.value = toApiError(e).message
    } finally {
      if (id === seq) loading.value = false
    }
  }

  // Validate when the page opens and (debounced) whenever the cart changes.
  let timer: ReturnType<typeof setTimeout> | undefined
  watch(ready, (value) => { if (value) validate() }, { immediate: true })
  watch(items, () => {
    if (!ready.value) return
    clearTimeout(timer)
    timer = setTimeout(validate, 300)
  }, { deep: true })
  onBeforeUnmount(() => clearTimeout(timer))

  return { result, loading, errorMessage, notices, lines, blocked, priceChanged, validate }
}
