<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { BarController, BarElement, CategoryScale, Chart, LinearScale, Tooltip } from 'chart.js'
import api, { errorMessage } from '@/api/client'
import { categoryLabel, money } from '@/session'

Chart.register(BarController, BarElement, CategoryScale, LinearScale, Tooltip)
const canvas = ref(null)
const data = ref(null)
const error = ref('')
let chart = null
const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim()

onMounted(async () => {
  try {
    const res = await api.get('/user/summary')
    data.value = res.data
    if (!res.data.spending_data.length) return
    await nextTick()
    const font = { family: css('--body'), size: 12 }
    chart = new Chart(canvas.value, {
      type: 'bar',
      data: {
        labels: res.data.spending_data.map((s) => categoryLabel(s.category)),
        datasets: [{ data: res.data.spending_data.map((s) => s.amount), backgroundColor: css('--chili'), borderRadius: 4, maxBarThickness: 48 }],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        animation: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? false : { duration: 300 },
        plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => money(c.raw) } } },
        scales: {
          y: { beginAtZero: true, ticks: { color: css('--muted'), font, callback: money }, grid: { color: css('--line') } },
          x: { ticks: { color: css('--muted'), font }, grid: { display: false } },
        },
      },
    })
  } catch (err) {
    error.value = errorMessage(err)
  }
})
onBeforeUnmount(() => chart?.destroy())
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <p class="eyebrow">Your account</p>
        <h1 class="page-title">Spending</h1>
        <p class="page-lead">Counts delivered orders only.</p>
      </div>
    </div>
    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
    <template v-if="data">
      <dl class="tally">
        <div><dt>Spent</dt><dd>{{ money(data.total_spent) }}</dd></div>
        <div><dt>Orders</dt><dd>{{ data.total_orders }}</dd></div>
        <div><dt>Your average rating</dt><dd>{{ data.avg_rating ? `${data.avg_rating} / 5` : '—' }}</dd></div>
      </dl>
      <section class="panel">
        <h2 class="section-title">By course</h2>
        <div v-if="!data.spending_data.length" class="empty"><strong>Nothing delivered yet</strong>Your spending shows up after your first delivery.</div>
        <div v-else class="chart"><canvas ref="canvas" role="img" aria-label="Amount spent per course" /></div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.chart { position: relative; height: 300px; }
</style>
