<script setup>
import { computed, onMounted, ref } from 'vue'
import api, { errorMessage } from '@/api/client'
import { CATEGORIES, categoryLabel, money } from '@/session'

const blank = () => ({ id: null, name: '', category: 'starters', price: '', description: '', image_url: '' })
const items = ref([])
const form = ref(null)
const error = ref('')
const formError = ref('')
const notice = ref('')
const busy = ref(false)
const confirmId = ref(null)

async function load() {
  try {
    const { data } = await api.get('/admin/home')
    items.value = data.all_items
  } catch (err) {
    error.value = errorMessage(err)
  }
}
onMounted(load)

function openForm(item) {
  form.value = item ? { ...item } : blank()
  formError.value = ''
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
async function save() {
  busy.value = true
  formError.value = ''
  try {
    const editing = form.value.id
    if (editing) await api.put(`/admin/edit_lot/${form.value.id}`, form.value)
    else await api.post('/admin/add_lot', form.value)
    notice.value = editing ? `Saved ${form.value.name}.` : `${form.value.name} is on the menu.`
    form.value = null
    await load()
  } catch (err) {
    formError.value = errorMessage(err)
  } finally {
    busy.value = false
  }
}
async function toggle(item) {
  try {
    await api.put(`/admin/toggle_availability/${item.id}`, {})
    await load()
  } catch (err) {
    error.value = errorMessage(err)
  }
}
async function remove(item) {
  try {
    await api.delete(`/admin/delete_lot/${item.id}`)
    notice.value = `Removed ${item.name}.`
    confirmId.value = null
    await load()
  } catch (err) {
    error.value = err.response?.status === 409 ? `${item.name} is in orders that aren't delivered yet. Switch it off instead.` : errorMessage(err)
    confirmId.value = null
  }
}
const sections = computed(() => CATEGORIES.map((c) => ({ ...c, items: items.value.filter((i) => i.category === c.key) })).filter((s) => s.items.length))
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <p class="eyebrow">Kitchen</p>
        <h1 class="page-title">Menu</h1>
        <p class="page-lead">Switch a dish off when you run out; it stays on the menu, greyed out.</p>
      </div>
      <button v-if="!form" class="btn btn-primary" type="button" @click="openForm(null)">Add a dish</button>
    </div>
    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
    <p v-if="notice" class="notice notice-ok" role="status">{{ notice }}</p>

    <form v-if="form" class="panel dish-form" @submit.prevent="save">
      <h2 class="section-title">{{ form.id ? `Edit ${form.name}` : 'New dish' }}</h2>
      <p v-if="formError" class="notice notice-error" role="alert">{{ formError }}</p>
      <div class="form-grid">
        <label class="field"><span class="field-label">Name</span><input v-model.trim="form.name" class="input" required /></label>
        <label class="field">
          <span class="field-label">Course</span>
          <select v-model="form.category" class="select"><option v-for="c in CATEGORIES" :key="c.key" :value="c.key">{{ c.label }}</option></select>
        </label>
        <label class="field"><span class="field-label">Price ($)</span><input v-model.number="form.price" class="input" type="number" min="1" required /></label>
        <label class="field wide"><span class="field-label">Description</span><textarea v-model.trim="form.description" class="textarea" rows="2" /></label>
        <label class="field wide"><span class="field-label">Photo URL <span class="muted">(optional)</span></span><input v-model.trim="form.image_url" class="input" type="url" /></label>
      </div>
      <div class="actions" style="margin-top: 18px">
        <button class="btn btn-primary" type="submit" :disabled="busy">{{ busy ? 'Saving…' : form.id ? 'Save dish' : 'Add to menu' }}</button>
        <button class="btn btn-secondary" type="button" @click="form = null">Cancel</button>
      </div>
    </form>

    <div v-if="!items.length && !form" class="panel empty"><strong>No dishes yet</strong>Add the first one.</div>
    <section v-for="s in sections" :key="s.key" class="panel group">
      <h2 class="section-title">{{ s.label }}</h2>
      <ul class="rows">
        <li v-for="i in s.items" :key="i.id" :class="{ off: !i.is_available }">
          <img v-if="i.image_url" :src="i.image_url" alt="" class="photo" loading="lazy" />
          <div class="info"><strong>{{ i.name }}</strong><span class="muted">{{ i.description }}</span></div>
          <span class="mono">{{ money(i.price) }}</span>
          <label class="switch">
            <input type="checkbox" :checked="!!i.is_available" @change="toggle(i)" />
            <span>{{ i.is_available ? 'On' : 'Off' }}</span>
          </label>
          <div class="act">
            <button class="btn btn-secondary btn-sm" type="button" @click="openForm(i)">Edit</button>
            <template v-if="confirmId === i.id">
              <button class="btn btn-primary btn-sm" type="button" @click="remove(i)">Remove</button>
              <button class="btn btn-quiet btn-sm" type="button" @click="confirmId = null">Keep</button>
            </template>
            <button v-else class="btn btn-quiet btn-sm" type="button" @click="confirmId = i.id">Remove</button>
          </div>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.dish-form, .group + .group { margin-top: 0; margin-bottom: 16px; }
.group { margin-bottom: 16px; }
.rows { list-style: none; margin: 0; padding: 0; }
.rows li { display: grid; grid-template-columns: auto 1fr auto auto auto; align-items: center; gap: 14px; padding: 12px 0; border-top: 1px solid var(--line); }
.rows li:first-child { border-top: 0; }
.rows li:not(:has(.photo)) { grid-template-columns: 1fr auto auto auto; }
.rows li.off .info, .rows li.off .mono { opacity: .5; }
.photo { width: 48px; height: 48px; object-fit: cover; border-radius: 8px; }
.info { display: flex; flex-direction: column; min-width: 0; }
.info .muted { font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.switch { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 700; cursor: pointer; }
.switch input { accent-color: var(--leaf); width: 18px; height: 18px; }
.act { display: flex; gap: 6px; justify-content: flex-end; }
@media (max-width: 640px) {
  .rows li, .rows li:not(:has(.photo)) { grid-template-columns: 1fr auto; }
  .photo { display: none; }
  .act { grid-column: 1 / -1; justify-content: flex-start; }
}
</style>
