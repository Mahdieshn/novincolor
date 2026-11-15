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
  { to: '/account/orders', label: 'سفارش‌ها', icon: Package },
  { to: '/account/addresses', label: 'نشانی‌ها', icon: MapPin },
  { to: '/account/profile', label: 'نمایه', icon: UserRound },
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
          class="grid size-12 shrink-0 place-items-center rounded-full bg-primary text-lg font-bold text-primary-foreground"
          aria-hidden="true"
        >
          <template v-if="initial">{{ initial }}</template>
          <UserRound v-else class="size-6" />
        </span>
        <div class="min-w-0">
          <p class="truncate font-bold">{{ fullName || 'کاربر نوین‌کالر' }}</p>
          <p class="text-sm text-muted-foreground"><bdi dir="ltr">{{ auth.user.value?.phone }}</bdi></p>
        </div>
        <!-- On phones logout is an icon next to the name; the desktop sidebar has the labelled button below. -->
        <Button
          type="button" variant="outline" size="icon" :disabled="loggingOut" aria-label="خروج از حساب"
          class="ms-auto size-10 shrink-0 text-muted-foreground hover:text-destructive lg:hidden" @click="logout"
        >
          <LogOut class="size-4.5" aria-hidden="true" />
        </Button>
      </div>

      <nav aria-label="منوی حساب کاربری" class="grid grid-cols-4 gap-1 lg:grid-cols-1">
        <NuxtLink
          v-for="item in nav" :key="item.to" :to="item.to"
          class="flex flex-col items-center gap-1 rounded-xl px-1 py-2 text-center text-[0.7rem] font-medium leading-tight transition-colors sm:text-xs lg:flex-row lg:gap-2 lg:px-3 lg:py-2.5 lg:text-start lg:text-sm"
          :class="isActive(item)
            ? 'bg-primary text-primary-foreground'
            : 'text-muted-foreground hover:bg-muted hover:text-foreground'"
          :aria-current="isActive(item) ? 'page' : undefined"
        >
          <component :is="item.icon" class="size-5 lg:size-4.5" aria-hidden="true" />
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
      <p v-if="logoutError" class="px-1 text-sm text-destructive" role="alert">{{ logoutError }}</p>
    </aside>

    <div class="min-w-0">
      <NuxtPage />
    </div>
  </div>
</template>
