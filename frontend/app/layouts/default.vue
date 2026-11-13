<template>
  <div class="flex min-h-screen flex-col">
    <SiteHeader />
    <main class="mx-auto w-full max-w-7xl flex-1 px-4 py-4 sm:py-6">
      <slot />
    </main>
    <SiteFooter />
    <MobileNav />
    <!-- Keeps the footer clear of the fixed bottom tab bar on phones. -->
    <div class="h-[calc(4.5rem+env(safe-area-inset-bottom))] lg:hidden" aria-hidden="true" />
  </div>
</template>
