<script setup>
import { ref, watch, onMounted, nextTick } from 'vue'

const props = defineProps({
  vttSrc: {
    type: String,
    default: null
  },
  currentTime: {
    type: Number,
    default: 0
  }
})

const emit = defineEmits(['seek'])

const cues = ref([])
const activeCueIndex = ref(-1)
const loading = ref(false)
const error = ref(null)
const containerRef = ref(null)
const autoScrollEnabled = ref(true)

// Helper to parse WebVTT timestamp to seconds
const parseTimestamp = (str) => {
  const cleanStr = str.trim().replace(',', '.')
  const parts = cleanStr.split(':')
  if (parts.length === 3) {
    const hours = parseInt(parts[0], 10)
    const minutes = parseInt(parts[1], 10)
    const secs = parseFloat(parts[2])
    return hours * 3600 + minutes * 60 + secs
  } else if (parts.length === 2) {
    const minutes = parseInt(parts[0], 10)
    const secs = parseFloat(parts[1])
    return minutes * 60 + secs
  }
  return parseFloat(cleanStr) || 0
}

// Format seconds into readable MM:SS or HH:MM:SS
const formatTime = (secs) => {
  const h = Math.floor(secs / 3600)
  const m = Math.floor((secs % 3600) / 60)
  const s = Math.floor(secs % 60)
  
  const pad = (n) => String(n).padStart(2, '0')
  if (h > 0) {
    return `${pad(h)}:${pad(m)}:${pad(s)}`
  }
  return `${pad(m)}:${pad(s)}`
}

// Clean HTML tags from WebVTT text
const cleanText = (htmlText) => {
  return htmlText
    .replace(/<[^>]+>/g, '') // remove tags
    .replace(/&nbsp;/g, ' ')
    .trim()
}

// Load and parse VTT file
const loadVtt = async () => {
  if (!props.vttSrc) {
    cues.value = []
    return
  }
  loading.value = true
  error.value = null
  try {
    const response = await fetch(props.vttSrc)
    if (!response.ok) {
      throw new Error(`Failed to load subtitles: ${response.statusText}`)
    }
    const text = await response.text()
    parseVtt(text)
  } catch (err) {
    console.error(err)
    error.value = err.message
    cues.value = []
  } finally {
    loading.value = false
  }
}

// Core WebVTT parser
const parseVtt = (text) => {
  const lines = text.split(/\r?\n/)
  const parsedCues = []
  
  // Check WebVTT header
  if (lines.length === 0 || !lines[0].startsWith('WEBVTT')) {
    console.warn("Subtitles do not start with WEBVTT signature")
  }
  
  let currentCue = null
  
  for (let i = 1; i < lines.length; i++) {
    const line = lines[i].trim()
    if (!line) continue
    
    // Check if timestamp line (e.g. 00:00:01.000 --> 00:00:05.000)
    if (line.includes('-->')) {
      const parts = line.split('-->')
      const start = parseTimestamp(parts[0])
      const end = parseTimestamp(parts[1])
      
      currentCue = {
        start,
        end,
        text: ''
      }
      parsedCues.push(currentCue)
    } else if (currentCue) {
      // Check if line is identifier (if currentCue text is empty and line contains no arrow, it is probably text)
      // Standard WebVTT allows ids, but text is usually the subsequent line.
      if (currentCue.text) {
        currentCue.text += ' ' + cleanText(line)
      } else {
        currentCue.text = cleanText(line)
      }
    }
  }
  
  // Filter out empty cues
  cues.value = parsedCues.filter(c => c.text && c.end > c.start)
  activeCueIndex.value = -1
}

// Watch active VTT path
watch(() => props.vttSrc, loadVtt, { immediate: true })

// Watch current video time to highlight cue
watch(() => props.currentTime, (time) => {
  const idx = cues.value.findIndex(c => time >= c.start && time <= c.end)
  if (idx !== -1 && idx !== activeCueIndex.value) {
    activeCueIndex.value = idx
    if (autoScrollEnabled.value) {
      scrollToActiveCue()
    }
  }
})

