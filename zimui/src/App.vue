<script setup>
import { ref, computed, onMounted } from 'vue'
import OutlineSidebar from './components/OutlineSidebar.vue'
import VideoPlayer from './components/VideoPlayer.vue'
import TranscriptView from './components/TranscriptView.vue'
import QuizRunner from './components/QuizRunner.vue'

const loading = ref(true)
const error = ref(null)

const courseData = ref(null)
const currentLesson = ref(null)
const currentWeek = ref(null)
const currentTime = ref(0)
const activeTab = ref('about')
const activeSubtitleLang = ref('english')
const videoPlayerRef = ref(null)

// Load db.json/db.js on mount
onMounted(async () => {
  try {
    let data = null
    // First try the synchronous global variable injected by db.js (bypasses local fetch/CORS blocks)
    if (window.nptel_db) {
      data = window.nptel_db
    } else {
      // Fallback for development server
      const response = await fetch('./db.json')
      if (!response.ok) {
        throw new Error(`Failed to load course database: ${response.statusText}`)
      }
      data = await response.json()
    }
    
    courseData.value = data
    
    // Apply custom colors if defined in the manifest (openZIM branding overrides)
    if (data.mainColor) {
      document.documentElement.style.setProperty('--primary-color', data.mainColor)
    }
    if (data.secondaryColor) {
      document.documentElement.style.setProperty('--primary-color-dark', data.secondaryColor)
    }
    
    // Select first lesson by default
    if (data.units && data.units.length > 0) {
      const firstUnit = data.units[0]
      if (firstUnit.lessons && firstUnit.lessons.length > 0) {
        selectLesson({ lesson: firstUnit.lessons[0], unit: firstUnit })
      }
    }
  } catch (err) {
    console.error(err)
    error.value = "Failed to load offline course database. Make sure db.js or db.json is present."
  } finally {
    loading.value = false
  }
})

const selectLesson = ({ lesson, unit }) => {
  currentLesson.value = lesson
  currentWeek.value = unit
  currentTime.value = 0
  
  // Set default subtitle language if available
  if (lesson.subtitles) {
    const langs = Object.keys(lesson.subtitles)
    if (langs.length > 0) {
      if (langs.includes('english')) {
        activeSubtitleLang.value = 'english'
      } else {
        activeSubtitleLang.value = langs[0]
      }
    }
  }
}

const onTimeUpdate = (time) => {
  currentTime.value = time
}

const onSeek = (time) => {
  if (videoPlayerRef.value) {
    videoPlayerRef.value.seekTo(time)
  }
}

// Available subtitle languages for current lesson
const subtitleLanguages = computed(() => {
  if (!currentLesson.value || !currentLesson.value.subtitles) return []
  return Object.keys(currentLesson.value.subtitles)
})

// Current subtitle file path
const activeSubtitleSrc = computed(() => {
  if (!currentLesson.value || !currentLesson.value.subtitles) return null
  return currentLesson.value.subtitles[activeSubtitleLang.value] || null
})
</script>

