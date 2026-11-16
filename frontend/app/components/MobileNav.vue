<script setup lang="ts">
import { Grid2x2, House, Phone, Search, ShoppingCart, User } from '@lucide/vue'
import { Input } from '@/components/ui/input'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'

// App-style tab bar fixed to the bottom of the screen on phones and tablets (below lg).
// From lg up the desktop menu in SiteHeader takes over.
const route = useRoute()
const { user } = useAuth()
const { count: cartCount, ready: cartReady } = useCart()
const { data: categories } = await useCategories()
const { data: brands } = await useBrands()

const menuOpen = ref(false)
const hidden = ref(false)
let lastScrollY = 0
let scrollPending = false

function updateVisibility() {
  const nextScrollY = window.scrollY
  const distance = nextScrollY - lastScrollY
  // Keep navigation available when the customer reaches the end of a product/list page.
  // A small tolerance absorbs sub-pixel layout changes and mobile browser chrome resizing.
  const nearBottom = window.innerHeight + nextScrollY >= document.documentElement.scrollHeight - 32

  // Ignore tiny changes (including mobile-browser chrome resizing). At the top, navigation stays available.
  if (nextScrollY < 24 || nearBottom) hidden.value = false
  else if (distance > 8) hidden.value = true
  else if (distance < -8) hidden.value = false

  lastScrollY = nextScrollY
  scrollPending = false
}

function onScroll() {
  if (scrollPending) return
  scrollPending = true
  window.requestAnimationFrame(updateVisibility)
}

onMounted(() => {
  lastScrollY = window.scrollY
  window.addEventListener('scroll', onScroll, { passive: true })
})

onBeforeUnmount(() => window.removeEventListener('scroll', onScroll))

// Shared with the header's search button.
const searchOpen = useState('search:open', () => false)
const query = ref('')
watch(() => route.fullPath, () => {
  menuOpen.value = false
  searchOpen.value = false
  hidden.value = false
  lastScrollY = 0
})

const searchForm = ref<HTMLFormElement>()
// preventScroll: focusing mid slide-in animation would otherwise scroll the page sideways.
function focusSearch() {
  searchForm.value?.querySelector('input')?.focus({ preventScroll: true })
}

function submitSearch() {
  const q = query.value.trim()
  if (!q) return
  return navigateTo({ path: '/search', query: { q } })
}

const isHome = computed(() => route.path === '/')
const isCart = computed(() => route.path === '/cart' || route.path === '/checkout')
const isAccount = computed(() => route.path.startsWith('/account') || route.path === '/login')
const isContact = computed(() => route.path === '/contact-us')
const isCatalog = computed(() => menuOpen.value || route.path.startsWith('/products') || route.path.startsWith('/product-category'))

const tabBase = 'relative flex min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-full py-1.5 text-[0.65rem] font-medium transition-colors'
const tabClass = (active: boolean) => [
  tabBase,
  active ? 'bg-primary/10 text-primary dark:bg-white/15 dark:text-brand-orange' : 'text-foreground/70 hover:text-foreground',
]
</script>

