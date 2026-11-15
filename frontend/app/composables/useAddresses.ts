import type { Address, AddressInput } from '~/types/api'

// The signed-in customer's saved addresses. Shared by key, loaded on the client (needs the session cookie).
export function useAddresses() {
  const { api } = useApi()
  const addresses = useState<Address[]>('addresses', () => [])
  const loaded = useState('addresses:loaded', () => false)

  async function load() {
    try {
      addresses.value = await $fetch<Address[]>('/api/auth/addresses/')
    } catch {
      addresses.value = []
    }
    loaded.value = true
  }

  // Saved on the server; the newest address goes first, like the list endpoint.
  async function create(body: AddressInput) {
    const created = await api<Address>('/api/auth/addresses/', { method: 'POST', body })
    addresses.value = [created, ...addresses.value]
    return created
  }

  async function update(id: number, body: AddressInput) {
    const updated = await api<Address>(`/api/auth/addresses/${id}/`, { method: 'PATCH', body })
    addresses.value = addresses.value.map((a) => (a.id === id ? updated : a))
    return updated
  }

  async function remove(id: number) {
    await api(`/api/auth/addresses/${id}/`, { method: 'DELETE' })
    addresses.value = addresses.value.filter((a) => a.id !== id)
  }

  return { addresses, loaded, load, create, update, remove }
}
