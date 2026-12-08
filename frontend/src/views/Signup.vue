<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import api, { errorMessage } from '@/api/client'
import AuthLayout from '@/components/AuthLayout.vue'

const form = ref({ full_name: '', email_id: '', password: '', phone: '', address: '', pincode: '' })
const error = ref('')
const busy = ref(false)
const router = useRouter()

const register = async () => {
  error.value = ''
  if (!/^\d{6}$/.test(form.value.pincode)) {
    error.value = 'Enter a 6-digit pincode.'
    return
  }
  busy.value = true
  try {
    await api.post('/register', { ...form.value, pincode: Number(form.value.pincode) })
    router.push({ name: 'login', query: { registered: '1' } })
  } catch (err) {
    error.value = err.response?.status === 409 ? 'An account with this email already exists.' : errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AuthLayout title="Create an account" lead="Your address becomes the default for deliveries.">
    <form class="stack-form" @submit.prevent="register">
      <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
      <label class="field"><span class="field-label">Full name</span><input v-model.trim="form.full_name" class="input" autocomplete="name" required /></label>
      <label class="field"><span class="field-label">Email</span><input v-model.trim="form.email_id" class="input" type="email" autocomplete="email" required /></label>
      <label class="field"><span class="field-label">Phone <span class="muted">(optional)</span></span><input v-model.trim="form.phone" class="input" type="tel" autocomplete="tel" /></label>
      <label class="field"><span class="field-label">Password</span><input v-model="form.password" class="input" type="password" autocomplete="new-password" minlength="4" required /></label>
      <label class="field"><span class="field-label">Delivery address</span><input v-model.trim="form.address" class="input" autocomplete="street-address" required /></label>
      <label class="field"><span class="field-label">Pincode</span><input v-model.trim="form.pincode" class="input mono" inputmode="numeric" maxlength="6" autocomplete="postal-code" required /></label>
      <button class="btn btn-primary btn-block" type="submit" :disabled="busy">{{ busy ? 'Creating…' : 'Create account' }}</button>
    </form>
    <p class="muted" style="margin-top: 20px">Already have an account? <router-link to="/">Sign in</router-link></p>
  </AuthLayout>
</template>
