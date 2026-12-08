<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { cart, clearSession, session } from '@/session'

defineProps({ links: { type: Array, required: true } })
const role = session().role
const router = useRouter()
const count = computed(() => cart.lines.reduce((n, l) => n + l.quantity, 0))
const logout = () => {
  clearSession()
  router.push('/')
}
</script>

<template>
  <div>
    <header class="top">
      <div class="top-inner">
        <router-link :to="links[0].to" class="brand"><span class="dot" aria-hidden="true" />Kitchen Pass</router-link>
        <nav class="tabs" aria-label="Main">
          <router-link v-for="l in links" :key="l.to" :to="l.to" class="tab" exact-active-class="active">
            {{ l.label }}<span v-if="l.cart && count" class="badge" :aria-label="`${count} in cart`">{{ count }}</span>
          </router-link>
        </nav>
        <div class="who">
          <span class="role">{{ role === 'admin' ? 'Kitchen' : 'Customer' }}</span>
          <button type="button" class="btn btn-quiet btn-sm" @click="logout">Log out</button>
        </div>
      </div>
    </header>
    <main class="main"><slot /></main>
  </div>
</template>

<style scoped>
.top { background: var(--ink); color: #fff; border-bottom: 4px solid var(--chili); }
.top-inner { max-width: 1180px; margin: 0 auto; padding: 0 clamp(16px, 3vw, 32px); display: flex; align-items: center; gap: 24px; min-height: 60px; }
.brand { display: flex; align-items: center; gap: 10px; color: #fff; text-decoration: none; font-family: var(--display); font-weight: 800; font-size: 24px; text-transform: uppercase; letter-spacing: .02em; }
.dot { width: 18px; height: 18px; border-radius: 50%; background: var(--chili); box-shadow: 0 0 0 3px var(--ink), 0 0 0 5px var(--turmeric); }
.tabs { display: flex; gap: 2px; flex: 1; }
.tab { display: inline-flex; align-items: center; gap: 6px; padding: 8px 12px; border-radius: 6px; color: #cfc9c2; text-decoration: none; font-weight: 700; }
.tab:hover { color: #fff; }
.tab.active { color: var(--ink); background: var(--turmeric); }
.badge { min-width: 20px; height: 20px; padding: 0 6px; border-radius: 999px; background: var(--chili); color: #fff; font-size: 12px; display: inline-grid; place-items: center; }
.who { display: flex; align-items: center; gap: 6px; }
.role { font-family: var(--mono); font-size: 11px; text-transform: uppercase; letter-spacing: .06em; color: #a29b93; }
.who .btn-quiet { color: #cfc9c2; }
.who .btn-quiet:hover { color: #fff; }
.main { max-width: 1180px; margin: 0 auto; padding: 32px clamp(16px, 3vw, 32px) 64px; min-width: 0; }
@media (max-width: 720px) {
  .top-inner { flex-wrap: wrap; gap: 0 12px; padding-top: 10px; padding-bottom: 8px; }
  .brand { flex: 1; }
  .tabs { order: 3; flex-basis: 100%; overflow-x: auto; padding-top: 6px; }
  .role { display: none; }
}
</style>
