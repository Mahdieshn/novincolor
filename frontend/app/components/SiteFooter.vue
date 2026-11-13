<script setup lang="ts">
const { data: categories } = await useCategories()
</script>

<template>
  <footer class="mt-8 border-t bg-muted/40">
    <div class="mx-auto grid w-full max-w-7xl gap-6 px-4 py-8 sm:grid-cols-3">
      <div>
        <p class="font-bold">نوین‌کالر</p>
        <p class="mt-2 text-sm text-muted-foreground">
          فروشگاه اینترنتی رنگ و محصولات مراقبت از خودرو.
        </p>
      </div>
      <nav aria-label="دسته‌بندی‌ها">
        <p class="font-bold">دسته‌بندی‌ها</p>
        <ul class="mt-2 grid gap-1 text-sm text-muted-foreground">
          <li><NuxtLink to="/products" class="hover:text-foreground">همه محصولات</NuxtLink></li>
          <li v-for="category in categories" :key="category.id">
            <NuxtLink :to="categoryPath(category.slug)" class="hover:text-foreground">
              {{ category.name }}
            </NuxtLink>
          </li>
        </ul>
      </nav>
      <nav aria-label="اطلاعات فروشگاه">
        <p class="font-bold">اطلاعات فروشگاه</p>
        <ul class="mt-2 grid gap-1 text-sm text-muted-foreground">
          <li><NuxtLink to="/about-us" class="hover:text-foreground">درباره ما</NuxtLink></li>
          <li><NuxtLink to="/contact-us" class="hover:text-foreground">تماس با ما</NuxtLink></li>
          <li><NuxtLink to="/faq" class="hover:text-foreground">سوالات متداول</NuxtLink></li>
          <li><NuxtLink to="/terms" class="hover:text-foreground">قوانین فروشگاه</NuxtLink></li>
          <li><NuxtLink to="/privacy" class="hover:text-foreground">سیاست حفظ حریم خصوصی</NuxtLink></li>
        </ul>
      </nav>
    </div>
    <div class="border-t py-4 text-center text-xs text-muted-foreground">
      © نوین‌کالر
    </div>
  </footer>
</template>
