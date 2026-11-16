<script setup lang="ts">
import { ArrowLeft, ArrowUpLeft, ChevronLeft, ChevronRight, Sparkles } from '@lucide/vue'

const slides = [
  { eyebrow: 'برای آن‌هایی که به جزئیات اهمیت می‌دهند', title: 'درخشش اتفاقی نیست؛', accent: 'انتخاب شماست.', description: 'از اولین لایهٔ رنگ تا آخرین دستمال پولیش؛ همه‌چیز برای خودرویی که نگاه‌ها را به خودش برمی‌گرداند.', cta: 'دنیای محصولات را ببینید', to: '/products', image: '/images/home/hero-car.webp', alt: 'انعکاس نور روی بدنهٔ زرشکی و براق خودرو', tag: 'زیبایی در هر جزئیات', note: 'رنگ، پولیش و مراقبت خودرو' },
  { eyebrow: 'مراقبت حرفه‌ای، در دست‌های شما', title: 'حس خوبِ یک', accent: 'خودروی همیشه تمیز.', description: 'شوینده‌ها، دستمال‌ها و ابزارهای کاربردی را کشف کنید؛ برای مراقبتی که از بدنه شروع می‌شود و به جزئیات می‌رسد.', cta: 'کشف محصولات نظافت', to: '/search?q=نظافت', image: '/images/home/care-essentials.webp', alt: 'لوازم مراقبت خودرو، حوله میکروفایبر و پد پولیش', tag: 'روتین تازهٔ خودروی شما', note: 'نظافت، نگهداری و محافظت' },
  { eyebrow: 'یک قدم نزدیک‌تر به نتیجهٔ دلخواه', title: 'به رنگ دلخواه،', accent: 'به سبک خودتان.', description: 'برای ترمیم‌های کوچک و تغییرهای چشم‌گیر، از بین اسپری‌های رنگ و لوازم آماده‌سازی، انتخاب مناسب خودتان را پیدا کنید.', cta: 'جستجوی اسپری رنگ', to: '/search?q=اسپری', image: '/images/home/hero-paint.webp', alt: 'اسپری‌های رنگ و نمونه‌های رنگ متالیک در کارگاه رنگ‌آمیزی', tag: 'شروع یک تغییر خوش‌رنگ', note: 'آماده‌سازی، رنگ و پرداخت' },
]
const active = ref(0)
const slide = computed(() => slides[active.value]!)
function move(step: number) { active.value = (active.value + step + slides.length) % slides.length }
</script>

<template>
  <section class="home-hero" aria-label="پیشنهادهای نوین‌کالر" aria-roledescription="اسلایدر" @keydown.left.prevent="move(1)" @keydown.right.prevent="move(-1)">
    <img :key="slide.image" :src="slide.image" :alt="slide.alt" width="1536" height="1024" fetchpriority="high" class="hero-photo">
    <div class="hero-shade" />
    <div class="hero-content" aria-live="polite" aria-atomic="true">
      <p class="hero-eyebrow"><span /> {{ slide.eyebrow }}</p>
      <h1 class="hero-title mt-6 font-display text-[2rem] font-extrabold leading-[1.65] text-white sm:text-5xl sm:leading-[1.6] lg:text-[3.35rem]">{{ slide.title }}<br><span class="text-[#ffb56a]">{{ slide.accent }}</span></h1>
      <p class="hero-description mt-5 max-w-md text-sm leading-8 text-white/75">{{ slide.description }}</p>
      <div class="hero-actions mt-8 flex flex-wrap gap-3">
        <NuxtLink :to="slide.to" class="hero-primary">{{ slide.cta }} <ArrowLeft class="size-4" /></NuxtLink>
        <a href="#care-routine" class="hero-secondary">راهنمای انتخاب <ArrowUpLeft class="size-4" /></a>
      </div>
      <div class="hero-note mt-10 flex items-center gap-3 text-xs text-white/60"><span class="flex size-9 items-center justify-center rounded-full border border-white/20"><Sparkles class="size-4 text-[#ffb56a]" /></span> یک انتخاب کوچک، یک تفاوت دیدنی</div>
    </div>
    <div class="hero-caption" aria-hidden="true"><span class="mb-3 block text-[10px] tracking-[.25em] text-[#ffbc79]" dir="ltr">THE DETAIL MAKES THE DIFFERENCE</span><span class="text-lg font-bold">{{ slide.tag }}</span><span class="mt-1 block text-xs text-white/65">{{ slide.note }}</span></div>
    <div class="hero-controls">
      <div class="flex items-center gap-2" aria-label="انتخاب اسلاید"><button v-for="(item, index) in slides" :key="item.title" type="button" class="hero-dot" :class="{ active: active === index }" :aria-label="`اسلاید ${formatNumber(index + 1)}: ${item.title} ${item.accent}`" :aria-current="active === index ? 'true' : undefined" @click="active = index" /></div>
      <div class="flex items-center gap-3"><span class="text-xs text-white/65">{{ formatNumber(active + 1) }} / {{ formatNumber(slides.length) }}</span><button type="button" class="hero-arrow" aria-label="اسلاید قبلی" @click="move(-1)"><ChevronRight class="size-4" /></button><button type="button" class="hero-arrow" aria-label="اسلاید بعدی" @click="move(1)"><ChevronLeft class="size-4" /></button></div>
    </div>
  </section>
