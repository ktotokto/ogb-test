<script setup>
import { ref, onUnmounted, watch } from 'vue'
import { useGameStore } from '@/stores/game'

const isDisplay = ref(true)
const hoveredCardId = ref(null)
const handHeight = ref(250)
const handWidth = ref(500)
const isResizingHeight = ref(false)
const isResizingWidth = ref(false)
const resizeStartY = ref(0)
const resizeStartHeight = ref(0)
const resizeStartX = ref(0)
const resizeStartWidth = ref(0)

const panOffset = ref({ x: 0, y: 0 })
const lastMousePos = ref({ x: 0, y: 0 })
const gameStore = useGameStore()

const props = defineProps({
  isShiftPressed: { type: Boolean, default: false }
})

const emit = defineEmits(['remove-card', 'select-card'])

const toggleHand = () => {
  isDisplay.value = !isDisplay.value
}

const returnToBoard = (object) => {
  emit('select-card', object)
  const index = gameStore.handCards.indexOf(object)
  if (index !== -1) { gameStore.handCards.splice(index, 1) }
  gameStore.debouncedSave()
}

const startResizeHeight = (e) => {
  e.preventDefault(); e.stopPropagation()
  isResizingHeight.value = true
  resizeStartY.value = e.clientY
  resizeStartHeight.value = handHeight.value
  window.addEventListener('mousemove', onResizeHeight)
  window.addEventListener('mouseup', stopResizeHeight)
}
const onResizeHeight = (e) => {
  if (!isResizingHeight.value) return
  handHeight.value = Math.max(150, Math.min(400, resizeStartHeight.value + (resizeStartY.value - e.clientY)))
}
const stopResizeHeight = () => {
  isResizingHeight.value = false
  window.removeEventListener('mousemove', onResizeHeight)
  window.removeEventListener('mouseup', stopResizeHeight)
}

const startResizeWidth = (e) => {
  e.preventDefault(); e.stopPropagation()
  isResizingWidth.value = true
  resizeStartX.value = e.clientX
  resizeStartWidth.value = handWidth.value
  window.addEventListener('mousemove', onResizeWidth)
  window.addEventListener('mouseup', stopResizeWidth)
}
const onResizeWidth = (e) => {
  if (!isResizingWidth.value) return
  handWidth.value = Math.max(400, Math.min(window.innerWidth * 0.95, resizeStartWidth.value + (e.clientX - resizeStartX.value)))
}
const stopResizeWidth = () => {
  isResizingWidth.value = false
  window.removeEventListener('mousemove', onResizeWidth)
  window.removeEventListener('mouseup', stopResizeWidth)
}

const handleCardEnter = (id, e) => {
  hoveredCardId.value = id
  lastMousePos.value = { x: e.clientX, y: e.clientY }
  panOffset.value = { x: 0, y: 0 }
}
const handleCardMove = (id, e) => {
  if (!props.isShiftPressed || hoveredCardId.value !== id) return
  panOffset.value.x -= e.clientX - lastMousePos.value.x
  panOffset.value.y -= e.clientY - lastMousePos.value.y
  lastMousePos.value = { x: e.clientX, y: e.clientY }
}
const handleCardLeave = () => {
  hoveredCardId.value = null
  panOffset.value = { x: 0, y: 0 }
}
const getCardTransform = (id) => {
  if (!props.isShiftPressed || hoveredCardId.value !== id) return ''
  return `scale(3) translateY(-15%) translate(${panOffset.value.x}px, ${panOffset.value.y}px)`
}

watch(() => props.isShiftPressed, (val) => {
  if (!val) { panOffset.value = { x: 0, y: 0 }; hoveredCardId.value = null }
})

// Build dynamic size+shape style for each card, preserving its geometry
const getCardStyle = (card) => {
  const w = card.width || 120
  const h = card.height || 180
  const aspect = w / h
  // Scale to fit panel height, never exceed panel
  const maxH = Math.min(handHeight.value - 56, 180)
  const cardH = maxH
  const cardW = cardH * aspect

  const radius = { circle: '50%', rounded: '20px', square: '10px' }[card.shape || 'square'] ?? '10px'

  return {
    width: `${cardW}px`,
    height: `${cardH}px`,
    borderRadius: radius,
    flexShrink: '0',
    transform: getCardTransform(card.id)
  }
}

const getInnerRadius = (card) => {
  return { circle: '50%', rounded: '18px', square: '8px' }[card.shape || 'square'] ?? '8px'
}

onUnmounted(() => {
  window.removeEventListener('mousemove', onResizeHeight)
  window.removeEventListener('mouseup', stopResizeHeight)
  window.removeEventListener('mousemove', onResizeWidth)
  window.removeEventListener('mouseup', stopResizeWidth)
})
</script>

