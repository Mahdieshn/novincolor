<script setup lang="ts">
import { Minus, Plus, ShoppingCart } from '@lucide/vue'
import { Button } from '@/components/ui/button'

const props = defineProps<{ productId: number; price: number }>()

const { add, quantityOf, ready } = useCart()
const quantity = ref(1)
const justAdded = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined

const inCart = computed(() => (ready.value ? quantityOf(props.productId) : 0))

function onAdd() {
  add(props.productId, props.price, quantity.value)
  justAdded.value = true
  clearTimeout(timer)
  timer = setTimeout(() => { justAdded.value = false }, 4000)
}

onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <div class="grid gap-3">
    <div class="flex items-center gap-3">
      <div class="flex items-center rounded-md border" role="group" aria-label="تعداد">
        <Button variant="ghost" size="icon" :disabled="quantity <= 1" aria-label="کاهش تعداد" @click="quantity--">
          <Minus />
        </Button>
        <span class="w-10 text-center tabular-nums" aria-live="polite">{{ formatNumber(quantity) }}</span>
        <Button
          variant="ghost"
          size="icon"
          :disabled="quantity >= CART_MAX_QUANTITY"
          aria-label="افزایش تعداد"
          @click="quantity++"
        >
          <Plus />
        </Button>
      </div>
      <Button class="flex-1" size="lg" variant="accent" @click="onAdd">
        <ShoppingCart />
        افزودن به سبد خرید
      </Button>
    </div>

    <p v-if="justAdded" class="text-sm text-green-700 dark:text-green-400" role="status">
      به سبد خرید اضافه شد.
      <NuxtLink to="/cart" class="underline">مشاهده سبد خرید</NuxtLink>
    </p>
    <p v-else-if="inCart > 0" class="text-sm text-muted-foreground">
      {{ formatNumber(inCart) }} عدد از این محصول در سبد شماست.
      <NuxtLink to="/cart" class="underline">مشاهده سبد</NuxtLink>
    </p>
  </div>
</template>