</template>

<style scoped>
.home-hero { position: relative; isolation: isolate; overflow: hidden; min-height: 620px; border-radius: 2rem; background: #260b0e; color: white; }
.hero-photo { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 30% center; z-index: -3; }
.hero-shade { position: absolute; inset: 0; z-index: -2; background: linear-gradient(270deg, #260b0ef5 0%, #260b0edb 27%, #260b0e35 65%, #260b0e15), linear-gradient(0deg, #17090be0, transparent 45%); }
.hero-content { position: relative; padding: 64px 56px 100px; max-width: 660px; }
.hero-eyebrow { display: flex; align-items: center; gap: .6rem; color: #f8d3b4; font-size: .72rem; }.hero-eyebrow span { width: 6px; height: 6px; background: #ffab50; border-radius: 50%; box-shadow: 0 0 0 5px #ffab501a; }
.hero-primary, .hero-secondary { display: inline-flex; align-items: center; gap: .8rem; border-radius: 14px; padding: 14px 20px; font-size: .8rem; font-weight: 700; transition: background .2s, transform .2s; }.hero-primary { background: #ffae58; color: #35110a; }.hero-secondary { border: 1px solid #ffffff35; background: #ffffff08; color: #fff; backdrop-filter: blur(12px); }.hero-primary:hover, .hero-secondary:hover { transform: translateY(-3px); }.hero-secondary:hover { background: #ffffff20; }
.hero-caption { position: absolute; bottom: 125px; inset-inline-end: 42px; padding: 20px 25px; border-inline-start: 2px solid #ffb56a; text-shadow: 0 2px 15px #000; }
.hero-controls { position: absolute; bottom: 0; inset-inline: 40px; border-top: 1px solid #ffffff25; display: flex; align-items: center; justify-content: space-between; padding-block: 18px; }
.hero-arrow { display: grid; place-items: center; width: 34px; height: 34px; border: 1px solid #ffffff40; border-radius: 50%; }.hero-arrow:hover { background: #ffffff20; }.hero-dot { padding: 0; width: 8px; height: 8px; background: #ffffff50; border-radius: 20px; transition: width .2s; }.hero-dot.active { width: 30px; background: #ffae58; }
button { cursor: pointer; } button:focus-visible, a:focus-visible { outline: 2px solid #ffae58; outline-offset: 5px; }
@media(max-width: 800px) { .home-hero { min-height: 620px; }.hero-content { padding: 40px 28px 100px; max-width: 580px; }.hero-caption { display: none; }.hero-shade { background: linear-gradient(270deg, #260b0eea, #260b0e90), linear-gradient(0deg, #260b0e, transparent); }.hero-controls { inset-inline: 28px; }.hero-photo { object-position: 35% center; } }
@media(max-width: 639px) {
  .home-hero { min-height: 480px; border-radius: 1.5rem; }
  .hero-content { padding: 28px 20px 84px; max-width: none; }
  .hero-title { margin-top: 18px; font-size: clamp(1.4rem, 6.7vw, 1.8rem); line-height: 1.6; }
  .hero-description { margin-top: 14px; font-size: .8125rem; line-height: 1.9; }
  .hero-actions { display: grid; grid-template-columns: minmax(0, 1fr) auto; margin-top: 22px; gap: 8px; }
  .hero-primary, .hero-secondary { min-height: 46px; gap: 6px; padding: 10px 12px; font-size: .7rem; text-align: center; }
  .hero-primary svg, .hero-secondary svg { flex-shrink: 0; }
  .hero-note { display: none; }
  .hero-controls { inset-inline: 20px; padding-block: 14px; }
}
@media(prefers-reduced-motion: reduce) { *, *:hover { transition: none; transform: none; } }
</style>
