<script setup lang="ts">
import { ArrowLeft, ArrowUpLeft, Sparkles } from "@lucide/vue"
</script>
<template>
<section class="hero relative isolate overflow-hidden rounded-[2rem] text-white sm:rounded-[2.75rem]">
      <div class="hero-glow" aria-hidden="true" />
      <div class="relative z-10 grid min-h-[560px] items-center gap-8 px-6 py-10 sm:px-12 sm:py-14 lg:min-h-[570px] lg:grid-cols-[1fr_0.9fr] lg:px-16">
        <div class="max-w-xl">
          <div class="glass inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-medium text-[#ffe5cd]"><Sparkles class="size-4 text-[#ffb45d]" /> دنیای رنگ و مراقبت خودرو</div>
          <h1 class="mt-7 font-display text-[2.55rem] font-extrabold leading-[1.45] tracking-tight text-white sm:text-6xl sm:leading-[1.4]">زیبایی در <span class="text-[#ffab50]">جزئیات</span><br>جریان دارد.</h1>
          <p class="mt-5 max-w-md text-sm leading-8 text-white/75 sm:text-base">از انتخاب رنگ تا مراقبت از خودرو، هر آنچه برای درخشش بیشتر نیاز دارید را در نوین‌کالر پیدا کنید.</p>
          <div class="mt-8 flex flex-wrap gap-3">
            <NuxtLink to="/products" class="hero-cta inline-flex items-center justify-center gap-3 rounded-full px-6 py-3.5 text-sm font-bold transition hover:-translate-y-1">کشف محصولات <ArrowLeft class="size-4" /></NuxtLink>
            <a href="#categories" class="glass inline-flex items-center justify-center gap-3 rounded-full px-6 py-3.5 text-sm font-medium transition hover:bg-white/15">دسته‌بندی‌ها <ArrowLeft class="size-4" /></a>
          </div>
        </div>
        <div class="hero-art relative mx-auto flex h-64 w-full max-w-md items-center justify-center sm:h-80 lg:h-[420px]" aria-hidden="true">
          <div class="orbit orbit-one" /><div class="orbit orbit-two" />
          <div class="art-disc"><div class="art-disc-inner" /></div>
          <div class="art-glass art-glass-top"><Sparkles class="size-5 text-[#ffc078]" /><span>برای درخشش بیشتر</span></div>
          <div class="art-glass art-glass-bottom"><span class="art-dot" /><span>رنگ، زیبایی، مراقبت</span><ArrowUpLeft class="size-4" /></div>
          <div class="art-label">NOVIN<br><span>COLOR</span></div>
        </div>
      </div>
      <div class="relative z-10 flex flex-wrap items-center justify-between gap-3 border-t border-white/10 px-6 py-4 text-xs text-white/60 sm:px-12 lg:px-16"><span>انتخابی برای زیبایی ماندگار</span><span class="tracking-[0.2em]" dir="ltr">COLOR YOUR WORLD &nbsp; ✳</span></div>
    </section>
</template>
<style scoped>
.hero { background: radial-gradient(ellipse at 75% 38%, #a03d29 0%, transparent 34%), linear-gradient(120deg, #390708 0%, #650b0d 55%, #2b0809 100%); }
.hero-glow { position: absolute; width: 18rem; height: 18rem; border-radius: 50%; filter: blur(65px); background: #e86e2460; left: 7%; top: 2%; pointer-events: none; }
.glass { border: 1px solid #ffffff30; background: #ffffff12; box-shadow: inset 0 1px 0 #ffffff28, 0 12px 30px #1800001c; backdrop-filter: blur(20px) saturate(150%); }
.hero-cta { color: #3d1008; background: linear-gradient(135deg, #ffd198, #ff9d3f); box-shadow: 0 12px 30px #1f000052, inset 0 1px 0 #fff9; }
.orbit { position: absolute; border: 1px solid #ffffff1c; border-radius: 50%; }.orbit-one { width: 84%; aspect-ratio: 1; }.orbit-two { width: 65%; aspect-ratio: 1; }
.art-disc { position: absolute; width: 58%; aspect-ratio: 1; border-radius: 50%; background: conic-gradient(from 30deg, #f3a055, #8c251d, #31090b, #d7773c, #ffd19b, #a13220, #f3a055); box-shadow: 0 25px 65px #20000080, inset 0 0 0 1px #ffffff55; padding: 13%; transform: rotate(-18deg); }.art-disc-inner { height: 100%; border-radius: 50%; background: radial-gradient(circle at 30% 25%, #bb5b3c, #4a1110 72%); box-shadow: inset 0 4px 20px #27000090, 0 1px 1px #ffffff80; }
.art-glass { position: absolute; display: flex; align-items: center; gap: .65rem; padding: .8rem 1rem; border: 1px solid #ffffff45; border-radius: 1rem; background: linear-gradient(130deg, #ffffff2e, #ffffff0d); box-shadow: 0 16px 35px #22000045, inset 0 1px 0 #ffffff45; backdrop-filter: blur(18px); font-size: .72rem; white-space: nowrap; }.art-glass-top { top: 12%; right: 0; }.art-glass-bottom { bottom: 12%; left: 0; }.art-dot { width: .6rem; height: .6rem; background: #ffad56; border-radius: 50%; box-shadow: 0 0 14px #ffad56; }.art-label { position: absolute; text-align: center; font: 700 .75rem/1.3 sans-serif; letter-spacing: .25em; color: #fff9; direction: ltr; }.art-label span { font-weight: 400; color: #ffc18a; }
@media (prefers-reduced-motion: reduce) { .category-card, .category-arrow, .hero-cta { transition: none; } }
</style>
