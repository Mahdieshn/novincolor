<script setup lang="ts">
import { ArrowLeft, Check, Droplets, Paintbrush, Sparkles } from '@lucide/vue'
const routines = [
  { title: 'شست‌وشو و نظافت', icon: Droplets, heading: 'تمیزی، نقطهٔ شروع زیبایی است.', description: 'یک روتین ساده و منظم، از انباشته شدن آلودگی جلوگیری می‌کند. با ابزار مناسب شروع کنید و همیشه دستور مصرف محصول را بخوانید.', steps: [ { title: 'شویندهٔ مناسب را پیدا کنید', text: 'محصول را متناسب با سطح بدنه، شیشه یا کابین انتخاب کنید.', q: 'شوینده' }, { title: 'با ملایمت تمیز کنید', text: 'از ابزار تمیز و دستمال مناسب استفاده کنید تا آلودگی روی سطح کشیده نشود.', q: 'نظافت' }, { title: 'خشک‌کردن را فراموش نکنید', text: 'با یک دستمال میکروفایبر تمیز، رطوبت باقی‌مانده را جمع کنید.', q: 'میکروفایبر' } ], to: '/search?q=نظافت' },
  { title: 'پولیش و درخشش', icon: Sparkles, heading: 'درخشش بیشتر، با انتخاب دقیق‌تر.', description: 'پولیش و واکس کاربرد یکسانی ندارند. ابتدا وضعیت رنگ را بررسی کنید و محصولی متناسب با نیاز سطح و تجربهٔ خودتان انتخاب کنید.', steps: [ { title: 'اول، سطح را آماده کنید', text: 'سطح باید تمیز، خشک و خنک باشد؛ زیر نور مستقیم آفتاب کار نکنید.', q: 'شوینده' }, { title: 'پولیش مناسب را انتخاب کنید', text: 'میزان زبری و روش استفادهٔ محصول را پیش از خرید بررسی کنید.', q: 'پولیش' }, { title: 'درخشش را حفظ کنید', text: 'برای مرحلهٔ محافظت، واکس سازگار با سطح و توصیهٔ سازنده را بررسی کنید.', q: 'واکس' } ], to: '/search?q=پولیش' },
  { title: 'رنگ و ترمیم', icon: Paintbrush, heading: 'تغییر خوب، با آماده‌سازی شروع می‌شود.', description: 'نتیجهٔ رنگ‌آمیزی به جنس سطح، آماده‌سازی و رعایت روش مصرف وابسته است. برای تطبیق دقیق رنگ خودرو، پیش از خرید مشورت کنید.', steps: [ { title: 'سطح و رنگ را بشناسید', text: 'سازگاری رنگ با جنس سطح و کد رنگ موردنیاز را بررسی کنید.', q: 'رنگ' }, { title: 'وسایل آماده‌سازی را بردارید', text: 'سنباده و لوازم پوشاندن بخش‌های اطراف را متناسب با کار انتخاب کنید.', q: 'سنباده' }, { title: 'طبق راهنمای محصول اجرا کنید', text: 'تهویه، فاصلهٔ پاشش و زمان خشک‌شدن درج‌شده روی محصول را رعایت کنید.', q: 'اسپری' } ], to: '/search?q=اسپری' },
]
const selected = ref(0)
const routine = computed(() => routines[selected.value]!)
const routineImages = [
  { src: '/images/home/routine-wash.webp', alt: 'شست‌وشوی بدنهٔ خودرو با دستکش مخصوص و کف شوینده' },
  { src: '/images/home/routine-polish.webp', alt: 'اجرای واکس روی بدنهٔ خودرو با پد نرم دستی' },
  { src: '/images/home/routine-paint.webp', alt: 'آماده‌سازی سطح برای رنگ‌آمیزی با سنباده و پوشاندن لبه‌ها' },
]
const routineImage = computed(() => routineImages[selected.value]!)
const tabButtons = ref<HTMLButtonElement[]>([])
function changeTab(event: KeyboardEvent) {
  let next = selected.value
  if (event.key === 'ArrowLeft') next = (next + 1) % routines.length
  else if (event.key === 'ArrowRight') next = (next + routines.length - 1) % routines.length
  else if (event.key === 'Home') next = 0
  else if (event.key === 'End') next = routines.length - 1
  else return
  event.preventDefault(); selected.value = next; tabButtons.value[next]?.focus()
}
</script>

