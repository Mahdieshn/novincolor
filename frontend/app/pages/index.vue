<script setup lang="ts">
import { Button } from '@/components/ui/button'

const { data: health } = await useFetch('/api/health/')
</script>

<template>
  <section>
    <h1 class="text-2xl font-bold">نوین‌کالر</h1>
    <p>وضعیت بک‌اند: {{ health?.status ?? 'در دسترس نیست' }}</p>
    <div class="mt-4 flex gap-2">
      <Button>دکمه اصلی</Button>
      <Button variant="outline">دکمه خطی</Button>
    </div>
  </section>
</template>
