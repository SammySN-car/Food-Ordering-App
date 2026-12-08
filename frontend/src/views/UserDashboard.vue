<script setup>
import AppShell from '@/components/AppShell.vue'

const links = [
  { to: '/dashboard', label: 'Menu', cart: true },
  { to: '/dashboard/orders', label: 'My orders' },
  { to: '/dashboard/summary', label: 'Spending' },
]
</script>

<template>
  <AppShell :links="links"><RouterView /></AppShell>
</template>
