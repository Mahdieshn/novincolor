<script setup lang="ts">
import { LayoutDashboard, LogOut, MapPin, Package, UserRound } from '@lucide/vue'
import { Button } from '@/components/ui/button'

// Parent route of everything under /account: one shell (profile card + menu) around the child pages.
definePageMeta({ middleware: 'auth' })
useSeoMeta({ robots: 'noindex' })

const route = useRoute()
const auth = useAuth()

const nav = [
  { to: '/account', label: 'داشبورد', icon: LayoutDashboard, exact: true },
  { to: '/account/orders', label: 'سفارش‌های من', icon: Package },
  { to: '/account/addresses', label: 'نشانی‌ها', icon: MapPin },
  { to: '/account/profile', label: 'اطلاعات حساب', icon: UserRound },
]
const isActive = (item: (typeof nav)[number]) => (item.exact ? route.path === item.to : route.path.startsWith(item.to))

const fullName = computed(() => `${auth.user.value?.first_name ?? ''} ${auth.user.value?.last_name ?? ''}`.trim())
const initial = computed(() => fullName.value.charAt(0))

const loggingOut = ref(false)
const logoutError = ref('')
async function logout() {
  loggingOut.value = true
  logoutError.value = ''
  try {
    await auth.logout()
    await navigateTo('/')
  } catch (e) {
    logoutError.value = toApiError(e).message
  } finally {
    loggingOut.value = false
  }
}
</script>

<template>
  <div class="grid items-start gap-4 lg:grid-cols-[17rem_1fr] lg:gap-6">
    <aside class="grid gap-3 rounded-2xl border bg-card p-3 lg:sticky lg:top-24 lg:gap-4 lg:p-4">
      <div class="flex items-center gap-3 px-1 pt-1">
        <span
          class="grid size-12 shrink-0 place-items-center rounded-full bg-primary text-lg font-bold text-primary-foreground dark:bg-brand-orange dark:text-primary"
          aria-hidden="true"
        >
          <template v-if="initial">{{ initial }}</template>
          <UserRound v-else class="size-6" />
        </span>
        <div class="min-w-0">
          <p class="truncate font-bold">{{ fullName || 'کاربر نوین‌کالر' }}</p>
          <p class="text-sm text-muted-foreground"><bdi dir="ltr">{{ auth.user.value?.phone }}</bdi></p>
        </div>
      </div>

      <nav aria-label="منوی حساب کاربری" class="-mx-1 flex gap-1 overflow-x-auto px-1 pb-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden lg:mx-0 lg:grid lg:overflow-visible lg:p-0">
        <NuxtLink
          v-for="item in nav" :key="item.to" :to="item.to"
          class="flex shrink-0 items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium transition-colors lg:py-2.5"
          :class="isActive(item)
            ? 'bg-primary text-primary-foreground dark:bg-brand-orange dark:text-primary'
            : 'text-muted-foreground hover:bg-muted hover:text-foreground'"
          :aria-current="isActive(item) ? 'page' : undefined"
        >
          <component :is="item.icon" class="size-4.5" aria-hidden="true" />
          {{ item.label }}
        </NuxtLink>
      </nav>

      <Button
        type="button" variant="ghost" size="sm" :disabled="loggingOut"
        class="hidden justify-start gap-2 text-muted-foreground hover:text-destructive lg:flex" @click="logout"
      >
        <LogOut class="size-4.5" aria-hidden="true" />
        خروج از حساب
      </Button>
      <p v-if="logoutError" class="hidden px-1 text-sm text-destructive lg:block" role="alert">{{ logoutError }}</p>
    </aside>

    <div class="min-w-0">
      <NuxtPage />

      <!-- On phones the sidebar is a strip of tabs, so logout sits at the bottom of the content. -->
      <Button type="button" variant="outline" size="sm" :disabled="loggingOut" class="mt-8 gap-2 lg:hidden" @click="logout">
        <LogOut class="size-4" aria-hidden="true" />
        خروج از حساب
      </Button>
      <p v-if="logoutError" class="mt-2 text-sm text-destructive lg:hidden" role="alert">{{ logoutError }}</p>
    </div>
  </div>
</template>
