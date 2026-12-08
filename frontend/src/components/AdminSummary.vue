<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { BarController, BarElement, CategoryScale, Chart, LinearScale, Tooltip } from 'chart.js'
import api, { errorMessage } from '@/api/client'
import { categoryLabel, money } from '@/session'

Chart.register(BarController, BarElement, CategoryScale, LinearScale, Tooltip)
const dayRef = ref(null)
const catRef = ref(null)
const popRef = ref(null)
const data = ref(null)
const error = ref('')
const charts = []
const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim()

function bar(canvas, labels, values, color, { horizontal = false, fmt = (v) => v } = {}) {
  const font = { family: css('--body'), size: 12 }
  return new Chart(canvas, {
    type: 'bar',
    data: { labels, datasets: [{ data: values, backgroundColor: color, borderRadius: 4, maxBarThickness: 36 }] },
    options: {
      indexAxis: horizontal ? 'y' : 'x', responsive: true, maintainAspectRatio: false,
      animation: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? false : { duration: 300 },
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => fmt(c.raw) } } },
      scales: {
        [horizontal ? 'x' : 'y']: { beginAtZero: true, ticks: { precision: 0, color: css('--muted'), font, callback: fmt }, grid: { color: css('--line') } },
        [horizontal ? 'y' : 'x']: { ticks: { color: css('--muted'), font }, grid: { display: false } },
      },
    },
  })
}

onMounted(async () => {
  try {
    const res = await api.get('/admin/summary')
    data.value = res.data
    await nextTick()
    const days = [...res.data.orders_per_day].reverse()
    if (days.length) charts.push(bar(dayRef.value, days.map((d) => d.date.slice(5)), days.map((d) => d.count), css('--chili')))
    if (res.data.category_revenue.length) charts.push(bar(catRef.value, res.data.category_revenue.map((c) => categoryLabel(c.category)), res.data.category_revenue.map((c) => c.revenue), css('--turmeric'), { fmt: money }))
    if (res.data.popular_items.length) charts.push(bar(popRef.value, res.data.popular_items.map((p) => p.name), res.data.popular_items.map((p) => p.order_count), css('--leaf'), { horizontal: true }))
  } catch (err) {
    error.value = errorMessage(err)
  }
})
onBeforeUnmount(() => charts.forEach((c) => c.destroy()))

const revenue = computed(() => (data.value?.category_revenue || []).reduce((n, c) => n + c.revenue, 0))
const ordersCount = computed(() => (data.value?.orders_per_day || []).reduce((n, d) => n + d.count, 0))
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <p class="eyebrow">Kitchen</p>
        <h1 class="page-title">Sales</h1>
        <p class="page-lead">Revenue counts delivered orders; order counts include everything placed.</p>
      </div>
    </div>
    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
    <template v-if="data">
      <dl class="tally">
        <div><dt>Delivered revenue</dt><dd>{{ money(revenue) }}</dd></div>
        <div><dt>Orders (last 15 days with orders)</dt><dd>{{ ordersCount }}</dd></div>
        <div><dt>Best seller</dt><dd class="small">{{ data.popular_items[0]?.name || '—' }}</dd></div>
      </dl>
      <div class="charts">
        <section class="panel wide"><h2 class="section-title">Orders per day</h2>
          <div v-if="!data.orders_per_day.length" class="empty"><strong>No orders yet</strong></div>
          <div v-else class="chart"><canvas ref="dayRef" role="img" aria-label="Orders per day" /></div></section>
        <section class="panel"><h2 class="section-title">Revenue by course</h2>
          <div v-if="!data.category_revenue.length" class="empty"><strong>Nothing delivered yet</strong></div>
          <div v-else class="chart"><canvas ref="catRef" role="img" aria-label="Revenue per course" /></div></section>
        <section class="panel"><h2 class="section-title">Most ordered</h2>
          <div v-if="!data.popular_items.length" class="empty"><strong>No orders yet</strong></div>
          <div v-else class="chart"><canvas ref="popRef" role="img" aria-label="Most ordered dishes" /></div></section>
      </div>
    </template>
  </div>
</template>

<style scoped>
.charts { display: grid; gap: 16px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
.wide { grid-column: 1 / -1; }
.chart { position: relative; height: 260px; }
.small { font-size: 22px !important; line-height: 1.2; padding-top: 6px; }
@media (max-width: 760px) { .charts { grid-template-columns: 1fr; } }
</style>
