// The cart lives in the browser (localStorage). The server stores nothing and only
// validates it (POST /api/cart/validate/), so the prices kept here are just "the price
// the shopper last saw", used to detect price changes.
export interface CartItem {
  product: number
  quantity: number
  price: number // unit price (toman) the shopper last saw
}

export const CART_MAX_QUANTITY = 99
export const CART_MAX_PRODUCTS = 50
const STORAGE_KEY = 'novincolor:cart'

function clampQuantity(value: number, max = CART_MAX_QUANTITY): number {
  return Math.min(Math.max(1, Math.floor(value) || 1), max)
}

export function useCart() {
  const items = useState<CartItem[]>('cart:items', () => [])
  // false during SSR and hydration; true once localStorage has been read (see plugins/cart.client.ts).
  const ready = useState('cart:ready', () => false)

  const count = computed(() => items.value.reduce((sum, i) => sum + i.quantity, 0))
  // Bumped on every add; the header/mobile cart icons watch it to play a short "pulse".
  const addPulse = useState('cart:add-pulse', () => 0)

  function add(product: number, price: number, quantity = 1) {
    addPulse.value++
    const existing = items.value.find((i) => i.product === product)
    if (existing) {
      existing.quantity = clampQuantity(existing.quantity + quantity)
      existing.price = price
    } else {
      items.value.push({ product, price, quantity: clampQuantity(quantity) })
    }
  }

  function setQuantity(product: number, quantity: number, max = CART_MAX_QUANTITY) {
    const item = items.value.find((i) => i.product === product)
    if (item) item.quantity = clampQuantity(quantity, max)
  }

  function confirmPrice(product: number, price: number) {
    const item = items.value.find((i) => i.product === product)
    if (item) item.price = price
  }

  function remove(product: number) {
    items.value = items.value.filter((i) => i.product !== product)
  }

  function clear() {
    items.value = []
  }

  function quantityOf(product: number): number {
    return items.value.find((i) => i.product === product)?.quantity ?? 0
  }

  return { items, ready, count, addPulse, add, setQuantity, confirmPrice, remove, clear, quantityOf }
}

// Reads and sanitises what is in localStorage; anything malformed is dropped.
export function readStoredCart(): CartItem[] {
  try {
    const raw = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')
    if (!Array.isArray(raw)) return []
    const seen = new Set<number>()
    const out: CartItem[] = []
    for (const r of raw) {
      if (
        Number.isInteger(r?.product) && Number.isFinite(r?.price) && Number.isFinite(r?.quantity)
        && !seen.has(r.product) && out.length < CART_MAX_PRODUCTS
      ) {
        seen.add(r.product)
        out.push({ product: r.product, price: r.price, quantity: clampQuantity(r.quantity) })
      }
    }
    return out
  } catch {
    return []
  }
}

export function writeStoredCart(items: CartItem[]) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items))
  } catch {
    // storage blocked or full: the cart then only lives for this page session
  }
}

export const CART_STORAGE_KEY = STORAGE_KEY
