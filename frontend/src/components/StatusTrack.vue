<script setup>
import { computed } from 'vue'
import { STATUSES } from '@/session'

const props = defineProps({ status: { type: String, required: true } })
const at = computed(() => STATUSES.findIndex((s) => s.key === props.status))
</script>

<template>
  <ol class="track" :aria-label="`Order status: ${STATUSES[at]?.label}`">
    <li v-for="(s, i) in STATUSES" :key="s.key" :class="{ done: i < at, now: i === at }" :aria-current="i === at ? 'step' : undefined">
      <span class="pip" aria-hidden="true" />{{ s.label }}
    </li>
  </ol>
</template>

<style scoped>
.track { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(4, 1fr); }
.track li { position: relative; padding-top: 22px; font-size: 12px; font-weight: 700; color: var(--faint); text-align: center; }
.track li::before { content: ''; position: absolute; top: 7px; left: -50%; right: 50%; height: 3px; background: var(--line); }
.track li:first-child::before { display: none; }
.pip { position: absolute; top: 0; left: 50%; transform: translateX(-50%); width: 17px; height: 17px; border-radius: 50%; background: var(--surface); border: 3px solid var(--line); z-index: 1; }
.track li.done, .track li.now { color: var(--ink); }
.track li.done::before, .track li.now::before { background: var(--turmeric); }
.track li.done .pip { background: var(--turmeric); border-color: var(--turmeric); }
.track li.now .pip { background: var(--chili); border-color: var(--chili); box-shadow: 0 0 0 4px var(--chili-soft); }
.track li.now:last-child .pip { background: var(--leaf); border-color: var(--leaf); box-shadow: 0 0 0 4px var(--leaf-soft); }
</style>
