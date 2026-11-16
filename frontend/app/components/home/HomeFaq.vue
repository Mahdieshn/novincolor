<script setup lang="ts">
import { ArrowLeft, Plus, MessageCircle } from '@lucide/vue'
const questions = [
  { q: 'برای شروع مراقبت از خودرو چه محصولاتی لازم دارم؟', a: 'برای یک روتین ساده، از شویندهٔ مناسب سطح و دستمال میکروفایبر شروع کنید. سپس بر اساس نیاز بدنه یا فضای داخلی، محصولات محافظتی را اضافه کنید. بخش «خودروی شما، چه چیزی نیاز دارد؟» در همین صفحه، نقطهٔ خوبی برای شروع است.' },
  { q: 'تفاوت پولیش و واکس چیست؟', a: 'پولیش معمولاً برای اصلاح سطح و کاهش عیب‌های ظاهری رنگ استفاده می‌شود؛ واکس بیشتر برای ایجاد یک لایهٔ محافظ و افزایش جلوهٔ سطح است. کاربرد دقیق، روش اجرا و سازگاری را در توضیحات هر محصول بررسی کنید.' },
  { q: 'چطور رنگ مناسب خودرو را انتخاب کنم؟', a: 'تصویر روی نمایشگر برای تطبیق دقیق رنگ کافی نیست. کد رنگ خودرو، جنس سطح و نوع محصول را بررسی کنید و اگر دربارهٔ تطبیق رنگ تردید دارید، پیش از ثبت سفارش از طریق صفحهٔ تماس با ما مشورت کنید.' },
  { q: 'از کجا وضعیت سفارشم را ببینم؟', a: 'پس از ورود با شماره‌ای که سفارش را با آن ثبت کرده‌اید، در حساب کاربری وارد بخش سفارش‌ها شوید. جزئیات و وضعیت سفارش و در صورت ثبت، کد رهگیری ارسال در همان بخش نمایش داده می‌شود.' },
]
</script>

<template>
  <section aria-labelledby="home-faq-title" class="grid gap-8 lg:grid-cols-[.7fr_1.3fr] lg:gap-16">
    <div><span class="mb-5 flex size-12 items-center justify-center rounded-2xl bg-muted text-primary"><MessageCircle class="size-6" :stroke-width="1.5" /></span><p class="home-eyebrow">پیش از خرید، بیشتر بدانید</p><h2 id="home-faq-title" class="home-title">شاید سؤال شما هم باشد.</h2><p class="mt-4 max-w-sm text-sm leading-8 text-muted-foreground">انتخاب درست از یک سؤال خوب شروع می‌شود. پاسخ چند سؤال پرکاربرد را اینجا بخوانید.</p><NuxtLink to="/faq" class="home-text-link mt-6">همهٔ پرسش‌های متداول <ArrowLeft class="size-4" /></NuxtLink></div>
    <div class="space-y-3"><details v-for="(item, index) in questions" :key="item.q" class="faq-item rounded-2xl border bg-card px-5 sm:px-6" :open="index === 0"><summary class="flex cursor-pointer list-none items-center justify-between gap-4 py-5 text-sm font-bold leading-7"><span>{{ item.q }}</span><Plus class="faq-plus size-4 shrink-0 text-primary" /></summary><p class="border-t pb-5 pt-4 text-sm leading-8 text-muted-foreground">{{ item.a }}</p></details></div>
  </section>
</template>

<style scoped>
summary::-webkit-details-marker { display: none; }.faq-plus { transition: transform .2s; }.faq-item[open] .faq-plus { transform: rotate(45deg); }summary:focus-visible { outline: 2px solid var(--ring); outline-offset: 4px; border-radius: 8px; }
</style>
