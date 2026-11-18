<script setup lang="ts">
import { Minus, Plus, ShoppingCart, Trash2 } from '@lucide/vue'
import { Button } from '@/components/ui/button'

const props = defineProps<{ productId: number; price: number }>()

const { add, quantityOf, ready, remove, setQuantity } = useCart()
const toast = useToast()
const mounted = ref(false)
const cartReady = computed(() => mounted.value && ready.value)
const quantity = computed(() => (cartReady.value ? quantityOf(props.productId) : 0))
const addButton = useTemplateRef<InstanceType<typeof Button>>('addButton')
const increaseButton = useTemplateRef<InstanceType<typeof Button>>('increaseButton')

onMounted(() => { mounted.value = true })

async function onAdd() {
  add(props.productId, props.price)
  toast.success('به سبد خرید اضافه شد.', { action: { label: 'مشاهده سبد', to: '/cart' } })
  await nextTick()
  increaseButton.value?.$el.focus()
}

async function onDecrease() {
  if (quantity.value > 1) {
    setQuantity(props.productId, quantity.value - 1)
    return
  }

  remove(props.productId)
  await nextTick()
  addButton.value?.$el.focus()
}
</script>

<template>
  <div class="min-h-11">
    <div v-if="quantity > 0" class="atc-swap flex h-11 w-full items-center rounded-xl border bg-background">
      <div class="flex h-full shrink-0 items-center border-e" role="group" aria-label="تعداد">
        <Button
          variant="ghost"
          size="icon-lg"
          class="cursor-pointer"
          :class="{ 'text-destructive hover:text-destructive': quantity === 1 }"
          :aria-label="quantity === 1 ? 'حذف از سبد خرید' : 'کاهش تعداد'"
          @click="onDecrease"
        >
          <Trash2 v-if="quantity === 1" aria-hidden="true" />
          <Minus v-else aria-hidden="true" />
        </Button>
        <span :key="quantity" class="atc-qty w-6 text-center text-sm font-semibold tabular-nums">{{ formatNumber(quantity) }}</span>
        <Button
          ref="increaseButton"
          variant="ghost"
          size="icon-lg"
          class="cursor-pointer"
          :disabled="quantity >= CART_MAX_QUANTITY"
          aria-label="افزایش تعداد"
          @click="setQuantity(productId, quantity + 1)"
        >
          <Plus aria-hidden="true" />
        </Button>
      </div>

      <div class="flex min-w-0 flex-1 flex-wrap items-center justify-center gap-x-2 px-2 text-xs leading-4">
        <span class="whitespace-nowrap text-muted-foreground" aria-hidden="true">در سبد شما</span>
        <NuxtLink
          to="/cart"
          class="inline-flex min-h-6 items-center rounded-sm font-medium whitespace-nowrap text-primary underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
        >
          مشاهده سبد خرید
        </NuxtLink>
      </div>
    </div>
    <Button
      v-else
      ref="addButton"
      class="atc-swap h-11 w-full cursor-pointer rounded-xl px-5 transition-transform active:scale-[0.97] has-[>svg]:px-5"
      size="lg"
      variant="accent"
      :disabled="!cartReady"
      @click="onAdd"
    >
      <ShoppingCart aria-hidden="true" />
      افزودن به سبد خرید
    </Button>

    <p class="sr-only" role="status">
      {{ quantity > 0 ? `${formatNumber(quantity)} عدد در سبد شما` : '' }}
    </p>
  </div>
</template>

<style scoped>
.atc-swap { animation: atc-in 0.25s ease both; }
.atc-qty { display: inline-block; animation: atc-qty 0.25s ease both; }
@keyframes atc-in { from { opacity: 0; transform: scale(0.96); } to { opacity: 1; transform: none; } }
@keyframes atc-qty { from { opacity: 0; transform: translateY(-0.4rem); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .atc-swap, .atc-qty { animation: none; } }
</style>
