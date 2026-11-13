<script setup lang="ts">
const { data: categories } = await useCategories()
</script>

<template>
  <footer class="mt-8 border-t bg-muted/40">
    <div class="mx-auto grid w-full max-w-7xl gap-6 px-4 py-8 sm:grid-cols-2">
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
    </div>
    <div class="border-t py-4 text-center text-xs text-muted-foreground">
      © نوین‌کالر
    </div>
  </footer>
</template>
