// Loads the cart from localStorage after hydration (so the server-rendered HTML and the
// first client render match), then keeps storage and other tabs in sync.
export default defineNuxtPlugin(() => {
  const { items, ready } = useCart()

  onNuxtReady(() => {
    items.value = readStoredCart()
    ready.value = true

    watch(items, (value) => writeStoredCart(value), { deep: true })

    window.addEventListener('storage', (event) => {
      if (event.key === CART_STORAGE_KEY) items.value = readStoredCart()
    })
  })
})
