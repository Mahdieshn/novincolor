<script setup lang="ts">
import { MapPin, Plus } from '@lucide/vue'
import { Skeleton } from '@/components/ui/skeleton'

// Newest saved address (the list endpoint returns newest first), or a prompt to add one.
const saved = useAddresses()
onMounted(() => { saved.load() })
const last = computed(() => saved.addresses.value[0] ?? null)
</script>

<template>
  <AccountShortcutCard to="/account/addresses" label="نشانی‌های من" :icon="MapPin">
    <Skeleton v-if="!saved.loaded.value" class="mt-1 h-5 w-32" />
    <template v-else-if="last">
      <span class="block truncate font-bold">{{ last.province_name }}، {{ last.city_name }}</span>
      <span class="block truncate text-sm text-muted-foreground">{{ last.address }}</span>
    </template>
    <span v-else class="mt-1 flex items-center gap-1 font-bold text-primary dark:text-brand-orange">
      <Plus class="size-4" aria-hidden="true" /> افزودن نشانی
    </span>
  </AccountShortcutCard>
</template>