<template>
  <!-- Floating "liquid glass" pill: translucent, blurred, with a soft shadow and a barely-there edge
       (no solid white border: it glows against the dark footer). Visual order
       (DOM order = right to left in RTL): home on the right, then categories, cart (centre), contact, account on the left. -->
  <nav
    class="fixed inset-x-6 bottom-[calc(0.5rem+env(safe-area-inset-bottom))] z-40 mx-auto max-w-xs rounded-full bg-white/55 p-1 shadow-[0_8px_32px_rgb(0_0_0/0.18)] ring-1 ring-black/5 backdrop-blur-2xl backdrop-saturate-150 transition-all duration-300 ease-out will-change-transform dark:bg-white/10 dark:shadow-[0_8px_32px_rgb(0_0_0/0.5)] dark:ring-white/5 motion-reduce:transition-none lg:hidden"
    :class="hidden && 'pointer-events-none translate-y-[calc(100%+1rem)] opacity-0'"
    aria-label="ناوبری اصلی"
    :aria-hidden="hidden"
    :inert="hidden || undefined"
  >
    <div class="flex h-11 items-stretch gap-0.5">
      <NuxtLink to="/" :class="tabClass(isHome)" :aria-current="isHome ? 'page' : undefined">
        <House class="size-5" />
        <span class="sr-only">خانه</span>
      </NuxtLink>

      <button type="button" :class="tabClass(isCatalog)" :aria-expanded="menuOpen" @click="menuOpen = true">
        <Grid2x2 class="size-5" />
        <span class="sr-only">دسته‌بندی‌ها</span>
      </button>

      <NuxtLink to="/cart" :class="tabClass(isCart)" :aria-current="isCart ? 'page' : undefined">
        <span class="relative flex">
          <ShoppingCart class="size-5" />
          <span
            v-if="cartReady && cartCount > 0"
            class="absolute -end-2 -top-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-brand-orange px-1 text-[0.6rem] font-bold leading-none text-brand-deep"
          >
            {{ formatNumber(cartCount) }}
          </span>
        </span>
        <span class="sr-only">سبد خرید</span>
      </NuxtLink>

      <NuxtLink to="/contact-us" :class="tabClass(isContact)" :aria-current="isContact ? 'page' : undefined">
        <Phone class="size-5" />
        <span class="sr-only">تماس با ما</span>
      </NuxtLink>

      <NuxtLink :to="user ? '/account' : '/login'" :class="tabClass(isAccount)" :aria-current="isAccount ? 'page' : undefined">
        <User class="size-5" />
        <span class="sr-only">{{ user ? 'حساب من' : 'ورود' }}</span>
      </NuxtLink>
    </div>
  </nav>

  <Sheet v-model:open="searchOpen">
    <SheetContent side="bottom" class="rounded-t-2xl pb-[calc(env(safe-area-inset-bottom)+1rem)]" @open-auto-focus.prevent="focusSearch">
      <SheetHeader>
        <SheetTitle class="pe-8 font-display text-xl font-bold text-primary">جستجو</SheetTitle>
        <SheetDescription class="sr-only">جستجوی محصولات</SheetDescription>
      </SheetHeader>
      <form ref="searchForm" class="relative px-4" role="search" @submit.prevent="submitSearch">
        <Input v-model="query" type="search" enterkeyhint="search" placeholder="جستجوی محصول..." aria-label="جستجو" class="h-12 rounded-full ps-12 text-base" />
        <button type="submit" class="absolute inset-y-0 start-4 flex w-12 items-center justify-center text-muted-foreground hover:text-primary" aria-label="جستجو">
          <Search class="size-5" />
        </button>
      </form>
    </SheetContent>
  </Sheet>

  <Sheet v-model:open="menuOpen">
    <SheetContent side="bottom" class="max-h-[85dvh] overflow-y-auto rounded-t-2xl pb-[env(safe-area-inset-bottom)]">
      <SheetHeader>
        <SheetTitle class="pe-8 font-display text-xl font-bold text-primary">دسته‌بندی‌ها</SheetTitle>
        <SheetDescription class="sr-only">دسته‌بندی‌ها، برندها و صفحات فروشگاه</SheetDescription>
      </SheetHeader>
      <div class="grid gap-1 px-4 pb-6">
        <NuxtLink to="/products" class="rounded-md px-3 py-3 text-sm font-bold hover:bg-accent">همه محصولات</NuxtLink>
        <NuxtLink
          v-for="category in categories"
          :key="category.id"
          :to="categoryPath(category.slug)"
          class="rounded-md px-3 py-3 text-sm hover:bg-accent"
        >
          {{ category.name }}
        </NuxtLink>

        <template v-if="brands?.length">
          <p class="mt-4 px-3 text-xs font-bold text-muted-foreground">برندها</p>
          <div class="grid grid-cols-2 gap-1">
            <NuxtLink
              v-for="brand in brands"
              :key="brand.id"
              :to="{ path: '/products', query: { brand: brand.slug } }"
              class="rounded-md px-3 py-3 text-sm hover:bg-accent"
            >
              {{ brand.name }}
            </NuxtLink>
          </div>
        </template>

        <div class="mt-4 grid grid-cols-3 gap-2 border-t pt-4 text-center text-sm">
          <NuxtLink to="/blog" class="rounded-md border px-2 py-2.5 hover:bg-accent">وبلاگ</NuxtLink>
          <NuxtLink to="/about-us" class="rounded-md border px-2 py-2.5 hover:bg-accent">درباره ما</NuxtLink>
          <NuxtLink to="/contact-us" class="rounded-md border px-2 py-2.5 hover:bg-accent">تماس با ما</NuxtLink>
        </div>
      </div>
    </SheetContent>
  </Sheet>
</template>
