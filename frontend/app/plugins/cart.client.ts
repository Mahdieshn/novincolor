// Loads the cart from localStorage after hydration (so the server-rendered HTML and the
// first client render match), then keeps storage and other tabs in sync.
export default defineNuxtPlugin((nuxtApp) => {
  const { items, ready } = useCart()

  nuxtApp.hook('app:mounted', () => {
    items.value = readStoredCart()
    ready.value = true

    watch(items, (value) => writeStoredCart(value), { deep: true })

    window.addEventListener('storage', (event) => {
      if (event.key === CART_STORAGE_KEY) items.value = readStoredCart()
    })
  })
})
