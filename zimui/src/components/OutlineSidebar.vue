<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  units: {
    type: Array,
    required: true
  },
  currentLessonId: {
    type: [String, Number],
    default: null
  }
})

const emit = defineEmits(['select-lesson'])

const searchQuery = ref('')
const expandedWeeks = ref({})

// Automatically expand the week containing the current lesson
const initializeExpanded = () => {
  if (props.currentLessonId && props.units) {
    for (const unit of props.units) {
      if (unit.lessons && unit.lessons.some(l => String(l.id) === String(props.currentLessonId))) {
        expandedWeeks.value[unit.id] = true
        break
      }
    }
  }
}

// Toggle accordion
const toggleWeek = (weekId) => {
  expandedWeeks.value[weekId] = !expandedWeeks.value[weekId]
}

// Filtered units based on search query
const filteredUnits = computed(() => {
  if (!searchQuery.value.trim()) {
    return props.units
  }
  const query = searchQuery.value.toLowerCase()
  return props.units.map(unit => {
    const matchedLessons = unit.lessons.filter(lesson => 
      lesson.name.toLowerCase().includes(query) || 
      (lesson.concepts_covered && lesson.concepts_covered.toLowerCase().includes(query))
    )
    return {
      ...unit,
      lessons: matchedLessons,
      isMatched: matchedLessons.length > 0
    }
  }).filter(unit => unit.isMatched)
})

// Check if week is expanded
const isExpanded = (weekId) => {
  return expandedWeeks.value[weekId] || searchQuery.value.trim() !== ''
}

const selectLesson = (lesson, unit) => {
  emit('select-lesson', { lesson, unit })
}

// Initial hydration
initializeExpanded()
</script>

<template>
  <aside class="outline-sidebar">
    <div class="search-box">
      <svg class="search-icon" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="11" cy="11" r="8"></circle>
        <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
      </svg>
      <input type="text" v-model="searchQuery" placeholder="Search lectures or concepts..." />
    </div>

    <div class="outline-list">
      <div v-for="unit in filteredUnits" :key="unit.id" class="week-section">
        <button class="week-header" @click="toggleWeek(unit.id)" :class="{ active: isExpanded(unit.id) }">
          <span class="week-title">{{ unit.name }}</span>
          <svg class="chevron" :class="{ open: isExpanded(unit.id) }" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="6 9 12 15 18 9"></polyline>
          </svg>
        </button>

        <transition name="slide">
          <div v-show="isExpanded(unit.id)" class="lessons-list">
            <button 
              v-for="lesson in unit.lessons" 
              :key="lesson.id" 
              class="lesson-item" 
              :class="{ selected: String(lesson.id) === String(currentLessonId) }"
              @click="selectLesson(lesson, unit)"
            >
              <div class="lesson-indicator">
                <svg v-if="String(lesson.id) === String(currentLessonId)" class="play-icon" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor">
                  <polygon points="5 3 19 12 5 21 5 3"></polygon>
                </svg>
                <span v-else class="bullet"></span>
              </div>
              <div class="lesson-details-text">
                <span class="lesson-name">{{ lesson.name }}</span>
              </div>
            </button>
          </div>
        </transition>
      </div>
      <div v-if="filteredUnits.length === 0" class="no-results">
        No lectures match your query.
      </div>
    </div>
  </aside>
</template>

<style scoped>
.outline-sidebar {
  display: flex;
  flex-direction: column;
  background-color: var(--bg-card);
  border-radius: var(--border-radius-lg);
  border: 1px solid var(--border-color);
  height: 100%;
  overflow: hidden;
}

.search-box {
  display: flex;
  align-items: center;
  padding: 1rem;
  border-bottom: 1px solid var(--border-color);
  background-color: var(--bg-card-header);
}

.search-icon {
  width: 1rem;
  height: 1rem;
  color: var(--text-muted);
  margin-right: 0.5rem;
}

.search-box input {
  flex: 1;
  background: transparent;
  border: none;
  color: var(--text-color);
  font-size: 0.9rem;
  outline: none;
}

.search-box input::placeholder {
  color: var(--text-muted);
}

.outline-list {
  flex: 1;
  overflow-y: auto;
  padding: 0.5rem;
}

.week-section {
  margin-bottom: 0.5rem;
  border-radius: var(--border-radius-md);
  overflow: hidden;
}

.week-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  padding: 0.85rem 1rem;
  background-color: var(--bg-week-header);
  border: none;
  color: var(--text-color);
  font-weight: 600;
  text-align: left;
  cursor: pointer;
  transition: background-color 0.2s ease;
}

.week-header:hover {
  background-color: var(--bg-week-header-hover);
}

.week-header.active {
  background-color: var(--bg-week-header-active);
}

.chevron {
  width: 1rem;
  height: 1rem;
  transition: transform 0.2s ease;
}

.chevron.open {
  transform: rotate(180deg);
}

.lessons-list {
  background-color: var(--bg-lessons-list);
  padding: 0.25rem 0;
}

.lesson-item {
  display: flex;
  align-items: flex-start;
  width: 100%;
  padding: 0.65rem 1rem;
  background: transparent;
  border: none;
  color: var(--text-muted);
  font-size: 0.85rem;
  text-align: left;
  cursor: pointer;
  transition: all 0.2s ease;
}

.lesson-item:hover {
  background-color: var(--bg-lesson-hover);
  color: var(--text-color);
}

.lesson-item.selected {
  background-color: var(--bg-lesson-selected);
  color: var(--primary-color);
  font-weight: 500;
}

.lesson-indicator {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 1.25rem;
  height: 1.25rem;
  margin-right: 0.75rem;
  margin-top: 0.1rem;
}

.bullet {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background-color: var(--text-muted);
}

.play-icon {
  width: 0.8rem;
  height: 0.8rem;
  color: var(--primary-color);
}

.lesson-details-text {
  flex: 1;
}

.no-results {
  padding: 2rem;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.9rem;
}

/* Slide Transition */
.slide-enter-active, .slide-leave-active {
  transition: max-height 0.3s ease-out, opacity 0.3s ease-out;
  overflow: hidden;
}
.slide-enter-from, .slide-leave-to {
  max-height: 0;
  opacity: 0;
}
</style>
