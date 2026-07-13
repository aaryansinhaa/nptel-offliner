<script setup>
import { ref, computed, watch, onMounted } from 'vue'

const props = defineProps({
  assignments: {
    type: Array, // Format: [{ week_id: 1, week_name: "Week 1", questions: [...] }, ...]
    default: () => []
  },
  currentWeekId: {
    type: [String, Number],
    default: null
  }
})

const activeAssignmentIndex = ref(0)
const selectedAnswers = ref({}) // Format: { "weekId_questionId": optionIndex }
const submittedQuestions = ref({}) // Format: { "weekId_questionId": true }

// Active assignment object
const activeAssignment = computed(() => {
  if (props.assignments.length === 0) return null
  return props.assignments[activeAssignmentIndex.value] || props.assignments[0]
})

// Initialize from current week
const initializeActiveAssignment = () => {
  if (props.currentWeekId && props.assignments) {
    const idx = props.assignments.findIndex(a => String(a.week_id) === String(props.currentWeekId))
    if (idx !== -1) {
      activeAssignmentIndex.value = idx
    }
  }
}

// Load state from localStorage
const loadProgress = () => {
  try {
    const savedAnswers = localStorage.getItem('nptel_quiz_answers')
    const savedSubmitted = localStorage.getItem('nptel_quiz_submitted')
    if (savedAnswers) selectedAnswers.value = JSON.parse(savedAnswers)
    if (savedSubmitted) submittedQuestions.value = JSON.parse(savedSubmitted)
  } catch (e) {
    console.error("Failed to load quiz progress from localStorage", e)
  }
}

// Save progress to localStorage
const saveProgress = () => {
  try {
    localStorage.setItem('nptel_quiz_answers', JSON.stringify(selectedAnswers.value))
    localStorage.setItem('nptel_quiz_submitted', JSON.stringify(submittedQuestions.value))
  } catch (e) {
    console.error("Failed to save quiz progress to localStorage", e)
  }
}

const selectOption = (questionId, optionIdx) => {
  const key = `${activeAssignment.value.week_id}_${questionId}`
  if (submittedQuestions.value[key]) return // Can't change after submit
  selectedAnswers.value[key] = optionIdx
  saveProgress()
}

const getSelectedOption = (questionId) => {
  const key = `${activeAssignment.value.week_id}_${questionId}`
  return selectedAnswers.value[key]
}

const submitQuestion = (questionId) => {
  const key = `${activeAssignment.value.week_id}_${questionId}`
  if (selectedAnswers.value[key] === undefined) return
  submittedQuestions.value[key] = true
  saveProgress()
}

const isSubmitted = (questionId) => {
  const key = `${activeAssignment.value.week_id}_${questionId}`
  return !!submittedQuestions.value[key]
}

const resetAssignment = () => {
  if (!activeAssignment.value) return
  const weekId = activeAssignment.value.week_id
  
  // Clear answers and submissions for active week
  activeAssignment.value.questions.forEach(q => {
    const key = `${weekId}_${q.id}`
    delete selectedAnswers.value[key]
    delete submittedQuestions.value[key]
  })
  saveProgress()
}

watch(() => props.currentWeekId, initializeActiveAssignment)
watch(() => props.assignments, initializeActiveAssignment, { immediate: true })

onMounted(() => {
  loadProgress()
  initializeActiveAssignment()
})
</script>

<template>
  <div class="quiz-container">
    <div v-if="assignments.length > 0" class="quiz-header">
      <div class="week-selector">
        <label for="week-select">Select Assignment:</label>
        <select id="week-select" v-model="activeAssignmentIndex">
          <option v-for="(assignment, idx) in assignments" :key="assignment.week_id" :value="idx">
            {{ assignment.week_name }} Assignment
          </option>
        </select>
      </div>
      <button v-if="activeAssignment" @click="resetAssignment" class="btn-reset">
        Reset Week Progress
      </button>
    </div>

    <div v-if="assignments.length === 0 || !activeAssignment || !activeAssignment.questions || activeAssignment.questions.length === 0" class="no-quiz">
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
        <polyline points="14 2 14 8 20 8"></polyline>
        <line x1="9" y1="15" x2="15" y2="15"></line>
        <line x1="9" y1="19" x2="15" y2="19"></line>
        <line x1="9" y1="11" x2="10" y2="11"></line>
      </svg>
      <span>No assignments or MCQs available for this course offline.</span>
    </div>

    <div v-else class="questions-list">
      <div v-for="(q, index) in activeAssignment.questions" :key="q.id" class="question-card" :class="{ 'card-submitted': isSubmitted(q.id) }">
        <div class="question-title">
          <span class="question-number">Question {{ index + 1 }}</span>
          <p class="question-text">{{ q.question }}</p>
        </div>

        <div class="options-container">
          <div 
            v-for="(option, oIdx) in q.options" 
            :key="oIdx"
            class="option-row"
            :class="{
              'selected': getSelectedOption(q.id) === oIdx,
              'correct': isSubmitted(q.id) && q.answer_index === oIdx,
              'incorrect': isSubmitted(q.id) && getSelectedOption(q.id) === oIdx && q.answer_index !== oIdx,
              'disabled': isSubmitted(q.id)
            }"
            @click="selectOption(q.id, oIdx)"
          >
            <div class="radio-indicator">
              <div v-if="getSelectedOption(q.id) === oIdx" class="radio-checked"></div>
            </div>
            <span class="option-text">{{ option }}</span>
          </div>
        </div>

        <div class="card-footer">
          <button 
            v-if="!isSubmitted(q.id)" 
            @click="submitQuestion(q.id)"
            class="btn-submit"
            :disabled="getSelectedOption(q.id) === undefined"
          >
            Submit Answer
          </button>
          
          <div v-else class="feedback-panel">
            <div class="feedback-status" :class="getSelectedOption(q.id) === q.answer_index ? 'status-correct' : 'status-incorrect'">
              <span v-if="getSelectedOption(q.id) === q.answer_index">✓ Correct!</span>
              <span v-else>✗ Incorrect</span>
            </div>
            <div v-if="q.explanation" class="explanation-box">
              <strong>Explanation:</strong>
              <p>{{ q.explanation }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.quiz-container {
  display: flex;
  flex-direction: column;
  background-color: var(--bg-card);
  border-radius: var(--border-radius-lg);
  border: 1px solid var(--border-color);
  padding: 1.5rem;
}

.quiz-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid var(--border-color);
}

