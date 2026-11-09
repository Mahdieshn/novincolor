<script setup lang="ts">
useHead({
  htmlAttrs: { lang: 'fa', dir: 'rtl' },
  titleTemplate: (title) => (title ? `${title} | نوین‌کالر` : 'نوین‌کالر'),
})

const { user } = useAuth()
</script>

<template>
  <div class="layout">
    <header>
      <NuxtLink to="/">نوین‌کالر</NuxtLink>
      <NuxtLink v-if="user" to="/account">{{ user.first_name || 'حساب من' }}</NuxtLink>
      <NuxtLink v-else to="/login">ورود / ثبت‌نام</NuxtLink>
    </header>
    <main>
      <NuxtPage />
    </main>
  </div>
</template>

<style>
body {
  margin: 0;
  font-family: Tahoma, system-ui, sans-serif;
  line-height: 1.7;
}
.layout > header {
  display: flex;
  justify-content: space-between;
  padding: 0.75rem 1.25rem;
  border-bottom: 1px solid #ddd;
}
.layout > main {
  padding: 1.25rem;
}
.auth-card {
  max-width: 24rem;
  margin: 2rem auto;
}
.auth-card form {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}
.auth-card input {
  padding: 0.6rem;
  font-size: 1rem;
}
.auth-card button {
  padding: 0.6rem;
  font-size: 1rem;
  cursor: pointer;
}
.auth-card .row {
  display: flex;
  justify-content: space-between;
}
.auth-card button.link {
  border: 0;
  background: none;
  color: #1a56db;
  padding: 0;
}
.auth-card button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.error {
  color: #b42318;
}
.ok {
  color: #067647;
}
</style>