<template>
  <div class="hand-container" :style="{ width: `${handWidth}px` }">
    <div v-if="isDisplay" class="resize-handle-top" @mousedown="startResizeHeight">
      <div class="resize-grip-h"></div>
    </div>
    <div v-if="isDisplay" class="resize-handle-right" @mousedown="startResizeWidth">
      <div class="resize-grip-v"></div>
    </div>

    <div class="hand-header">
      <div class="flex items-center gap-2">
        <span class="hand-title">Рука</span>
        <span class="hand-count">{{ gameStore.handCards.length }}</span>
      </div>
      <button @click="toggleHand" class="footer-text">
        {{ isDisplay ? 'Скрыть' : 'Показать' }}
      </button>
    </div>

    <div v-if="isDisplay" class="hand-main-section">
      <div v-if="!gameStore.handCards || gameStore.handCards.length === 0" class="hand-empty">
        <span class="hand-empty-text">Рука пуста</span>
      </div>
      <div v-else class="hand-cards-wrapper" :style="{ height: `${handHeight}px` }">
        <div class="hand-cards">
          <div
            v-for="card in gameStore.handCards"
            :key="card.id"
            class="hand-card"
            :class="{ 'is-hovered': hoveredCardId === card.id && isShiftPressed }"
            :style="getCardStyle(card)"
            @mouseenter="handleCardEnter(card.id, $event)"
            @mousemove="handleCardMove(card.id, $event)"
            @mouseleave="handleCardLeave"
            @click="returnToBoard(card)"
          >
            <div class="hand-card-inner" :style="{ borderRadius: getInnerRadius(card) }">
              <template v-if="card.cardData?.frontImage">
                <img :src="card.cardData.frontImage" class="hand-card-image-full" draggable="false" />
              </template>
              <template v-else-if="card.cardData?.backImage && card.faceUp === false">
                <img :src="card.cardData.backImage" class="hand-card-image-full" draggable="false" />
              </template>
              <template v-else>
                <div class="hand-card-label-overlay">
                  <span class="hand-card-label">{{ card.label || 'Карта' }}</span>
                </div>
              </template>
            </div>
            <div class="return-hint">На стол</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
@reference "tailwindcss";

.hand-container {
  @apply absolute bottom-6 left-1/2 -translate-x-1/2 flex flex-col items-center gap-2 max-w-[95vw];
  z-index: 40;
  transition: width 0.1s ease-out;
}

.resize-handle-top {
  @apply absolute -top-4 left-6 right-6 h-8 cursor-ns-resize flex items-center justify-center z-50;
}
.resize-handle-right {
  @apply absolute top-8 bottom-8 -right-4 w-8 cursor-ew-resize flex items-center justify-center z-50;
}
.resize-grip-h {
  @apply w-16 h-1.5 rounded-full bg-slate-600/50 hover:bg-violet-500/70 transition-colors;
}
.resize-grip-v {
  @apply w-1.5 h-16 rounded-full bg-slate-600/50 hover:bg-violet-500/70 transition-colors;
}

.hand-header {
  @apply flex items-center justify-between w-full px-3;
}
.hand-title {
  @apply text-sm font-bold text-slate-300 uppercase tracking-wider;
}
.hand-count {
  @apply px-2 py-0.5 rounded-full bg-violet-600/30 border border-violet-500/30 text-violet-300 text-xs font-mono;
}

.hand-main-section {
  @apply w-full;
}

.hand-cards-wrapper {
  @apply rounded-2xl bg-slate-800/50 backdrop-blur-md border border-white/10 shadow-2xl relative;
  transition: height 0.2s ease;
  overflow: visible;
}

.hand-cards {
  @apply flex flex-wrap justify-center gap-3 px-5 pb-3 absolute inset-0 overflow-y-auto;
  padding-top: 12px;
  align-content: flex-start;
  overflow-x: visible;
}

/* Size/shape are set via :style — no fixed w/h here */
.hand-card {
  @apply relative cursor-pointer select-none transition-all duration-200;
  background: rgba(30, 41, 59, 0.7);
  backdrop-filter: blur(8px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  will-change: transform;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
}
.hand-card:hover {
  border-color: rgba(139, 92, 246, 0.55);
  box-shadow: 0 8px 24px rgba(139, 92, 246, 0.3);
  translate: 0 -4px;
}
.hand-card.is-hovered {
  z-index: 100 !important;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.6);
  border-color: rgba(139, 92, 246, 0.9) !important;
}

.hand-card-inner {
  @apply w-full h-full relative overflow-hidden pointer-events-none;
}
.hand-card-image-full {
  @apply absolute inset-0 w-full h-full object-cover;
  image-rendering: -webkit-optimize-contrast;
}
.hand-card-label-overlay {
  @apply absolute inset-0 flex items-end justify-center p-2 bg-gradient-to-t from-black/75 to-transparent;
}
.hand-card-label {
  @apply text-xs font-semibold text-white text-center line-clamp-2 drop-shadow-md;
}

.return-hint {
  @apply absolute inset-0 flex items-center justify-center
         text-[10px] font-semibold text-violet-100
         opacity-0 transition-opacity duration-200 pointer-events-none;
  background: rgba(139, 92, 246, 0.22);
  border-radius: inherit;
}
.hand-card:hover .return-hint {
  @apply opacity-100;
}

.footer-text {
  @apply px-3 py-1 rounded-full bg-slate-700/40 hover:bg-slate-700/60 border border-white/5
         text-slate-400 hover:text-white text-xs transition-all duration-200 cursor-pointer;
}

.hand-empty {
  @apply px-10 py-8 rounded-2xl bg-slate-800/50 backdrop-blur-md border border-white/10;
}
.hand-empty-text {
  @apply text-slate-500 text-sm italic;
}

.hand-cards::-webkit-scrollbar { @apply w-1.5; }
.hand-cards::-webkit-scrollbar-thumb {
  @apply rounded-full bg-violet-600/40 hover:bg-violet-600/60;
}
</style>
