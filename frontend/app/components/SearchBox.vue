<script setup lang="ts">
import { Search, X } from '@lucide/vue'
import { onClickOutside, useDebounceFn } from '@vueuse/core'
import { Input } from '@/components/ui/input'
import type { ProductListItem } from '~/types/api'

// Search field with live suggestions (products, categories, brands). Enter or the button opens /search?q=...
// `inline` renders the suggestions in the page flow instead of a floating panel (used inside the mobile sheet).
defineProps<{ inputClass?: string; buttonClass?: string; inline?: boolean }>()

interface Suggestions {
  products: ProductListItem[]
  categories: { name: string, slug: string }[]
  brands: { name: string, slug: string }[]
}
interface Row { key: string, to: string | { path: string, query: Record<string, string> }, label: string, hint?: string, product?: ProductListItem }

const uid = useId()
const route = useRoute()
const root = ref<HTMLElement>()
const query = ref(typeof route.query.q === 'string' ? route.query.q : '')
watch(() => route.query.q, (q) => { if (route.path === '/search') query.value = typeof q === 'string' ? q : '' })

const suggestions = ref<Suggestions | null>(null)
const open = ref(false)
const active = ref(-1)
let requestId = 0

const term = computed(() => query.value.trim())

const fetchSuggestions = useDebounceFn(async (q: string) => {
  const id = ++requestId
  try {
    const data = await $fetch<Suggestions>('/api/search/suggest/', { query: { q } })
    if (id === requestId) suggestions.value = data // a newer keystroke already superseded this answer otherwise
  }
  catch {
    if (id === requestId) suggestions.value = null
  }
}, 220)

watch(term, (q) => {
  active.value = -1
  if (q.length < 2) {
    requestId++
    suggestions.value = null
    return
  }
  fetchSuggestions(q)
})

const searchTarget = computed(() => ({ path: '/search', query: { q: term.value } }))

const rows = computed<Row[]>(() => {
  const s = suggestions.value
  if (!s || term.value.length < 2) return []
  return [
    ...s.products.map((p) => ({ key: `p${p.id}`, to: productPath(p.slug), label: p.name, product: p })),
    ...s.categories.map((c) => ({ key: `c${c.slug}`, to: categoryPath(c.slug), label: c.name, hint: 'دسته‌بندی' })),
    ...s.brands.map((b) => ({ key: `b${b.slug}`, to: { path: '/products', query: { brand: b.slug } }, label: b.name, hint: 'برند' })),
  ]
})
// The last option is always "all results for ...".
const count = computed(() => rows.value.length + 1)
const showPanel = computed(() => open.value && term.value.length >= 2 && suggestions.value !== null)

function clear() {
  query.value = ''
  suggestions.value = null
  close()
  root.value?.querySelector('input')?.focus()
}

function close() {
  open.value = false
  active.value = -1
}

function go(to: Row['to']) {
  close()
  return navigateTo(to)
}

function submit() {
  if (!term.value) return
  const row = rows.value[active.value]
  return go(row ? row.to : searchTarget.value)
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') return close()
  if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return
  if (!showPanel.value) {
    open.value = true
    return
  }
  event.preventDefault()
  const step = event.key === 'ArrowDown' ? 1 : -1
  active.value = (active.value + 1 + step + count.value + 1) % (count.value + 1) - 1 // -1 = nothing highlighted
}

function onFocusOut(event: FocusEvent) {
  if (!root.value?.contains(event.relatedTarget as Node | null)) close()
}

onClickOutside(root, close)
watch(() => route.fullPath, close)
</script>

<template>
  <div ref="root" class="relative" @focusout="onFocusOut">
    <div class="flex items-center gap-2">
      <slot name="leading" />
      <form role="search" class="relative min-w-0 flex-1" @submit.prevent="submit">
        <Input
          v-model="query"
          type="search"
          role="combobox"
          autocomplete="off"
          enterkeyhint="search"
          placeholder="جستجوی محصول..."
          aria-label="جستجو"
          aria-autocomplete="list"
          :aria-expanded="showPanel"
          :aria-controls="`${uid}-list`"
          :aria-activedescendant="active >= 0 ? `${uid}-opt-${active}` : undefined"
          :class="[inputClass, 'pe-10 [&::-webkit-search-cancel-button]:appearance-none']"
          @focus="open = true"
          @input="open = true"
          @keydown="onKeydown"
        />
        <button type="submit" :class="buttonClass" aria-label="جستجو">
          <Search class="size-5" />
        </button>
        <!-- Our own clear button (the browser's native one is hidden above): same look in every browser. -->
        <button
          v-if="query"
          type="button"
          class="absolute inset-y-0 end-0 flex w-10 items-center justify-center opacity-60 hover:opacity-100"
          aria-label="پاک کردن"
          @click="clear"
        >
          <X class="size-4" />
        </button>
      </form>
    </div>

    <Transition name="pop">
    <ul
      v-if="showPanel"
      :id="`${uid}-list`"
      role="listbox"
      aria-label="پیشنهادهای جستجو"
      class="z-50 overflow-y-auto overscroll-contain rounded-xl border bg-popover text-start text-popover-foreground shadow-lg"
      :class="inline ? 'mt-3 max-h-[calc(100dvh-10rem)]' : 'absolute inset-x-0 top-full mt-2 max-h-[70dvh]'"
    >
      <li
        v-for="(row, i) in rows"
        :id="`${uid}-opt-${i}`"
        :key="row.key"
        role="option"
        :aria-selected="active === i"
      >
        <NuxtLink
          :to="row.to"
          tabindex="-1"
          class="flex items-center gap-3 px-3 py-2 text-sm hover:bg-accent"
          :class="{ 'bg-accent': active === i }"
          @click.prevent="go(row.to)"
          @mousemove="active = i"
        >
          <template v-if="row.product">
            <img
              v-if="row.product.image"
              :src="row.product.image.url"
              alt=""
              width="40"
              height="40"
              loading="lazy"
              class="size-10 shrink-0 rounded-md bg-white object-contain"
            >
            <span v-else class="size-10 shrink-0 rounded-md bg-muted" />
            <span class="min-w-0 flex-1">
              <span class="block truncate font-medium">{{ row.label }}</span>
              <span class="block text-xs text-muted-foreground">
                {{ row.product.in_stock ? formatToman(row.product.final_price) : 'ناموجود' }}
              </span>
            </span>
          </template>
          <template v-else>
            <Search class="size-4 shrink-0 text-muted-foreground" />
            <span class="min-w-0 flex-1 truncate">{{ row.label }}</span>
            <span class="shrink-0 rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">{{ row.hint }}</span>
          </template>
        </NuxtLink>
      </li>

      <li v-if="!rows.length" class="px-3 py-3 text-sm text-muted-foreground" role="presentation">
        محصولی با این عبارت پیدا نشد.
      </li>

      <li :id="`${uid}-opt-${rows.length}`" role="option" :aria-selected="active === rows.length" class="border-t">
        <NuxtLink
          :to="searchTarget"
          tabindex="-1"
          class="block px-3 py-2.5 text-center text-sm font-medium text-primary hover:bg-accent"
          :class="{ 'bg-accent': active === rows.length }"
          @click.prevent="go(searchTarget)"
          @mousemove="active = rows.length"
        >
          نمایش همه نتایج «{{ term }}»
        </NuxtLink>
      </li>
    </ul>
    </Transition>
  </div>
</template>
