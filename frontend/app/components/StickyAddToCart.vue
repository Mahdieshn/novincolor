<script setup lang="ts">
import { ShoppingCart } from '@lucide/vue'
import { useIntersectionObserver } from '@vueuse/core'

// Phone only: a floating «افزودن به سبد» pill above the tab bar so the shopper never has to hunt for the add
// button. Shown only while the page's own purchase card (`[data-purchase-card]`) is off screen. On desktop the
// purchase card itself is sticky instead (see the product page), so there is nothing to render here.
const props = defineProps<{ productId: number; price: number }>()

const { add, quantityOf, ready } = useCart()
const toast = useToast()
// Shared with MobileNav: the pill follows the tab bar when it slides away on scroll.
const navHidden = useState('mobile-nav:hidden', () => false)

const mounted = ref(false)
const cardInView = ref(true) // assume visible until the observer says otherwise, so the pill never flashes in
const cartReady = computed(() => mounted.value && ready.value)
// Once the product is in the cart the pill's job is done: it goes away (the tab bar's cart icon takes over).
const inCart = computed(() => cartReady.value && quantityOf(props.productId) > 0)
const show = computed(() => mounted.value && !cardInView.value && !inCart.value)

onMounted(() => {
  mounted.value = true
  const card = document.querySelector('[data-purchase-card]')
  if (!card) return
  // The bottom ~8rem of the screen is covered by the tab bar and this pill, so a card peeking in there doesn't count as seen.
  useIntersectionObserver(card, (entries) => {
    const last = entries[entries.length - 1]
    if (last) cardInView.value = last.isIntersecting
  }, { rootMargin: '0px 0px -128px 0px' })
})

function onAdd() {
  add(props.productId, props.price)
  toast.success('به سبد خرید اضافه شد.', { action: { label: 'مشاهده سبد', to: '/cart' } })
}
</script>

<template>
  <!-- The wrapper moves in lockstep with MobileNav: same transform distance, duration and easing (see the nav's
       `translate-y-[calc(100%+1rem)]`: its height is 3.25rem, so it slides 4.25rem). Animating `bottom` instead
       would run on a different path and feel like a jump. The inner element only fades in/out. -->
  <div
    class="pointer-events-none fixed inset-x-6 bottom-[calc(4.75rem+env(safe-area-inset-bottom))] z-30 mx-auto max-w-xs transition-transform duration-300 ease-out will-change-transform motion-reduce:transition-none lg:hidden"
    :class="navHidden && 'translate-y-[4.25rem]'"
  >
    <Transition name="sticky-pill">
      <div v-if="show" class="pointer-events-auto">
        <button
          type="button"
          class="flex h-12 w-full cursor-pointer items-center justify-between gap-3 rounded-full bg-brand-orange px-5 text-sm font-bold text-brand-deep shadow-[0_8px_24px_rgb(0_0_0/0.25)] transition-transform active:scale-[0.97] disabled:opacity-60"
          :disabled="!cartReady"
          @click="onAdd"
        >
          <span class="flex items-center gap-2">
            <ShoppingCart aria-hidden="true" class="size-5" />
            افزودن به سبد
          </span>
          <span class="tabular-nums">{{ formatToman(price) }}</span>
        </button>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.sticky-pill-enter-active, .sticky-pill-leave-active { transition: opacity .25s ease, transform .25s ease; }
.sticky-pill-enter-from, .sticky-pill-leave-to { opacity: 0; transform: translateY(.75rem); }
@media (prefers-reduced-motion: reduce) {
  .sticky-pill-enter-active, .sticky-pill-leave-active { transition: none; }
}
</style>
