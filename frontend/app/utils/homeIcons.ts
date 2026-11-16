import { SearchCheck, PackageCheck, CreditCard, MessagesSquare, Droplets, Sparkles, Paintbrush } from '@lucide/vue'

const icons: Record<string, typeof Sparkles> = {
  search: SearchCheck, package: PackageCheck, credit: CreditCard, message: MessagesSquare,
  droplets: Droplets, sparkles: Sparkles, paint: Paintbrush,
}
export function homeIcon(name: string) { return icons[name] || Sparkles }
