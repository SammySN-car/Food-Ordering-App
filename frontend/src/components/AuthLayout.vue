<script setup>
defineProps({ title: { type: String, required: true }, lead: { type: String, default: '' } })
const board = [['Paneer tikka', 220], ['Dal makhani', 260], ['Masala dosa', 180], ['Gulab jamun', 120], ['Cold coffee', 140]]
</script>

<template>
  <div class="auth">
    <aside class="art" aria-hidden="true">
      <div class="brand"><span class="dot" />Kitchen Pass</div>
      <div>
        <p class="big">Order from<br />the menu.<br />Watch it cook.</p>
        <ul class="board">
          <li v-for="[name, price] in board" :key="name"><span>{{ name }}</span><i /><span class="mono">${{ price }}</span></li>
        </ul>
      </div>
    </aside>
    <main class="form-side">
      <div class="card">
        <h1 class="page-title">{{ title }}</h1>
        <p v-if="lead" class="page-lead">{{ lead }}</p>
        <slot />
      </div>
    </main>
  </div>
</template>

<style scoped>
.auth { min-height: 100vh; display: grid; grid-template-columns: 5fr 6fr; }
.art { background: var(--ink); color: #fff; padding: 32px clamp(24px, 4vw, 56px); display: flex; flex-direction: column; justify-content: space-between; gap: 32px; border-right: 6px solid var(--chili); }
.brand { display: flex; align-items: center; gap: 10px; font-family: var(--display); font-weight: 800; font-size: 24px; text-transform: uppercase; }
.dot { width: 18px; height: 18px; border-radius: 50%; background: var(--chili); box-shadow: 0 0 0 3px var(--ink), 0 0 0 5px var(--turmeric); }
.big { font-family: var(--display); font-weight: 800; font-size: clamp(44px, 5vw, 72px); line-height: .92; text-transform: uppercase; margin: 0 0 28px; }
.board { list-style: none; padding: 0; margin: 0; max-width: 360px; font-size: 16px; }
.board li { display: flex; align-items: baseline; gap: 8px; padding: 6px 0; }
.board i { flex: 1; border-bottom: 2px dotted #6d655e; }
.board .mono { color: var(--turmeric); }
.form-side { display: grid; place-items: center; padding: 40px 16px; }
.card { width: 100%; max-width: 420px; }
.card :deep(form) { margin-top: 24px; }
@media (max-width: 820px) {
  .auth { grid-template-columns: 1fr; }
  .art { padding: 18px 16px; border-right: 0; border-bottom: 6px solid var(--chili); }
  .art > div:last-child { display: none; }
  .form-side { place-items: start center; padding-top: 28px; }
}
</style>
