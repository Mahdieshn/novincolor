import type { OrderStatus } from '~/types/api'

// The stages an order moves through, in order. A cancelled order is not on this path.
export const ORDER_STEPS: { status: OrderStatus; label: string }[] = [
  { status: 'pending_payment', label: 'در انتظار پرداخت' },
  { status: 'paid', label: 'پرداخت‌شده' },
  { status: 'processing', label: 'آماده‌سازی' },
  { status: 'shipped', label: 'ارسال‌شده' },
]
