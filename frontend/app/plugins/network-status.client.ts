// Tells the shopper when the connection drops or comes back, instead of leaving them with vague API errors.
export default defineNuxtPlugin((nuxtApp) => {
  const toast = useToast()
  const OFFLINE_MESSAGE = 'اتصال اینترنت قطع شد.'
  let offlineId = 0

  const goOffline = () => {
    // duration 0: stays until the connection returns (or the shopper closes it)
    offlineId = toast.warning(OFFLINE_MESSAGE, { duration: 0 })
  }
  const goOnline = () => {
    if (!offlineId) return
    toast.dismiss(offlineId)
    offlineId = 0
    toast.success('اتصال برقرار شد.')
  }

  nuxtApp.hook('app:mounted', () => {
    if (!navigator.onLine) goOffline()
    window.addEventListener('offline', goOffline)
    window.addEventListener('online', goOnline)
  })
})
