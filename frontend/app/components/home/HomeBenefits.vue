<script setup lang="ts">
import { PackageCheck, SearchCheck, CreditCard, MessagesSquare } from '@lucide/vue'
const benefits = [
  { icon: SearchCheck, title: 'انتخاب با آگاهی', text: 'مشخصات و قیمت، روشن و در دسترس', to: '/products' },
  { icon: PackageCheck, title: 'پیگیری آسان سفارش', text: 'از ثبت سفارش تا رسیدن به دست شما', to: '/account/orders' },
  { icon: CreditCard, title: 'خرید آنلاین، خیال آسوده', text: 'پرداخت از طریق درگاه بانکی', to: '/faq' },
  { icon: MessagesSquare, title: 'در انتخاب تنها نیستید', text: 'برای پرسش‌هایتان با ما در ارتباط باشید', to: '/contact-us' },
]
</script>

<template>
  <div class="grid grid-cols-2 gap-x-5 gap-y-7 rounded-3xl border bg-card px-5 py-7 lg:grid-cols-4 lg:px-8">
    <NuxtLink v-for="item in benefits" :key="item.title" :to="item.to" class="group flex flex-col items-center gap-3 text-center sm:flex-row sm:text-start">
      <span class="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-muted text-primary transition group-hover:bg-accent"><component :is="item.icon" class="size-5" :stroke-width="1.5" /></span>
      <div><p class="text-xs font-bold sm:text-sm">{{ item.title }}</p><p class="mt-1 text-[10px] leading-5 text-muted-foreground sm:text-xs">{{ item.text }}</p></div>
    </NuxtLink>
  </div>
</template>
