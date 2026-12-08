<script setup>
import AppShell from '@/components/AppShell.vue'

const links = [
  { to: '/admin', label: 'Orders' },
  { to: '/admin/menu', label: 'Menu' },
  { to: '/admin/summary', label: 'Sales' },
]
</script>

<template>
  <AppShell :links="links"><RouterView /></AppShell>
</template>
