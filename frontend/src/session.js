import { reactive, watch } from 'vue'

const KEYS = ['token', 'role', 'id', 'file_name', 'cart']

export function session() {
  return { token: localStorage.getItem('token'), role: localStorage.getItem('role'), id: localStorage.getItem('id') }
}
export function saveSession({ token, role, id }) {
  localStorage.setItem('token', token)
  localStorage.setItem('role', role)
  localStorage.setItem('id', id)
}
export function clearSession() {
  KEYS.forEach((k) => localStorage.removeItem(k))
  cart.lines = []
}
export function homeFor(role) {
  return role === 'admin' ? '/admin' : '/dashboard'
}

export const money = (v) => `$${Number(v || 0).toLocaleString()}`
export const CATEGORIES = [
  { key: 'starters', label: 'Starters' },
  { key: 'main_course', label: 'Mains' },
  { key: 'desserts', label: 'Desserts' },
  { key: 'beverages', label: 'Drinks' },
]
export const categoryLabel = (key) => CATEGORIES.find((c) => c.key === key)?.label || key
export const STATUSES = [
  { key: 'placed', label: 'Placed' },
  { key: 'preparing', label: 'Cooking' },
  { key: 'out_for_delivery', label: 'On the way' },
  { key: 'delivered', label: 'Delivered' },
]
export const statusLabel = (key) => STATUSES.find((s) => s.key === key)?.label || key

export function timeOf(stamp) {
  if (!stamp) return '—'
  const d = new Date(stamp.replace(' ', 'T'))
  return Number.isNaN(d.getTime()) ? stamp : d.toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

// The cart survives page changes and reloads.
function loadCart() {
  try {
    return JSON.parse(localStorage.getItem('cart') || '[]')
  } catch {
    return []
  }
}
export const cart = reactive({ lines: loadCart() })
watch(() => cart.lines, (lines) => {
  try {
    localStorage.setItem('cart', JSON.stringify(lines))
  } catch {
    /* storage unavailable */
  }
}, { deep: true })
