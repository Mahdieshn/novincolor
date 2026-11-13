// Old WordPress addresses that moved. A permanent (301) redirect keeps links and Google's index working.
// Persian paths arrive percent-encoded, so compare the decoded form.
const redirects: Record<string, string> = {
  '/سیاست-حفظ-حریم-خصوصی': '/privacy',
}

export default defineEventHandler((event) => {
  let path: string
  try {
    path = decodeURIComponent(getRequestURL(event).pathname).replace(/\/+$/, '')
  } catch {
    return // malformed encoding: let the router answer
  }
  const target = redirects[path]
  if (target) return sendRedirect(event, target, 301)
})
