<script setup lang="ts">
const { data: categories } = await useCategories()
const { data: contact } = await useContact()
const sealImage = useTemplateRef<HTMLImageElement>('sealImage')
const sealLoaded = ref(false)

onMounted(() => {
  sealLoaded.value = Boolean(sealImage.value?.naturalWidth)
})

// Current Persian (Jalali) year for the copyright line, e.g. ۱۴۰۵.
const year = new Intl.DateTimeFormat('fa-IR-u-ca-persian', { year: 'numeric', timeZone: 'Asia/Tehran' }).format(new Date())
</script>

<template>
  <footer class="mt-12 border-t-2 border-brand-orange bg-surface-brand-deep text-brand-ivory/80">
    <div class="mx-auto grid w-full max-w-7xl gap-8 px-4 py-10 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_1fr_1.15fr_auto]">
      <div class="grid content-start gap-3 lg:col-span-1">
        <BrandLogo variant="mark" class="h-16 w-[6.2rem] justify-self-start text-brand-ivory" />
        <p class="text-sm leading-7">فروشگاه اینترنتی رنگ و محصولات مراقبت از خودرو.</p>
      </div>

      <nav aria-label="دسته‌بندی‌ها">
        <p class="mb-3 font-display text-xl font-bold text-brand-orange">دسته‌بندی‌ها</p>
        <ul class="grid gap-1.5 text-sm">
          <li v-for="category in categories" :key="category.id">
            <NuxtLink :to="categoryPath(category.slug)" class="hover:text-white">{{ category.name }}</NuxtLink>
          </li>
        </ul>
      </nav>

      <nav aria-label="اطلاعات فروشگاه">
        <p class="mb-3 font-display text-xl font-bold text-brand-orange">اطلاعات فروشگاه</p>
        <ul class="grid gap-1.5 text-sm">
          <li><NuxtLink to="/about-us" class="hover:text-white">درباره ما</NuxtLink></li>
          <li><NuxtLink to="/contact-us" class="hover:text-white">تماس با ما</NuxtLink></li>
          <li><NuxtLink to="/faq" class="hover:text-white">سوالات متداول</NuxtLink></li>
          <li><NuxtLink to="/track-order" class="hover:text-white">پیگیری سفارش</NuxtLink></li>
          <li><NuxtLink to="/terms" class="hover:text-white">قوانین فروشگاه</NuxtLink></li>
          <li><NuxtLink to="/privacy" class="hover:text-white">سیاست حفظ حریم خصوصی</NuxtLink></li>
        </ul>
      </nav>

      <div class="grid content-start justify-items-start gap-4 lg:contents">
        <div v-if="contact" class="min-w-0">
          <p class="mb-3 font-display text-xl font-bold text-brand-orange">تماس</p>
          <ul class="grid gap-1.5 text-sm">
            <li v-if="contact.phone.display"><a :href="contact.phone.href" class="hover:text-white"><bdi dir="ltr">{{ contact.phone.display }}</bdi></a></li>
            <li v-if="contact.email" class="wrap-break-word"><a :href="`mailto:${contact.email}`" class="hover:text-white"><bdi dir="ltr">{{ contact.email }}</bdi></a></li>
            <li v-if="contact.address" class="whitespace-pre-line leading-6">{{ contact.address }}</li>
          </ul>
        </div>

        <a
          href="https://trustseal.enamad.ir/?id=221293&amp;Code=7r88wU3ukY8iMHwGKEGV"
          target="_blank"
          rel="noopener"
          referrerpolicy="origin"
          aria-label="استعلام نماد اعتماد الکترونیکی نوین‌کالر"
          class="relative size-fit rounded-lg bg-white p-2 text-surface-brand-deep focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-orange lg:col-start-5"
        >
          <span v-if="!sealLoaded" aria-hidden="true" class="absolute inset-2 grid content-center justify-items-center gap-1 rounded-md border border-surface-brand-deep/15 text-xs">
            <span class="font-display text-base font-bold">اینماد</span>
            <span>استعلام نماد</span>
          </span>
          <img
            ref="sealImage"
            src="https://trustseal.enamad.ir/logo.aspx?id=221293&amp;Code=7r88wU3ukY8iMHwGKEGV"
            alt="استعلام نماد اعتماد الکترونیکی نوین‌کالر"
            code="7r88wU3ukY8iMHwGKEGV"
            referrerpolicy="origin"
            width="88"
            height="88"
            loading="lazy"
            class="size-[88px] object-contain"
            :class="{ 'opacity-0': !sealLoaded }"
            @load="sealLoaded = true"
          >
        </a>
      </div>
    </div>
    <!-- On phones the bottom padding also clears the fixed tab bar, so the footer colour runs to the screen edge. -->
    <div class="border-t border-white/10 px-4 pt-4 pb-[calc(5.5rem+env(safe-area-inset-bottom))] text-center text-xs leading-6 text-brand-ivory/60 lg:pb-4">
      <p>© {{ year }} فروشگاه اینترنی رنگ نوین تمامی حقوق این وب‌سایت محفوظ است.</p>
    </div>
  </footer>
</template>
