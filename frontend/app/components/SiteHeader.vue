<script setup lang="ts">
import { ChevronDown, Menu, Moon, Search, ShoppingCart, Sun, User } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'

const { user } = useAuth()
const { toggle: toggleTheme } = useTheme()
const { count: cartCount, ready: cartReady } = useCart()
const { data: categories } = await useCategories()
const { data: brands } = await useBrands()

const linkClass = 'whitespace-nowrap rounded-full px-4 py-1.5 text-sm text-brand-sand hover:bg-white/10 hover:text-brand-ivory'
const panelClass = 'invisible absolute start-0 top-full z-50 pt-2 opacity-0 transition group-focus-within:visible group-focus-within:opacity-100 group-hover:visible group-hover:opacity-100'

const route = useRoute()
const search = ref(typeof route.query.q === 'string' ? route.query.q : '')
const menuOpen = ref(false)

function submitSearch() {
  const q = search.value.trim()
  if (!q) return
  menuOpen.value = false
  return navigateTo({ path: '/search', query: { q } })
}

watch(() => route.fullPath, () => {
  menuOpen.value = false
})
</script>

<template>
  <header class="sticky top-0 z-40 bg-brand-maroon text-brand-ivory shadow-lg shadow-brand-deep/20">
    <div class="mx-auto flex h-16 w-full max-w-7xl items-center gap-2 px-4 sm:gap-4">
      <Sheet v-model:open="menuOpen">
        <SheetTrigger as-child>
          <Button
            variant="ghost"
            size="icon"
            class="shrink-0 hover:bg-white/10 hover:text-brand-ivory lg:hidden"
            aria-label="باز کردن منو"
          >
            <Menu />
          </Button>
        </SheetTrigger>
        <SheetContent side="right" class="w-72">
          <SheetHeader>
            <SheetTitle class="font-display text-xl font-bold text-primary">دسته‌بندی‌ها</SheetTitle>
          </SheetHeader>
          <nav class="flex flex-col gap-1 px-4">
            <NuxtLink to="/products" class="rounded-md px-3 py-2 text-sm font-medium hover:bg-accent">
              همه محصولات
            </NuxtLink>
            <NuxtLink
              v-for="category in categories"
              :key="category.id"
              :to="categoryPath(category.slug)"
              class="rounded-md px-3 py-2 text-sm hover:bg-accent"
            >
              {{ category.name }}
            </NuxtLink>
            <template v-if="brands?.length">
              <p class="mt-4 px-3 text-xs font-bold text-muted-foreground">برندها</p>
              <NuxtLink
                v-for="brand in brands"
                :key="brand.id"
                :to="{ path: '/products', query: { brand: brand.slug } }"
                class="rounded-md px-3 py-2 text-sm hover:bg-accent"
              >
                {{ brand.name }}
              </NuxtLink>
            </template>
            <div class="mt-4 flex flex-col gap-1 border-t pt-4">
              <NuxtLink to="/blog" class="rounded-md px-3 py-2 text-sm hover:bg-accent">وبلاگ</NuxtLink>
              <NuxtLink to="/about-us" class="rounded-md px-3 py-2 text-sm hover:bg-accent">درباره ما</NuxtLink>
              <NuxtLink to="/contact-us" class="rounded-md px-3 py-2 text-sm hover:bg-accent">تماس با ما</NuxtLink>
            </div>
          </nav>
        </SheetContent>
      </Sheet>

      <!-- Monogram on phones, the name from sm up (never both: they say the same thing). -->
      <NuxtLink to="/" class="shrink-0" aria-label="نوین‌کالر، صفحه اول">
        <BrandLogo variant="mark" label="" class="h-9 sm:hidden" />
        <BrandLogo variant="wordmark" label="" class="hidden h-10 sm:block" />
      </NuxtLink>

      <form class="relative hidden min-w-0 max-w-2xl flex-1 md:block" role="search" @submit.prevent="submitSearch">
        <Input
          v-model="search"
          type="search"
          placeholder="جستجوی محصول..."
          aria-label="جستجو"
          class="h-11 rounded-full border-transparent bg-white/10 ps-11 text-brand-ivory shadow-none placeholder:text-brand-sand/70 focus-visible:border-brand-orange focus-visible:bg-white/15 focus-visible:ring-brand-orange/40"
        />
        <button
          type="submit"
          class="absolute inset-y-0 start-0 flex w-11 items-center justify-center text-brand-sand hover:text-brand-orange"
          aria-label="جستجو"
        >
          <Search class="size-5" />
        </button>
      </form>

      <div class="ms-auto flex items-center gap-1 sm:gap-2">
        <NuxtLink
          v-if="user"
          to="/account"
          class="inline-flex h-10 items-center gap-2 rounded-full px-3 text-sm font-medium hover:bg-white/10"
        >
          <User class="size-5" />
          <span class="hidden sm:inline">{{ user.first_name || 'حساب من' }}</span>
        </NuxtLink>
        <Button v-else as-child variant="accent" class="h-10 rounded-full px-4 font-bold">
          <NuxtLink to="/login">ورود / ثبت‌نام</NuxtLink>
        </Button>

        <NuxtLink
          to="/cart"
          class="relative inline-flex size-10 shrink-0 items-center justify-center rounded-full hover:bg-white/10"
          :aria-label="cartReady && cartCount > 0 ? `سبد خرید، ${formatNumber(cartCount)} کالا` : 'سبد خرید'"
        >
          <ShoppingCart class="size-5" />
          <span
            v-if="cartReady && cartCount > 0"
            class="absolute -end-0.5 -top-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-brand-orange px-1 text-xs font-bold text-brand-deep ring-2 ring-brand-maroon"
          >
            {{ formatNumber(cartCount) }}
          </span>
        </NuxtLink>

        <!-- Both icons are always rendered and swapped by CSS, so SSR and the first paint always agree. -->
        <Button
          variant="ghost"
          size="icon"
          class="size-10 shrink-0 rounded-full hover:bg-white/10 hover:text-brand-ivory"
          aria-label="تغییر حالت روشن و تاریک"
          @click="toggleTheme"
        >
          <Moon class="dark:hidden" />
          <Sun class="hidden dark:block" />
        </Button>
      </div>
    </div>

    <!-- Main menu (desktop). -->
    <nav class="hidden border-t border-white/10 lg:block" aria-label="منوی اصلی">
      <div class="mx-auto flex h-11 w-full max-w-7xl items-center gap-1 px-4">
        <div class="group relative">
          <button type="button" class="inline-flex items-center gap-1.5 rounded-full bg-brand-orange px-4 py-1.5 text-sm font-bold text-brand-deep">
            دسته‌بندی‌ها
            <ChevronDown class="size-4 transition group-hover:rotate-180 group-focus-within:rotate-180" />
          </button>
          <div :class="panelClass">
            <div class="max-h-96 w-72 overflow-y-auto rounded-xl border bg-background p-2 text-foreground shadow-xl">
              <NuxtLink to="/products" class="block rounded-lg px-3 py-2 text-sm font-bold text-primary hover:bg-accent">
                همه محصولات
              </NuxtLink>
              <NuxtLink
                v-for="category in categories"
                :key="category.id"
                :to="categoryPath(category.slug)"
                class="block rounded-lg px-3 py-2 text-sm hover:bg-accent hover:text-accent-foreground"
              >
                {{ category.name }}
              </NuxtLink>
            </div>
          </div>
        </div>

        <div v-if="brands?.length" class="group relative">
          <button type="button" :class="[linkClass, 'inline-flex items-center gap-1.5']">
            برندها
            <ChevronDown class="size-4 transition group-hover:rotate-180 group-focus-within:rotate-180" />
          </button>
          <div :class="panelClass">
            <div class="grid max-h-96 w-[34rem] grid-cols-2 gap-x-2 overflow-y-auto rounded-xl border bg-background p-2 text-foreground shadow-xl">
              <NuxtLink
                v-for="brand in brands"
                :key="brand.id"
                :to="{ path: '/products', query: { brand: brand.slug } }"
                class="block rounded-lg px-3 py-2 text-sm hover:bg-accent hover:text-accent-foreground"
              >
                {{ brand.name }}
              </NuxtLink>
            </div>
          </div>
        </div>

        <NuxtLink to="/blog" :class="linkClass">وبلاگ</NuxtLink>
        <NuxtLink to="/about-us" :class="linkClass">درباره ما</NuxtLink>
        <NuxtLink to="/contact-us" :class="linkClass">تماس با ما</NuxtLink>
      </div>
    </nav>

    <form class="relative px-4 pb-3 md:hidden" role="search" @submit.prevent="submitSearch">
      <Input
        v-model="search"
        type="search"
        placeholder="جستجوی محصول..."
        aria-label="جستجو"
        class="h-11 rounded-full border-transparent bg-white/10 ps-11 text-brand-ivory shadow-none placeholder:text-brand-sand/70 focus-visible:border-brand-orange focus-visible:ring-brand-orange/40"
      />
      <button
        type="submit"
        class="absolute inset-y-0 start-4 flex w-11 items-center justify-center text-brand-sand hover:text-brand-orange"
        aria-label="جستجو"
      >
        <Search class="size-5" />
      </button>
    </form>
  </header>
</template>
