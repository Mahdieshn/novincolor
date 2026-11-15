<script setup lang="ts">
import { UserRound } from '@lucide/vue'

// Shows who the account belongs to, or how much of the profile is still missing (name, family name, email).
const { user } = useAuth()
const filled = computed(() => [user.value?.first_name, user.value?.last_name, user.value?.email].filter(Boolean).length)
const fullName = computed(() => `${user.value?.first_name ?? ''} ${user.value?.last_name ?? ''}`.trim())
</script>

<template>
  <AccountShortcutCard to="/account/profile" label="نمایهٔ من" :icon="UserRound">
    <template v-if="filled === 3">
      <span class="block truncate font-bold">{{ fullName }}</span>
      <span class="block truncate text-sm text-muted-foreground"><bdi dir="ltr">{{ user?.email }}</bdi></span>
    </template>
    <template v-else>
      <span class="block font-bold">نمایه را کامل کنید</span>
      <span class="mt-2 flex items-center gap-2">
        <span class="h-1.5 grow overflow-hidden rounded-full bg-muted" aria-hidden="true">
          <span class="block h-full rounded-full bg-primary dark:bg-brand-orange" :style="{ width: `${(filled / 3) * 100}%` }" />
        </span>
        <span class="text-xs text-muted-foreground">{{ formatNumber(filled) }} از {{ formatNumber(3) }}</span>
      </span>
    </template>
  </AccountShortcutCard>
</template>