.week-selector {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.week-selector label {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text-color);
}

.week-selector select {
  padding: 0.45rem 1.5rem 0.45rem 0.75rem;
  background-color: var(--bg-card-header);
  color: var(--text-color);
  border: 1px solid var(--border-color);
  border-radius: var(--border-radius-sm);
  font-size: 0.9rem;
  outline: none;
  cursor: pointer;
}

.btn-reset {
  padding: 0.45rem 0.85rem;
  background: transparent;
  color: var(--error-color);
  border: 1px solid var(--error-color);
  border-radius: var(--border-radius-sm);
  font-size: 0.85rem;
  cursor: pointer;
  transition: all 0.2s ease;
}

.btn-reset:hover {
  background-color: rgba(235, 87, 87, 0.1);
}

.no-quiz {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  padding: 4rem 2rem;
  color: var(--text-muted);
  font-size: 0.95rem;
  text-align: center;
}

.no-quiz svg {
  width: 2.5rem;
  height: 2.5rem;
}

.questions-list {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.question-card {
  background-color: var(--bg-week-header);
  border: 1px solid var(--border-color);
  border-radius: var(--border-radius-md);
  padding: 1.25rem;
  transition: border-color 0.2s ease;
}

.question-card.card-submitted {
  border-left-width: 4px;
}

.question-title {
  margin-bottom: 1rem;
}

.question-number {
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--primary-color);
  letter-spacing: 0.05em;
}

.question-text {
  margin: 0.25rem 0 0 0;
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--text-color);
  line-height: 1.5;
}

.options-container {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  margin-bottom: 1rem;
}

.option-row {
  display: flex;
  align-items: center;
  padding: 0.75rem 1rem;
  background-color: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--border-radius-sm);
  cursor: pointer;
  transition: all 0.2s ease;
}

.option-row:not(.disabled):hover {
  background-color: var(--bg-lesson-hover);
  border-color: var(--primary-color-light);
}

.option-row.selected {
  border-color: var(--primary-color);
  background-color: var(--bg-lesson-selected);
}

.option-row.correct {
  border-color: var(--success-color);
  background-color: rgba(39, 174, 96, 0.1);
  color: var(--success-color);
}

.option-row.incorrect {
  border-color: var(--error-color);
  background-color: rgba(235, 87, 87, 0.1);
  color: var(--error-color);
}

.option-row.disabled {
  cursor: not-allowed;
}

.radio-indicator {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 1rem;
  height: 1rem;
  border: 2px solid var(--text-muted);
  border-radius: 50%;
  margin-right: 0.75rem;
  flex-shrink: 0;
  transition: all 0.2s ease;
}

.option-row.selected .radio-indicator {
  border-color: var(--primary-color);
}

.option-row.correct .radio-indicator {
  border-color: var(--success-color);
}

.option-row.incorrect .radio-indicator {
  border-color: var(--error-color);
}

.radio-checked {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 50%;
  background-color: var(--primary-color);
}

.option-row.correct .radio-checked {
  background-color: var(--success-color);
}

.option-row.incorrect .radio-checked {
  background-color: var(--error-color);
}

.option-text {
  font-size: 0.9rem;
}

.btn-submit {
  padding: 0.55rem 1.25rem;
  background-color: var(--primary-color);
  color: #fff;
  border: none;
  border-radius: var(--border-radius-sm);
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.2s ease;
}

.btn-submit:hover:not(:disabled) {
  background-color: var(--primary-color-dark);
}

.btn-submit:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.feedback-panel {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  width: 100%;
}

.feedback-status {
  font-weight: 700;
  font-size: 0.95rem;
}

.status-correct {
  color: var(--success-color);
}

.status-incorrect {
  color: var(--error-color);
}

.explanation-box {
  background-color: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--border-radius-sm);
  padding: 0.75rem 1rem;
  font-size: 0.85rem;
  line-height: 1.45;
}

.explanation-box strong {
  color: var(--text-color);
}

.explanation-box p {
  margin: 0.25rem 0 0 0;
  color: var(--text-muted);
}
</style>