<template>
  <div class="app-container">
    <!-- Header -->
    <header class="app-header">
      <div class="header-logo">
        <img v-if="courseData?.instituteLogo" :src="courseData.instituteLogo" alt="Institute Logo" class="logo-img" />
        <div class="logo-fallback" v-else>NPTEL</div>
        <div class="header-text">
          <h1 class="course-title">{{ courseData?.title || 'Loading Course...' }}</h1>
          <span class="course-prof" v-if="courseData?.professor">{{ courseData.professor }} &bull; {{ courseData.instituteName }}</span>
        </div>
      </div>
      <div class="header-badge">Offline Archive</div>
    </header>

    <!-- Main content -->
    <div v-if="loading" class="center-state">
      <div class="spinner-large"></div>
      <p>Loading course database...</p>
    </div>

    <div v-else-if="error" class="center-state error">
      <svg class="error-icon" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
      </svg>
      <p>{{ error }}</p>
    </div>

    <main v-else class="app-main">
      <!-- Left Column: Video player & Tabs -->
      <section class="left-column">
        <!-- Video Player -->
        <div class="player-wrapper" v-if="currentLesson?.video_path">
          <VideoPlayer 
            ref="videoPlayerRef"
            :videoSrc="currentLesson.video_path" 
            :subtitles="currentLesson.subtitles"
            :activeLang="activeSubtitleLang"
            @time-update="onTimeUpdate"
          />
        </div>
        <div v-else class="no-video-placeholder">
          <p>No video content selected or available for this lecture.</p>
        </div>

        <!-- Lecture Meta & Subtitle language selector -->
        <div class="lecture-header" v-if="currentLesson">
          <h2 class="lecture-title">{{ currentLesson.name }}</h2>
          <div class="subtitle-selector-row" v-if="subtitleLanguages.length > 0">
            <label for="subtitle-select">Subtitles:</label>
            <select id="subtitle-select" v-model="activeSubtitleLang">
              <option v-for="lang in subtitleLanguages" :key="lang" :value="lang">
                {{ lang.toUpperCase() }}
              </option>
            </select>
          </div>
        </div>

        <!-- Tabs Navigation -->
        <div class="tabs-nav">
          <button 
            class="tab-btn" 
            :class="{ active: activeTab === 'about' }"
            @click="activeTab = 'about'"
          >
            About
          </button>
          <button 
            class="tab-btn" 
            :class="{ active: activeTab === 'transcript' }"
            @click="activeTab = 'transcript'"
          >
            Transcript
          </button>
          <button 
            class="tab-btn" 
            :class="{ active: activeTab === 'books' }"
            @click="activeTab = 'books'"
          >
            Books & Syllabus
          </button>
          <button 
            class="tab-btn" 
            :class="{ active: activeTab === 'assignments' }"
            @click="activeTab = 'assignments'"
          >
            Assignments
          </button>
        </div>

        <!-- Tabs Content -->
        <div class="tab-content-area">
          <!-- About Tab -->
          <div v-if="activeTab === 'about'" class="tab-pane-about">
            <div class="abstract-section" v-if="courseData?.courseAbstract">
              <h3>Course Abstract</h3>
              <p>{{ courseData.courseAbstract }}</p>
            </div>
            <div class="concepts-section" v-if="currentLesson?.concepts_covered">
              <h3>Lecture Concepts Covered</h3>
              <p class="concepts-text">{{ currentLesson.concepts_covered }}</p>
            </div>
          </div>

          <!-- Transcript Tab -->
          <div v-if="activeTab === 'transcript'" class="tab-pane-transcript">
            <TranscriptView 
              :vttSrc="activeSubtitleSrc" 
              :currentTime="currentTime"
              @seek="onSeek"
            />
          </div>

          <!-- Books Tab -->
          <div v-if="activeTab === 'books'" class="tab-pane-books">
            <div class="syllabus-block" v-if="courseData?.syllabusUrl">
              <h3>Course Syllabus</h3>
              <a :href="courseData.syllabusUrl" target="_blank" class="download-card">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" class="file-icon">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5.586a1 1 0 0 1 .707.293l5.414 5.414a1 1 0 0 1 .293.707V19a2 2 0 0 1-2 2z" />
                </svg>
                <div class="card-text">
                  <span class="file-title">Download Syllabus PDF</span>
                  <span class="file-meta">PDF File</span>
                </div>
              </a>
            </div>

            <div class="books-block">
              <h3>Translation Textbooks</h3>
              <div v-if="courseData?.books && courseData.books.length > 0" class="download-list">
                <a v-for="book in courseData.books" :key="book.title" :href="book.path" target="_blank" class="download-card">
                  <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" class="file-icon">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
                  </svg>
                  <div class="card-text">
                    <span class="file-title">{{ book.title.charAt(0).toUpperCase() + book.title.slice(1) }} Book</span>
                    <span class="file-meta">Translation PDF</span>
                  </div>
                </a>
              </div>
              <p v-else class="empty-message">No textbooks available offline for this course.</p>
            </div>
          </div>

          <!-- Assignments Tab -->
          <div v-if="activeTab === 'assignments'" class="tab-pane-assignments">
            <QuizRunner 
              :assignments="courseData?.assignments || []"
              :currentWeekId="currentWeek?.id"
            />
          </div>
        </div>
      </section>

      <!-- Right Column: Navigation Outline -->
      <section class="right-column">
        <OutlineSidebar 
          :units="courseData?.units || []" 
          :currentLessonId="currentLesson?.id"
          @select-lesson="selectLesson"
        />
      </section>
    </main>
  </div>
</template>

<style>
/* Global Color Variables and Styles (Aesthetic Dark Theme) */
:root {
  --bg-color: #0f0f12;
  --bg-card: #18181e;
  --bg-card-header: #202029;
  --text-color: #f5f5f7;
  --text-muted: #9ba0ab;
  --primary-color: #4385f5;
  --primary-color-dark: #2365d5;
  --primary-color-light: #d6e4ff;
  --border-color: #262630;
  --success-color: #27ae60;
  --error-color: #eb5757;
  --bg-week-header: #22222c;
  --bg-week-header-hover: #292938;
  --bg-week-header-active: #252535;
  --bg-lessons-list: #14141a;
  --bg-lesson-hover: #1f1f28;
  --bg-lesson-selected: #242f4c;
  --bg-cue-hover: #21212a;
  --bg-cue-active: #232d43;
  --bg-cue-time: #1a1a23;
  --shadow-lg: 0 10px 25px -5px rgba(0, 0, 0, 0.4), 0 8px 10px -6px rgba(0, 0, 0, 0.4);
  
  --border-radius-sm: 6px;
  --border-radius-md: 10px;
  --border-radius-lg: 16px;
}

