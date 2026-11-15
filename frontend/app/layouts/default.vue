<template>
  <div class="flex min-h-screen flex-col">
    <SiteHeader />
    <main class="mx-auto w-full max-w-7xl flex-1 px-4 py-4 sm:py-6">
      <slot />
    </main>
    <SiteFooter />
    <MobileNav />
  </div>
</template>