<template>
  <section id="care-routine" aria-labelledby="routine-title" class="scroll-mt-32">
    <div class="mb-8 text-center"><p class="home-eyebrow">یک راه ساده برای انتخاب بهتر</p><h2 id="routine-title" class="home-title">خودروی شما، چه چیزی نیاز دارد؟</h2><p class="mt-3 text-sm leading-7 text-muted-foreground">از نیازتان شروع کنید؛ قدم‌به‌قدم به انتخاب مناسب برسید.</p></div>
    <div class="mx-auto mb-8 flex max-w-xl gap-1 rounded-2xl border bg-card p-1.5" role="tablist" aria-label="نوع مراقبت خودرو" @keydown="changeTab"><button v-for="(item, index) in routines" :id="`routine-tab-${index}`" :key="item.title" ref="tabButtons" type="button" role="tab" :aria-selected="selected === index" aria-controls="routine-panel" :tabindex="selected === index ? 0 : -1" class="routine-tab" :class="{ selected: selected === index }" @click="selected = index"><component :is="item.icon" class="size-4 shrink-0" /><span>{{ item.title }}</span></button></div>
    <div id="routine-panel" role="tabpanel" :aria-labelledby="`routine-tab-${selected}`" tabindex="0" class="grid overflow-hidden rounded-[2rem] border bg-card lg:grid-cols-[.85fr_1.15fr]">
      <div class="relative min-h-64 overflow-hidden lg:min-h-full"><img :src="routineImage.src" :alt="routineImage.alt" width="1024" height="1024" loading="lazy" class="absolute size-full object-cover"><span class="absolute bottom-5 start-5 inline-flex items-center gap-2 rounded-full bg-[#fff8ed]/95 px-4 py-2 text-xs text-[#482318] shadow-sm"><Check class="size-4" /> مراقبت بهتر، با انتخاب آگاهانه</span></div>
      <div class="p-6 sm:p-10"><h3 class="font-display text-xl font-bold leading-9 sm:text-2xl">{{ routine.heading }}</h3><p class="mt-3 text-sm leading-8 text-muted-foreground">{{ routine.description }}</p><ol class="my-7 space-y-5"><li v-for="(step, index) in routine.steps" :key="step.title" class="flex gap-4"><span class="flex size-9 shrink-0 items-center justify-center rounded-xl bg-muted text-sm font-bold text-primary">{{ formatNumber(index + 1) }}</span><div><NuxtLink :to="{ path: '/search', query: { q: step.q } }" class="inline-flex items-center gap-2 text-sm font-bold hover:text-primary">{{ step.title }} <ArrowLeft class="size-3.5" /></NuxtLink><p class="mt-1 text-xs leading-6 text-muted-foreground">{{ step.text }}</p></div></li></ol><NuxtLink :to="routine.to" class="home-action">محصولات این روتین <ArrowLeft class="size-4" /></NuxtLink></div>
    </div>
  </section>
</template>

<style scoped>
.routine-tab { display: flex; flex: 1; align-items: center; justify-content: center; gap: .5rem; padding: 13px 8px; border-radius: 12px; font-size: .8rem; font-weight: 600; color: var(--muted-foreground); cursor: pointer; transition: background .2s; }.routine-tab.selected { background: var(--primary); color: var(--primary-foreground); }.routine-tab:focus-visible { outline: 2px solid var(--ring); outline-offset: 2px; }@media(max-width: 420px) { .routine-tab { flex-direction: column; font-size: .7rem; gap: .35rem; } }
</style>