body {
  margin: 0;
  padding: 0;
  background-color: var(--bg-color);
  color: var(--text-color);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
}

/* App Layout */
.app-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  box-sizing: border-box;
}

.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 1.5rem;
  background-color: var(--bg-card);
  border-bottom: 1px solid var(--border-color);
  flex-shrink: 0;
}

.header-logo {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.logo-img {
  height: 2.5rem;
  object-fit: contain;
}

.logo-fallback {
  width: 2.5rem;
  height: 2.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--primary-color);
  color: #fff;
  font-weight: 800;
  border-radius: 50%;
}

.header-text {
  display: flex;
  flex-direction: column;
}

.course-title {
  margin: 0;
  font-size: 1.25rem;
  font-weight: 700;
}

.course-prof {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin-top: 0.15rem;
}

.header-badge {
  font-size: 0.75rem;
  font-weight: 600;
  padding: 0.3rem 0.75rem;
  background-color: var(--border-color);
  border: 1px solid var(--border-color);
  border-radius: 50px;
  color: var(--text-muted);
}

.app-main {
  display: flex;
  flex: 1;
  overflow: hidden;
  padding: 1.25rem;
  gap: 1.25rem;
}

.left-column {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  overflow-y: auto;
  padding-right: 0.25rem;
}

.right-column {
  width: 380px;
  flex-shrink: 0;
  height: 100%;
}

/* Video Player Header */
.lecture-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 0.5rem;
}

.lecture-title {
  margin: 0;
  font-size: 1.2rem;
  font-weight: 700;
}

.subtitle-selector-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.subtitle-selector-row label {
  font-size: 0.8rem;
  color: var(--text-muted);
  font-weight: 600;
}

.subtitle-selector-row select {
  padding: 0.25rem 0.5rem;
  background-color: var(--bg-card);
  color: var(--text-color);
  border: 1px solid var(--border-color);
  border-radius: var(--border-radius-sm);
  font-size: 0.8rem;
  outline: none;
  cursor: pointer;
}

/* Tabs Navigation */
.tabs-nav {
  display: flex;
  gap: 0.5rem;
  border-bottom: 1px solid var(--border-color);
  padding: 0 0.5rem;
}

.tab-btn {
  padding: 0.75rem 1.25rem;
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  color: var(--text-muted);
  font-weight: 600;
  font-size: 0.9rem;
  cursor: pointer;
  transition: all 0.2s ease;
}

.tab-btn:hover {
  color: var(--text-color);
}

.tab-btn.active {
  color: var(--primary-color);
  border-bottom-color: var(--primary-color);
}

/* Tabs Content Area */
.tab-content-area {
  flex: 1;
}

.tab-pane-about {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  background-color: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--border-radius-lg);
  padding: 1.5rem;
}

.abstract-section h3, .concepts-section h3 {
  margin: 0 0 0.5rem 0;
  font-size: 1rem;
  font-weight: 700;
}

.abstract-section p {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.5;
  color: var(--text-muted);
}

.concepts-text {
  margin: 0;
  font-size: 0.85rem;
  line-height: 1.5;
  color: var(--text-muted);
  white-space: pre-line; /* preserves formatting */
}

/* Tab Pane Books */
.tab-pane-books {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  background-color: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--border-radius-lg);
  padding: 1.5rem;
}

.syllabus-block h3, .books-block h3 {
  margin: 0 0 0.75rem 0;
  font-size: 1rem;
  font-weight: 700;
}

.download-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 0.75rem;
}

.download-card {
  display: flex;
  align-items: center;
  padding: 0.85rem 1rem;
  background-color: var(--bg-week-header);
  border: 1px solid var(--border-color);
  border-radius: var(--border-radius-md);
  text-decoration: none;
  transition: all 0.2s ease;
}

.download-card:hover {
  background-color: var(--bg-week-header-hover);
  border-color: var(--primary-color-light);
  transform: translateY(-2px);
}

.file-icon {
  width: 1.75rem;
  height: 1.75rem;
  color: var(--primary-color);
  margin-right: 0.75rem;
  flex-shrink: 0;
}

.card-text {
  display: flex;
  flex-direction: column;
}

.file-title {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-color);
}

.file-meta {
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-top: 0.1rem;
}

.empty-message {
  margin: 0;
  font-size: 0.85rem;
  color: var(--text-muted);
}

/* Spinner states */
.center-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  gap: 1rem;
  color: var(--text-muted);
}

.center-state.error {
  color: var(--error-color);
}

.error-icon {
  width: 3rem;
  height: 3rem;
}

.spinner-large {
  width: 3rem;
  height: 3rem;
  border: 4px solid var(--border-color);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

.no-video-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  aspect-ratio: 16 / 9;
  background-color: #000;
  border-radius: var(--border-radius-lg);
  border: 1px solid var(--border-color);
  color: var(--text-muted);
  font-size: 0.95rem;
}
</style>
