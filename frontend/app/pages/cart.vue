<script setup lang="ts">
import { Minus, Plus, Trash2 } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import type { CartLine } from '~/types/api'

useSeoMeta({ title: 'سبد خرید', robots: 'noindex' })

const { items, ready, setQuantity, confirmPrice, remove } = useCart()
const { result, errorMessage, notices, lines, blocked, priceChanged, validate } = useCartValidation()

function maxFor(line: CartLine | undefined) {
  return line && line.max_quantity > 0 ? Math.min(line.max_quantity, CART_MAX_QUANTITY) : CART_MAX_QUANTITY
}
</script>

<template>
  <div>
    <h1 class="mb-6 text-2xl font-bold">سبد خرید</h1>

    <div v-if="!ready" class="grid gap-3">
      <Skeleton v-for="n in 3" :key="n" class="h-28 rounded-xl" />
    </div>

    <div v-else-if="items.length === 0" class="rounded-xl border p-10 text-center">
      <p class="font-medium">سبد خرید شما خالی است.</p>
      <Button as-child class="mt-4"><NuxtLink to="/">ادامه خرید</NuxtLink></Button>
    </div>

    <div v-else class="grid gap-6 lg:grid-cols-[1fr_20rem]">
      <section>
        <div v-if="errorMessage" class="mb-4 rounded-xl border border-destructive/40 p-4" role="alert">
          <p class="text-destructive">{{ errorMessage }}</p>
          <Button class="mt-2" variant="outline" size="sm" @click="validate()">تلاش دوباره</Button>
        </div>

        <ul v-if="notices.length" class="mb-4 grid gap-1 rounded-xl border bg-muted/40 p-4 text-sm" role="status">
          <li v-for="(notice, i) in notices" :key="i">{{ notice }}</li>
        </ul>

        <ul class="grid gap-3">
          <li v-for="{ item, line } in lines" :key="item.product" class="rounded-xl border p-3">
            <Skeleton v-if="!line" class="h-24" />
            <template v-else>
              <div class="flex gap-3">
                <div class="size-20 shrink-0 overflow-hidden rounded-lg bg-muted">
                  <img
                    v-if="line.image"
                    :src="line.image.url"
                    :alt="line.image.alt || line.name || ''"
                    width="80"
                    height="80"
                    loading="lazy"
                    class="size-full object-cover"
                  >
                </div>

                <div class="flex min-w-0 flex-1 flex-col gap-2">
                  <NuxtLink
                    v-if="line.slug"
                    :to="productPath(line.slug)"
                    class="line-clamp-2 text-sm font-medium leading-6 hover:underline"
                  >
                    {{ line.name }}
                  </NuxtLink>
                  <p v-else class="text-sm text-muted-foreground">محصول حذف‌شده</p>

                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <div v-if="line.unit_price !== null && line.max_quantity > 0" class="flex items-center rounded-md border" role="group" aria-label="تعداد">
                      <Button
                        variant="ghost" size="icon-sm" aria-label="کاهش تعداد"
                        :disabled="item.quantity <= 1"
                        @click="setQuantity(item.product, item.quantity - 1, maxFor(line))"
                      >
                        <Minus />
                      </Button>
                      <span class="w-8 text-center text-sm tabular-nums">{{ formatNumber(item.quantity) }}</span>
                      <Button
                        variant="ghost" size="icon-sm" aria-label="افزایش تعداد"
                        :disabled="item.quantity >= maxFor(line)"
                        @click="setQuantity(item.product, item.quantity + 1, maxFor(line))"
                      >
                        <Plus />
                      </Button>
                    </div>

                    <div v-if="line.unit_price !== null" class="text-end">
                      <p class="text-xs text-muted-foreground">قیمت واحد: {{ formatToman(line.unit_price) }}</p>
                      <p v-if="line.line_total !== null" class="font-bold">{{ formatToman(line.line_total) }}</p>
                    </div>

                    <Button variant="ghost" size="icon-sm" :aria-label="`حذف ${line.name ?? 'محصول'} از سبد`" @click="remove(item.product)">
                      <Trash2 />
                    </Button>
                  </div>
                </div>
              </div>

              <ul v-if="line.problems.length" class="mt-3 grid gap-1 text-sm" role="alert">
                <li v-for="problem in line.problems" :key="problem.code" class="text-destructive">
                  {{ problem.message }}
                  <Button
                    v-if="problem.code === 'price_changed' && line.unit_price !== null"
                    variant="link" size="sm" class="h-auto p-0"
                    @click="confirmPrice(item.product, line.unit_price)"
                  >
                    تأیید قیمت جدید
                  </Button>
                </li>
              </ul>
            </template>
          </li>
        </ul>
      </section>

      <aside>
        <div class="rounded-xl lg:sticky lg:top-24 border p-4">
          <h2 class="mb-3 font-bold">خلاصه سفارش</h2>
          <div class="flex items-center justify-between text-sm">
            <span class="text-muted-foreground">جمع کل</span>
            <Skeleton v-if="!result" class="h-5 w-24" />
            <span v-else class="font-bold">{{ formatToman(result.subtotal) }}</span>
          </div>
          <p v-if="priceChanged" class="mt-3 text-sm text-destructive">
            قیمت برخی کالاها تغییر کرده است؛ قبل از ادامه، قیمت جدید را تأیید کنید.
          </p>
          <p v-else-if="blocked && result" class="mt-3 text-sm text-destructive">
            ابتدا مشکلات سبد را برطرف کنید.
          </p>
          <Button v-if="blocked || priceChanged" class="mt-4 w-full" size="lg" disabled>ادامه و ثبت سفارش</Button>
          <Button v-else as-child class="mt-4 w-full" size="lg">
            <NuxtLink to="/checkout">ادامه و ثبت سفارش</NuxtLink>
          </Button>
        </div>
      </aside>
    </div>
  </div>
</template>
