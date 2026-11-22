<script setup lang="ts">
import { ImageOff, ShoppingCart } from '@lucide/vue'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import type { ProductListItem } from '~/types/api'

const props = defineProps<{ product: ProductListItem }>()

const { items, ready, add, quantityOf } = useCart()
const toast = useToast()
const quantity = computed(() => ready.value ? quantityOf(props.product.id) : 0)
const cartLimit = computed(() => {
  if (!ready.value) return undefined
  if (quantity.value >= CART_MAX_QUANTITY) return 'حداکثر تعداد این محصول در سبد است.'
  if (!quantity.value && items.value.length >= CART_MAX_PRODUCTS) return 'سبد خرید به حداکثر تعداد محصولات رسیده است.'
  return undefined
})

function addProduct() {
  if (!props.product.in_stock || !ready.value || cartLimit.value) return
  add(props.product.id, props.product.final_price)
  toast.success('به سبد خرید اضافه شد.', { action: { label: 'مشاهده سبد', to: '/cart' } })
}

const discountPercent = computed(() =>
  props.product.in_stock && props.product.sale_price !== null && props.product.price > 0
    ? Math.round((1 - props.product.final_price / props.product.price) * 100)
    : 0,
)
</script>

<template>
  <article class="group relative isolate flex h-full flex-col overflow-hidden rounded-xl border bg-card shadow-xs transition-[translate,border-color,box-shadow] duration-150 ease-out hover:border-primary/40 hover:shadow-sm motion-safe:hover:-translate-y-0.5 motion-reduce:transition-none">
    <div class="relative aspect-square overflow-hidden border-b bg-white">
      <img
        v-if="product.image"
        :src="product.image.url"
        :alt="product.image.alt || product.name"
        width="400"
        height="400"
        loading="lazy"
        class="block size-full object-contain"
        :class="{ 'opacity-60 grayscale': !product.in_stock }"
      >
      <div v-else class="flex size-full flex-col items-center justify-center gap-1.5 text-xs text-brand-deep/75">
        <ImageOff class="size-5" aria-hidden="true" />
        <span>بدون تصویر</span>
      </div>
      <Badge v-if="!product.in_stock" variant="secondary" class="absolute start-2 top-2">
        ناموجود
      </Badge>
      <span
        v-else-if="discountPercent > 0"
        class="absolute start-2 top-2 rounded-full bg-brand-orange px-2 py-0.5 text-xs font-bold text-brand-deep shadow-sm"
      >
        {{ formatNumber(discountPercent) }}٪
      </span>
    </div>
    <div class="flex flex-1 flex-col gap-1 p-2.5 sm:p-3">
      <p v-if="product.brand" class="min-h-4 truncate text-[11px] font-medium text-muted-foreground" :title="product.brand.name">{{ product.brand.name }}</p>
      <h3 class="text-sm leading-5 font-bold">
        <NuxtLink
          :to="productPath(product.slug)"
          class="block group-hover:text-primary focus-visible:text-primary focus-visible:outline-none after:absolute after:inset-0 after:z-10 after:rounded-xl focus-visible:after:outline-2 focus-visible:after:-outline-offset-2"
          :title="product.name"
        >
          <span class="line-clamp-2 wrap-anywhere">{{ product.name }}</span>
        </NuxtLink>
      </h3>
      <div
        v-if="product.in_stock"
        class="mt-auto grid grid-cols-[minmax(0,1fr)_auto] items-center gap-2 pt-2"
      >
        <Price
          hide-discount
          :price="product.price"
          :sale-price="product.sale_price"
          :final-price="product.final_price"
          variant="catalog"
          class="leading-5"
        />
        <Button
          type="button"
          size="icon-lg"
          :variant="quantity ? 'default' : 'outline'"
          class="relative z-20 size-11 cursor-pointer rounded-lg motion-safe:active:scale-95 motion-reduce:transition-none disabled:pointer-events-auto disabled:cursor-not-allowed aria-disabled:cursor-not-allowed aria-disabled:opacity-55"
          :class="{
            'border-primary/55 bg-transparent text-primary shadow-none hover:border-primary hover:bg-primary/10 hover:text-primary dark:border-primary/55 dark:bg-transparent dark:hover:bg-primary/15': !quantity,
          }"
          :disabled="!ready"
          :aria-disabled="cartLimit ? true : undefined"
          :aria-label="`افزودن به سبد خرید، ${product.name}`"
          :aria-description="cartLimit ?? (quantity ? `${formatNumber(quantity)} عدد در سبد شما` : undefined)"
          :title="cartLimit ?? 'افزودن به سبد خرید'"
          @click="addProduct"
        >
          <ShoppingCart class="size-5" aria-hidden="true" />
          <span
            v-if="quantity"
            class="absolute -end-1 -top-1 grid min-h-4 min-w-4 place-items-center rounded-full bg-background px-0.5 text-[10px] leading-none font-bold text-primary tabular-nums ring-1 ring-primary/25"
            aria-hidden="true"
          >
            {{ formatNumber(quantity) }}
          </span>
        </Button>
      </div>
    </div>
  </article>
</template>
