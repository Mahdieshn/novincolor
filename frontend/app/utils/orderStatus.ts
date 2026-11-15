// Badge colours for an order status, shared by the order list and the dashboard.
export const orderStatusClass: Record<string, string> = {
  pending_payment: 'bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300',
  paid: 'bg-green-100 text-green-800 dark:bg-green-500/20 dark:text-green-300',
  processing: 'bg-blue-100 text-blue-800 dark:bg-blue-500/20 dark:text-blue-300',
  shipped: 'bg-blue-100 text-blue-800 dark:bg-blue-500/20 dark:text-blue-300',
  delivered: 'bg-green-100 text-green-800 dark:bg-green-500/20 dark:text-green-300',
  cancelled: 'bg-red-100 text-red-800 dark:bg-red-500/20 dark:text-red-300',
}
