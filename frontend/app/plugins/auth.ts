// Load the current user once per page request on the server; the client reuses it
// from the SSR payload (useState), so there is no flash of "logged out".
export default defineNuxtPlugin(async () => {
  if (import.meta.server) {
    await useAuth().fetchUser()
  }
})
