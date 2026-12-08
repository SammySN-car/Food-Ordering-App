<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api, { errorMessage } from '@/api/client'
import { CATEGORIES, cart, money } from '@/session'

const items = ref([])
const error = ref('')
const loading = ref(true)
const busy = ref(false)
const address = ref(localStorage.getItem('last_address') || '')
const router = useRouter()

onMounted(async () => {
  try {
    const { data } = await api.get('/admin/home')
    items.value = data.all_items
    // Drop cart lines for dishes that were removed or switched off since.
    cart.lines = cart.lines.filter((l) => data.all_items.some((i) => i.id === l.menu_item_id && i.is_available))
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    loading.value = false
  }
})

const sections = computed(() => CATEGORIES
  .map((c) => ({ ...c, items: items.value.filter((i) => i.category === c.key) }))
  .filter((s) => s.items.length))

const qty = (id) => cart.lines.find((l) => l.menu_item_id === id)?.quantity || 0
function change(item, delta) {
  const line = cart.lines.find((l) => l.menu_item_id === item.id)
  if (line) {
    line.quantity = Math.min(20, line.quantity + delta)
    if (line.quantity <= 0) cart.lines = cart.lines.filter((l) => l !== line)
  } else if (delta > 0) {
    cart.lines.push({ menu_item_id: item.id, name: item.name, price: item.price, quantity: 1 })
  }
}
const total = computed(() => cart.lines.reduce((n, l) => n + l.price * l.quantity, 0))
const count = computed(() => cart.lines.reduce((n, l) => n + l.quantity, 0))

