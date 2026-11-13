<script setup lang="ts">
import { Menu, Moon, Search, ShoppingCart, Sun, User } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'

const { user } = useAuth()
const { toggle: toggleTheme } = useTheme()
const { count: cartCount, ready: cartReady } = useCart()
const { data: categories } = await useCategories()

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
  <header class="sticky top-0 z-40 border-b-2 border-brand-orange bg-background/90 text-foreground shadow-sm backdrop-blur">
    <div class="mx-auto flex h-16 w-full max-w-7xl items-center gap-3 px-4">
      <Sheet v-model:open="menuOpen">
        <SheetTrigger as-child>
          <Button
            variant="ghost"
            size="icon"
            class="lg:hidden"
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
          </nav>
        </SheetContent>
      </Sheet>

      <!-- Monogram on phones, the name from sm up (never both: they say the same thing). -->
      <NuxtLink to="/" class="shrink-0 text-logo-ink" aria-label="نوین‌کالر، صفحه اول">
        <BrandLogo variant="mark" label="" class="h-9 sm:hidden" />
        <BrandLogo variant="wordmark" label="" class="hidden h-9 sm:block" />
      </NuxtLink>

      <nav class="hidden items-center gap-1 lg:flex" aria-label="دسته‌بندی‌ها">
        <NuxtLink
          to="/products"
          class="whitespace-nowrap rounded-md px-3 py-2 text-sm font-medium hover:bg-accent hover:text-accent-foreground"
        >
          همه محصولات
        </NuxtLink>
        <NuxtLink
          v-for="category in categories?.slice(0, 4)"
          :key="category.id"
          :to="categoryPath(category.slug)"
          class="hidden whitespace-nowrap rounded-md px-3 py-2 text-sm text-muted-foreground hover:bg-accent hover:text-accent-foreground 2xl:block"
        >
          {{ category.name }}
        </NuxtLink>
      </nav>

      <form class="ms-auto hidden min-w-0 max-w-sm flex-1 items-center gap-1 md:flex" role="search" @submit.prevent="submitSearch">
        <Input
          v-model="search"
          type="search"
          placeholder="جستجوی محصول..."
          aria-label="جستجو"
        />
        <Button type="submit" size="icon" variant="ghost" aria-label="جستجو">
          <Search />
        </Button>
      </form>

      <NuxtLink
        v-if="user"
        to="/account"
        class="ms-auto inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm hover:bg-accent md:ms-0"
      >
        <User class="size-4" />
        {{ user.first_name || 'حساب من' }}
      </NuxtLink>
      <Button v-else as-child variant="accent" size="sm" class="ms-auto md:ms-0">
        <NuxtLink to="/login">ورود / ثبت‌نام</NuxtLink>
      </Button>

      <NuxtLink
        to="/cart"
        class="relative inline-flex size-9 shrink-0 items-center justify-center rounded-md hover:bg-accent"
        :aria-label="cartReady && cartCount > 0 ? `سبد خرید، ${formatNumber(cartCount)} کالا` : 'سبد خرید'"
      >
        <ShoppingCart class="size-5" />
        <span
          v-if="cartReady && cartCount > 0"
          class="absolute -end-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-brand-orange px-1 text-xs font-bold text-brand-deep"
        >
          {{ formatNumber(cartCount) }}
        </span>
      </NuxtLink>

      <!-- Both icons are always rendered and swapped by CSS, so SSR and the first paint always agree. -->
      <Button variant="ghost" size="icon" class="shrink-0" aria-label="تغییر حالت روشن و تاریک" @click="toggleTheme">
        <Moon class="dark:hidden" />
        <Sun class="hidden dark:block" />
      </Button>
    </div>

    <form class="flex items-center gap-1 px-4 pb-3 md:hidden" role="search" @submit.prevent="submitSearch">
      <Input
        v-model="search"
        type="search"
        placeholder="جستجوی محصول..."
        aria-label="جستجو"
      />
      <Button type="submit" size="icon" variant="ghost" aria-label="جستجو">
        <Search />
      </Button>
    </form>
  </header>
</template>
