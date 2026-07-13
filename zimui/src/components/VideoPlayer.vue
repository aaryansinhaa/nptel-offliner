<script setup>
import { ref, watch, onMounted } from 'vue'

const props = defineProps({
  videoSrc: {
    type: String,
    required: true
  },
  subtitles: {
    type: Object, // Format: { "language_name": "path/to/sub.vtt", ... }
    default: () => ({})
  },
  activeLang: {
    type: String,
    default: 'english'
  }
})

const emit = defineEmits(['time-update', 'loadedmetadata'])

const videoRef = ref(null)

// Expose seek function
const seekTo = (seconds) => {
  if (videoRef.value) {
    videoRef.value.currentTime = seconds
    videoRef.value.play().catch(() => {})
  }
}

defineExpose({
  seekTo
})

const onTimeUpdate = () => {
  if (videoRef.value) {
    emit('time-update', videoRef.value.currentTime)
  }
}

const onLoadedMetadata = () => {
  if (videoRef.value) {
    emit('loadedmetadata', videoRef.value.duration)
  }
}

// Watch video source to force reload
watch(() => props.videoSrc, () => {
  if (videoRef.value) {
    videoRef.value.load()
  }
})
</script>

<template>
  <div class="video-container">
    <video 
      ref="videoRef"
      class="video-player"
      controls 
      @timeupdate="onTimeUpdate"
      @loadedmetadata="onLoadedMetadata"
    >
      <source :src="videoSrc" type="video/mp4" />
      
      <!-- Subtitle tracks -->
      <track 
        v-for="(src, lang) in subtitles" 
        :key="lang"
        :src="src"
        kind="subtitles"
        :srclang="lang.substring(0, 2)"
        :label="lang.charAt(0).toUpperCase() + lang.slice(1)"
        :default="lang.toLowerCase() === activeLang.toLowerCase()"
      />
      Your browser does not support the video tag.
    </video>
  </div>
</template>

<style scoped>
.video-container {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  background-color: #000;
  border-radius: var(--border-radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow-lg);
  border: 1px solid var(--border-color);
}

.video-player {
  width: 100%;
  height: 100%;
  object-fit: contain;
  outline: none;
}

video::cue {
  background: rgba(0, 0, 0, 0.75);
  color: #fff;
  font-family: sans-serif;
  font-size: 1.1rem;
  border-radius: 4px;
}
</style>