async function order() {
  error.value = ''
  busy.value = true
  try {
    await api.post('/orders', { items: cart.lines.map(({ menu_item_id, quantity }) => ({ menu_item_id, quantity })), delivery_address: address.value })
    try { localStorage.setItem('last_address', address.value) } catch { /* ignore */ }
    cart.lines = []
    router.push({ name: 'user_orders', query: { placed: '1' } })
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <p class="eyebrow">Today's menu</p>
        <h1 class="page-title">What'll it be?</h1>
      </div>
      <nav class="jump" aria-label="Menu sections">
        <a v-for="s in sections" :key="s.key" :href="`#${s.key}`">{{ s.label }}</a>
      </nav>
    </div>
    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>

    <div class="layout">
      <div>
        <p v-if="loading" class="muted">Loading the menu…</p>
        <div v-else-if="!sections.length" class="panel empty"><strong>The menu is empty</strong>The kitchen hasn't added dishes yet.</div>
        <section v-for="s in sections" :id="s.key" :key="s.key" class="panel menu-section">
          <h2 class="section-title">{{ s.label }}</h2>
          <ul class="dishes">
            <li v-for="item in s.items" :key="item.id" class="dish" :class="{ off: !item.is_available }">
              <img v-if="item.image_url" :src="item.image_url" alt="" class="photo" loading="lazy" />
              <div class="dish-main">
                <div class="dish-line">
                  <strong>{{ item.name }}</strong>
                  <i aria-hidden="true" />
                  <span class="mono price">{{ money(item.price) }}</span>
                </div>
                <p v-if="item.description" class="muted desc">{{ item.description }}</p>
                <p v-if="!item.is_available" class="tag tag-off">Not available today</p>
              </div>
              <div v-if="item.is_available" class="stepper" :aria-label="`${item.name} quantity`">
                <template v-if="qty(item.id)">
                  <button type="button" :aria-label="`One less ${item.name}`" @click="change(item, -1)">−</button>
                  <span class="mono" aria-live="polite">{{ qty(item.id) }}</span>
                  <button type="button" :aria-label="`One more ${item.name}`" @click="change(item, 1)">+</button>
                </template>
                <button v-else type="button" class="add" @click="change(item, 1)">Add</button>
              </div>
            </li>
          </ul>
        </section>
      </div>

      <aside class="receipt" aria-labelledby="receipt-title">
        <h2 id="receipt-title" class="receipt-title">Your order</h2>
        <p v-if="!cart.lines.length" class="receipt-empty">Nothing yet. Add dishes from the menu.</p>
        <template v-else>
          <ul class="lines">
            <li v-for="l in cart.lines" :key="l.menu_item_id"><span>{{ l.quantity }} × {{ l.name }}</span><span>{{ money(l.price * l.quantity) }}</span></li>
          </ul>
          <p class="total"><span>Total · {{ count }} {{ count === 1 ? 'item' : 'items' }}</span><span>{{ money(total) }}</span></p>
          <form @submit.prevent="order">
            <label class="field">
              <span class="field-label">Deliver to</span>
              <input v-model.trim="address" class="input" autocomplete="street-address" required placeholder="House, street, area" />
            </label>
            <button class="btn btn-primary btn-block place" type="submit" :disabled="busy || !address">{{ busy ? 'Sending to the kitchen…' : `Place order · ${money(total)}` }}</button>
          </form>
        </template>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.jump { display: flex; flex-wrap: wrap; gap: 6px; }
.jump a { padding: 6px 12px; border: 1px solid var(--line-strong); border-radius: 999px; color: var(--ink); text-decoration: none; font-weight: 700; font-size: 13px; background: var(--surface); }
.jump a:hover { border-color: var(--ink); }
.layout { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 20px; align-items: start; }
.menu-section { scroll-margin-top: 16px; }
.menu-section + .menu-section { margin-top: 16px; }
.dishes { list-style: none; margin: 0; padding: 0; }
.dish { display: flex; align-items: center; gap: 14px; padding: 14px 0; border-top: 1px solid var(--line); }
.dish:first-child { border-top: 0; padding-top: 0; }
.dish.off { opacity: .55; }
.photo { width: 64px; height: 64px; object-fit: cover; border-radius: 10px; flex: none; }
.dish-main { flex: 1; min-width: 0; }
.dish-line { display: flex; align-items: baseline; gap: 8px; font-size: 16px; }
.dish-line i { flex: 1; border-bottom: 2px dotted var(--line-strong); min-width: 16px; transform: translateY(-4px); }
.price { font-weight: 500; }
.desc { margin: 2px 0 0; font-size: 14px; }
.dish .tag { margin: 6px 0 0; }
.stepper { flex: none; display: flex; align-items: center; gap: 8px; min-width: 104px; justify-content: flex-end; }
.stepper button { width: 34px; height: 34px; border-radius: 8px; border: 1px solid var(--line-strong); background: var(--surface); font-size: 18px; font-weight: 700; cursor: pointer; }
.stepper button:hover { border-color: var(--chili); color: var(--chili); }
.stepper .add { width: auto; padding: 0 16px; font-size: 14px; background: var(--chili); color: #fff; border-color: var(--chili); }
.stepper .add:hover { background: var(--chili-hover); color: #fff; }
.receipt {
  position: sticky; top: 16px;
  background: #fff; padding: 20px 20px 30px; font-family: var(--mono); font-size: 14px;
  box-shadow: 0 1px 0 var(--line), 0 10px 30px rgba(30, 27, 24, .08);
  /* torn paper along the bottom */
  -webkit-mask: conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) 50% / 16px 100%;
          mask: conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) 50% / 16px 100%;
}
.receipt-title { font-family: var(--display); font-weight: 800; font-size: 22px; text-transform: uppercase; text-align: center; margin: 0 0 12px; padding-bottom: 10px; border-bottom: 1px dashed var(--line-strong); }
.receipt-empty { color: var(--muted); text-align: center; margin: 16px 0; }
.lines { list-style: none; margin: 0; padding: 0; }
.lines li { display: flex; justify-content: space-between; gap: 10px; padding: 4px 0; }
.total { display: flex; justify-content: space-between; font-weight: 500; font-size: 16px; padding: 10px 0; margin: 10px 0 14px; border-top: 1px dashed var(--line-strong); border-bottom: 1px dashed var(--line-strong); }
.receipt .field-label { font-family: var(--body); }
.receipt .input { font-family: var(--body); }
.place { margin-top: 12px; font-family: var(--body); }
@media (max-width: 900px) {
  .layout { grid-template-columns: 1fr; }
  .receipt { position: static; order: -1; }
}
</style>