// Scroll the active cue element to the middle of container
const scrollToActiveCue = () => {
  nextTick(() => {
    const container = containerRef.value
    if (!container) return
    const activeEl = container.querySelector('.cue-item.active')
    if (activeEl) {
      const containerHeight = container.clientHeight
      const elemTop = activeEl.offsetTop
      const elemHeight = activeEl.clientHeight
      
      container.scrollTo({
        top: elemTop - (containerHeight / 2) + (elemHeight / 2),
        behavior: 'smooth'
      })
    }
  })
}

const seek = (time) => {
  emit('seek', time)
}
</script>

<template>
  <div class="transcript-pane">
    <div class="transcript-controls">
      <h3 class="pane-title">Synchronized Transcript</h3>
      <label class="autoscroll-toggle">
        <input type="checkbox" v-model="autoScrollEnabled" />
        <span>Auto-scroll</span>
      </label>
    </div>

    <div v-if="loading" class="state-message">
      <div class="spinner"></div>
      <span>Loading transcripts...</span>
    </div>
    
    <div v-else-if="error" class="state-message error">
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="12" cy="12" r="10"></circle>
        <line x1="12" y1="8" x2="12" y2="12"></line>
        <line x1="12" y1="16" x2="12.01" y2="16"></line>
      </svg>
      <span>{{ error }}</span>
    </div>

    <div v-else-if="cues.length === 0" class="state-message">
      <span>No transcripts available for this lecture.</span>
    </div>

    <div v-else ref="containerRef" class="transcript-cues">
      <div 
        v-for="(cue, idx) in cues" 
        :key="idx" 
        class="cue-item"
        :class="{ active: idx === activeCueIndex }"
        @click="seek(cue.start)"
      >
        <span class="cue-time">{{ formatTime(cue.start) }}</span>
        <p class="cue-text">{{ cue.text }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.transcript-pane {
  display: flex;
  flex-direction: column;
  height: 100%;
  max-height: 450px;
  background-color: var(--bg-card);
  border-radius: var(--border-radius-lg);
  border: 1px solid var(--border-color);
  overflow: hidden;
}

.transcript-controls {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.85rem 1.25rem;
  border-bottom: 1px solid var(--border-color);
  background-color: var(--bg-card-header);
}

.pane-title {
  margin: 0;
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--text-color);
}

.autoscroll-toggle {
  display: flex;
  align-items: center;
  font-size: 0.8rem;
  color: var(--text-muted);
  cursor: pointer;
  user-select: none;
}

.autoscroll-toggle input {
  margin-right: 0.35rem;
  accent-color: var(--primary-color);
}

.transcript-cues {
  flex: 1;
  overflow-y: auto;
  padding: 0.5rem;
}

.cue-item {
  display: flex;
  align-items: flex-start;
  padding: 0.65rem 0.75rem;
  border-radius: var(--border-radius-sm);
  cursor: pointer;
  transition: background-color 0.2s ease;
  margin-bottom: 0.25rem;
}

.cue-item:hover {
  background-color: var(--bg-cue-hover);
}

.cue-item.active {
  background-color: var(--bg-cue-active);
}

.cue-item.active .cue-time {
  background-color: var(--primary-color);
  color: #fff;
}

.cue-item.active .cue-text {
  color: var(--primary-color);
  font-weight: 500;
}

.cue-time {
  flex-shrink: 0;
  font-family: monospace;
  font-size: 0.75rem;
  padding: 0.15rem 0.4rem;
  border-radius: 4px;
  background-color: var(--bg-cue-time);
  color: var(--text-muted);
  margin-right: 0.75rem;
  margin-top: 0.1rem;
  text-align: center;
  transition: all 0.2s ease;
}

.cue-text {
  margin: 0;
  font-size: 0.85rem;
  line-height: 1.4;
  color: var(--text-color);
  transition: color 0.2s ease;
}

.state-message {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  padding: 3rem 1.5rem;
  color: var(--text-muted);
  font-size: 0.9rem;
  text-align: center;
}

.state-message.error {
  color: var(--error-color);
}

.state-message svg {
  width: 2rem;
  height: 2rem;
}

.spinner {
  width: 1.5rem;
  height: 1.5rem;
  border: 2px solid var(--border-color);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
