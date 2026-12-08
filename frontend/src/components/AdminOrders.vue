<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import api, { errorMessage } from '@/api/client'
import { STATUSES, money, timeOf } from '@/session'

const orders = ref([])
const error = ref('')
const loading = ref(true)
const busyId = ref(null)
let poll = null

async function load() {
  try {
    const { data } = await api.get('/user/home')
    orders.value = data.all_orders
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    loading.value = false
  }
}
onMounted(() => {
  load()
  poll = setInterval(load, 8000) // new orders arrive on their own
})
onBeforeUnmount(() => clearInterval(poll))

const columns = computed(() => STATUSES.map((s) => ({
  ...s,
  // Active tickets oldest first (the kitchen works first in, first out); delivered newest first.
  orders: orders.value.filter((o) => o.status === s.key).sort((a, b) => (s.key === 'delivered' ? b.id - a.id : a.id - b.id)).slice(0, s.key === 'delivered' ? 8 : undefined),
  total: orders.value.filter((o) => o.status === s.key).length,
})))
const next = (status) => STATUSES[STATUSES.findIndex((s) => s.key === status) + 1]

async function advance(o) {
  const to = next(o.status)
  if (!to) return
  busyId.value = o.id
  error.value = ''
  try {
    await api.put(`/admin/orders/${o.id}/status`, { status: to.key })
    await load()
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    busyId.value = null
  }
}
const ACTION = { placed: 'Start cooking', preparing: 'Send out', out_for_delivery: 'Mark delivered' }
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <p class="eyebrow">The pass</p>
        <h1 class="page-title">Orders</h1>
        <p class="page-lead">Tickets move left to right. New orders appear on their own.</p>
      </div>
    </div>
    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading orders…</p>
    <div v-else class="rail">
      <section v-for="c in columns" :key="c.key" class="col" :class="`col-${c.key}`" :aria-labelledby="`col-${c.key}`">
        <h2 :id="`col-${c.key}`" class="col-title">{{ c.label }} <span class="mono">{{ c.total }}</span></h2>
        <p v-if="!c.orders.length" class="col-empty">None</p>
        <article v-for="o in c.orders" :key="o.id" class="ticket">
          <header class="t-head"><span class="mono">#{{ o.id }}</span><span class="mono muted">{{ timeOf(o.order_timestamp) }}</span></header>
          <p class="who">{{ o.customer_name }}</p>
          <ul class="t-items"><li v-for="(i, k) in o.items" :key="k"><b>{{ i.quantity }}</b> {{ i.menu_item_name }}</li></ul>
          <p class="t-addr muted">{{ o.delivery_address }}</p>
          <footer class="t-foot">
            <span class="mono">{{ money(o.total_amount) }}</span>
            <button v-if="next(o.status)" class="btn btn-primary btn-sm" type="button" :disabled="busyId === o.id" @click="advance(o)">{{ ACTION[o.status] }}</button>
            <span v-else-if="o.rating" class="stars">{{ '★'.repeat(o.rating) }}</span>
          </footer>
        </article>
        <p v-if="c.key === 'delivered' && c.total > c.orders.length" class="col-empty">and {{ c.total - c.orders.length }} earlier</p>
      </section>
    </div>
  </div>
</template>

<style scoped>
.rail { display: grid; grid-template-columns: repeat(4, minmax(220px, 1fr)); gap: 14px; overflow-x: auto; padding-bottom: 8px; align-items: start; }
.col { background: var(--surface-2); border-radius: var(--radius); padding: 12px; min-height: 200px; border-top: 4px solid var(--line-strong); }
.col-placed { border-top-color: var(--chili); }
.col-preparing, .col-out_for_delivery { border-top-color: var(--turmeric); }
.col-delivered { border-top-color: var(--leaf); }
.col-title { font-family: var(--display); font-weight: 800; font-size: 20px; text-transform: uppercase; margin: 0 0 10px; display: flex; justify-content: space-between; }
.col-title .mono { font-family: var(--mono); font-size: 14px; color: var(--muted); }
.col-empty { color: var(--faint); font-size: 13px; text-align: center; margin: 16px 0; }
.ticket {
  background: #fff; padding: 12px 12px 14px; margin-bottom: 10px; font-size: 14px;
  box-shadow: 0 1px 2px rgba(30, 27, 24, .12);
  border-top: 10px solid #fff; /* the clip at the top of a kitchen ticket */
  background-image: radial-gradient(circle at 50% -6px, var(--surface-2) 7px, transparent 8px);
}
.t-head { display: flex; justify-content: space-between; font-size: 13px; }
.who { font-weight: 800; margin: 4px 0 6px; }
.t-items { list-style: none; margin: 0; padding: 8px 0; border-top: 1px dashed var(--line-strong); border-bottom: 1px dashed var(--line-strong); }
.t-items li { padding: 2px 0; }
.t-items b { display: inline-block; min-width: 22px; font-family: var(--mono); }
.t-addr { font-size: 12px; margin: 8px 0; }
.t-foot { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.stars { color: var(--turmeric); }
</style>
