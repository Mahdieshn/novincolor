import type { CheckoutRequest, CheckoutResponse, OrderDetail, PaymentGateway, PayResponse } from '~/types/api'

// A guest reads their order with the one-time access_token returned by checkout. It is kept in
// sessionStorage (never a cookie, never an indexed URL) until payment finishes.
const tokenKey = (number: string) => `novincolor:order-token:${number}`

export function storeOrderToken(number: string, token: string) {
  try {
    sessionStorage.setItem(tokenKey(number), token)
  } catch {
    // storage blocked: the guest can still pay in this page session
  }
}

export function readOrderToken(number: string): string {
  try {
    return sessionStorage.getItem(tokenKey(number)) ?? ''
  } catch {
    return ''
  }
}

// DRF errors are nested (`{customer: {phone: [...]}}`); flatten to `{ 'customer.phone': 'message' }`.
export function flattenFieldErrors(data: unknown, prefix = ''): Record<string, string> {
  const out: Record<string, string> = {}
  if (!data || typeof data !== 'object' || Array.isArray(data)) return out
  for (const [key, value] of Object.entries(data)) {
    const path = prefix ? `${prefix}.${key}` : key
    if (typeof value === 'string') out[path] = value
    else if (Array.isArray(value) && value.every((v) => typeof v === 'string') && value.length) out[path] = value.join(' ')
    else if (value && typeof value === 'object' && !Array.isArray(value)) Object.assign(out, flattenFieldErrors(value, path))
  }
  return out
}

export function useOrders() {
  const { api } = useApi()

  const checkout = (body: CheckoutRequest) =>
    api<CheckoutResponse>('/api/checkout/', { method: 'POST', body })

  // Client side: sends the session cookie for the owner, or `token` for a guest.
  const fetchOrder = (number: string, token?: string) =>
    $fetch<OrderDetail>(`/api/orders/${encodeURIComponent(number)}/`, { query: token ? { token } : undefined })

  const fetchPaymentGateways = () => $fetch<PaymentGateway[]>('/api/payments/gateways/')

  const cancelOrder = (number: string, token?: string) =>
    api<OrderDetail>(`/api/orders/${encodeURIComponent(number)}/cancel/`, {
      method: 'POST',
      body: { access_token: token },
    })

  const pay = (number: string, gateway?: string, token?: string) =>
    api<PayResponse>(`/api/orders/${encodeURIComponent(number)}/pay/`, {
      method: 'POST',
      body: { gateway, access_token: token },
    })

  // Banks differ: a GET redirect, or a POST form with hidden fields.
  function redirectToGateway(payment: PayResponse) {
    // The dev gateway returns a relative URL (/api/payments/dev-bank/...), real banks absolute ones.
    const target = new URL(payment.url, window.location.origin)
    if (target.protocol !== 'https:' && target.protocol !== 'http:') throw new Error('invalid gateway url')
    if (payment.method === 'GET') {
      window.location.href = target.toString()
      return
    }
    const form = document.createElement('form')
    form.method = 'POST'
    form.action = target.toString()
    for (const [name, value] of Object.entries(payment.fields ?? {})) {
      const input = document.createElement('input')
      input.type = 'hidden'
      input.name = name
      input.value = value
      form.appendChild(input)
    }
    document.body.appendChild(form)
    form.submit()
  }

  return { checkout, fetchOrder, fetchPaymentGateways, cancelOrder, pay, redirectToGateway }
}
