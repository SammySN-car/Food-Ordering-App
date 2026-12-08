<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import api, { errorMessage } from '@/api/client'
import { money, timeOf } from '@/session'
import StatusTrack from './StatusTrack.vue'

const orders = ref([])
const error = ref('')
const notice = ref(useRoute().query.placed ? 'Order placed. The kitchen has it.' : '')
const loading = ref(true)
const rating = ref(null) // { order_id, rating, review_text }
const exportState = ref('idle')
const exportUrl = ref('')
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
  // Follow live orders without a refresh.
  poll = setInterval(() => { if (live.value.length) load() }, 5000)
})
onBeforeUnmount(() => clearInterval(poll))

const live = computed(() => orders.value.filter((o) => o.status !== 'delivered'))
const past = computed(() => orders.value.filter((o) => o.status === 'delivered'))

async function sendRating() {
  error.value = ''
  try {
    await api.post('/user/add_rating', rating.value)
    notice.value = 'Thanks for rating your order.'
    rating.value = null
    await load()
  } catch (err) {
    error.value = errorMessage(err)
  }
}

async function exportCsv() {
  exportState.value = 'working'
  try {
    const { data } = await api.get('/user/export_csv')
    const res = await api.get(`/user/export_csv/${data.file_name}`, { responseType: 'blob' })
    exportUrl.value = URL.createObjectURL(res.data)
    exportState.value = 'ready'
  } catch {
    exportState.value = 'failed'
  }
}
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <p class="eyebrow">Orders</p>
        <h1 class="page-title">My orders</h1>
      </div>
      <div class="actions">
        <button v-if="exportState !== 'ready'" class="btn btn-secondary" type="button" :disabled="exportState === 'working'" @click="exportCsv">
          {{ exportState === 'working' ? 'Preparing CSV…' : 'Export history (CSV)' }}
        </button>
        <a v-else :href="exportUrl" download="order-history.csv" class="btn btn-primary">Download CSV</a>
      </div>
    </div>
    <p v-if="exportState === 'failed'" class="notice notice-error">The export failed. Try again.</p>
    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
    <p v-if="notice" class="notice notice-ok" role="status">{{ notice }}</p>

    <p v-if="loading" class="muted">Loading your orders…</p>
    <div v-else-if="!orders.length" class="panel empty">
      <strong>No orders yet</strong>
      <router-link to="/dashboard" class="btn btn-primary" style="margin-top: 12px">See the menu</router-link>
    </div>

    <section v-if="live.length" class="live">
      <h2 class="section-title">On its way</h2>
      <article v-for="o in live" :key="o.id" class="panel order">
        <header class="order-head">
          <div><p class="eyebrow">Order #{{ o.id }} · {{ timeOf(o.order_timestamp) }}</p><strong>{{ o.items.map((i) => `${i.quantity} × ${i.menu_item_name}`).join(', ') }}</strong></div>
          <span class="mono total">{{ money(o.total_amount) }}</span>
        </header>
        <StatusTrack :status="o.status" />
        <p class="muted addr">To {{ o.delivery_address }}</p>
      </article>
    </section>

    <section v-if="past.length">
      <h2 class="section-title">Delivered</h2>
      <div class="panel table-wrap">
        <table class="table stack">
          <thead><tr><th>Order</th><th>Items</th><th>Delivered</th><th>Total</th><th>Rating</th></tr></thead>
          <tbody>
            <template v-for="o in past" :key="o.id">
              <tr>
                <td class="mono" data-label="Order">#{{ o.id }}</td>
                <td data-label="Items">{{ o.items.map((i) => `${i.quantity} × ${i.menu_item_name}`).join(', ') }}</td>
                <td class="mono" data-label="Delivered">{{ timeOf(o.delivery_timestamp) }}</td>
                <td class="mono" data-label="Total">{{ money(o.total_amount) }}</td>
                <td data-label="Rating">
                  <span v-if="o.rating" class="stars" :aria-label="`${o.rating} out of 5`">{{ '★'.repeat(o.rating) }}<span class="dim">{{ '★'.repeat(5 - o.rating) }}</span></span>
                  <button v-else class="btn btn-secondary btn-sm" type="button" @click="rating = { order_id: o.id, rating: 5, review_text: '' }">Rate</button>
                </td>
              </tr>
              <tr v-if="rating?.order_id === o.id">
                <td colspan="5">
                  <form class="rate" @submit.prevent="sendRating">
                    <fieldset class="star-pick">
                      <legend class="field-label">How was order #{{ o.id }}?</legend>
                      <label v-for="n in 5" :key="n" :class="{ on: n <= rating.rating }">
                        <input v-model.number="rating.rating" type="radio" :value="n" class="sr-only" />
                        <span aria-hidden="true">★</span><span class="sr-only">{{ n }} stars</span>
                      </label>
                    </fieldset>
                    <input v-model.trim="rating.review_text" class="input" placeholder="Anything the kitchen should know? (optional)" />
                    <button class="btn btn-primary btn-sm" type="submit">Send rating</button>
                    <button class="btn btn-quiet btn-sm" type="button" @click="rating = null">Cancel</button>
                  </form>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<style scoped>
.live { margin-bottom: 28px; }
.order + .order { margin-top: 12px; }
.order-head { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 18px; }
.total { font-size: 18px; font-weight: 500; }
.addr { margin: 14px 0 0; font-size: 14px; }
.stars { color: var(--turmeric); letter-spacing: 2px; }
.stars .dim { color: var(--line-strong); }
.rate { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.rate .input { flex: 1 1 240px; }
.star-pick { border: 0; padding: 0; margin: 0; display: flex; align-items: center; gap: 2px; }
.star-pick legend { float: left; margin-right: 8px; }
.star-pick label { cursor: pointer; font-size: 24px; color: var(--line-strong); line-height: 1; }
.star-pick label.on { color: var(--turmeric); }
.star-pick label:has(input:focus-visible) { outline: 3px solid var(--turmeric); border-radius: 4px; }
@media (max-width: 640px) {
  .stack thead { display: none; }
  .stack, .stack tbody, .stack tr, .stack td { display: block; width: 100%; }
  .stack tr { padding: 10px 0; border-bottom: 1px solid var(--line); }
  .stack td { border: 0; padding: 4px 0; display: flex; justify-content: space-between; gap: 16px; text-align: right; }
  .stack td::before { content: attr(data-label); font-family: var(--body); font-size: 12px; font-weight: 700; text-transform: uppercase; color: var(--muted); text-align: left; }
  .stack td[colspan] { display: block; text-align: left; }
  .stack td[colspan]::before { content: none; }
}
</style>
