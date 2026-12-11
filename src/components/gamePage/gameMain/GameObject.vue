<script setup>
import { ref, computed, onMounted, watch, toRef } from 'vue'
import { useInteractDrag } from '@/composables/useInteractDrag'
import { RotateCw, Trash2, Copy, FlipVertical, Layers, Hand, Plus, Shuffle, LayoutGrid, Lock, Box, EyeOff } from 'lucide-vue-next'
import { useGameWebSocket } from '@/composables/useGameWebSocket'
import { useGameStore } from '@/stores/game'
import { useUserStore } from '@/stores/user'

const { socket } = useGameWebSocket()
const gameStore = useGameStore()
const userStore = useUserStore()


const props = defineProps({
  object: { type: Object, required: true },
  isSelected: { type: Boolean, default: false },
  isDraggable: { type: Boolean, default: true },
  isResizable: { type: Boolean, default: true },
  zoom: { type: Number, default: 1 },
  gridSize: { type: Number, default: 20 },
  snapToGrid: { type: Boolean, default: false },
  isShiftPressed: { type: Boolean },
  boardRotation: { type: Number, default: 0 }
})

const emit = defineEmits([
  'select', 'move', 'resize', 'delete',
  'duplicate', 'rotate', 'drag-start', 'drag-end',
  'flip', 'stack-remove', 'add-object-to-hand',
  'draw-from-deck', 'draw-secret', 'shuffle-deck', 'spread-deck'
])

const objectRef = ref(null)
const showContextMenu = ref(false)
const contextMenuPosition = ref({ x: 0, y: 0 })
const isHovered = ref(false)
const isExpanded = computed(() => isHovered.value && props.isShiftPressed)
const isDeck = computed(() => props.object.type === 'deck')
const deckCardCount = computed(() => props.object.cardCount || props.object.cards?.length || 0)
const isDragEnabled = computed(() => props.isDraggable && !props.object.locked)

// Throttle: max 20 updates/sec during drag (50ms interval)
const SYNC_THROTTLE_MS = 50
let lastSyncTime = 0

const { isDragging, position, updatePosition } = useInteractDrag(objectRef, {
  enabled: isDragEnabled,
  snapToGrid: props.snapToGrid,
  gridSize: props.gridSize,
  zoom: toRef(props, 'zoom'),

  onDragStart: (event, pos) => {
    if (props.object.locked) return false
    lastSyncTime = 0
    emit('select', props.object)
    emit('drag-start', props.object)
  },

  onDragMove: (event, pos) => {
    // Update local state immediately (no socket, no save)
    emit('move', {
      objectId: props.object.id,
      position: { x: pos.x, y: pos.y },
      live: true
    })

    // Throttle socket emissions to 20fps max
    const now = performance.now()
    if (now - lastSyncTime < SYNC_THROTTLE_MS) return
    lastSyncTime = now

    if (socket?.value && gameStore.sessionId) {
      socket.value.emit('object:sync', {
        sessionId: gameStore.sessionId,
        userId: userStore.userId,
        update: {
          objectId: props.object.id,
          // Only send position — never send cardData/image blobs during drag
          changes: { position: { x: pos.x, y: pos.y } },
          type: 'move'
        }
      })
    }
  },

  onDragEnd: (event, pos) => {
    const finalX = props.snapToGrid ? Math.round(pos.x / props.gridSize) * props.gridSize : pos.x
    const finalY = props.snapToGrid ? Math.round(pos.y / props.gridSize) * props.gridSize : pos.y

    emit('move', {
      objectId: props.object.id,
      position: { x: finalX, y: finalY },
      final: true
    })

    // Always send final position immediately (no throttle)
    if (socket?.value && gameStore.sessionId) {
      socket.value.emit('object:sync', {
        sessionId: gameStore.sessionId,
        userId: userStore.userId,
        update: {
          objectId: props.object.id,
          changes: { position: { x: finalX, y: finalY } },
          type: 'move-end'
        }
      })
    }

    emit('drag-end', props.object)
  }
})

const toggleObjectLock = () => {
  props.object.locked = !props.object.locked

  gameStore.updateObject(props.object.id, { locked: props.object.locked })
  gameStore.debouncedSave()
  if (socket?.value && gameStore.sessionId) {
    socket.value.emit('object:sync', {
      sessionId: gameStore.sessionId,
      userId: userStore.userId,
      update: {
        objectId: props.object.id,
        changes: { locked: !props.object.locked },
        type: 'object-lock'
      }
    })
  }

  showContextMenu.value = false
}
const handleDrawFromDeck = () => {
  if (!isDeck.value) return
  emit('draw-from-deck', props.object.id, props.object.position)
}

const handleSecretDraw = () => {
  if (!isDeck.value) return
  emit('draw-secret', props.object.id)
}

const handleShuffleDeck = () => {
  if (!isDeck.value) return
  emit('shuffle-deck', props.object.id)
}

const handleSpreadDeck = () => {
  if (!isDeck.value) return
  emit('spread-deck', props.object.id, props.object.position)
}



onMounted(() => {
  if (props.object.position && objectRef.value) {
    updatePosition(props.object.position.x, props.object.position.y)
  }
})

watch(() => props.object.position, (newPos) => {
  if (newPos && !isDragging.value) {
    updatePosition(newPos.x, newPos.y)
  }
}, { deep: true })

const objectStyles = computed(() => ({
  width: `${props.object.width || 100}px`,
  height: `${props.object.height || 100}px`,
  zIndex: isExpanded.value ? 1000 : (props.object.stackId ? (props.object.stackIndex + 1) * 10 : (props.object.zIndex || 1)),
  transformOrigin: 'center center'
}))

const handleClick = (event) => {
  if (isDragging.value || isExpanded.value) return
  event.stopPropagation()
  emit('select', props.object, event)
}

const handleContextMenu = (event) => {
  if (isDeck.value && deckCardCount.value > 0) {
    event.preventDefault()
    emit('draw-from-deck', props.object.id, props.object.position)
    return
  }

  event.preventDefault()
  event.stopPropagation()
  contextMenuPosition.value = { x: event.clientX, y: event.clientY }
  showContextMenu.value = true
  emit('select', props.object)
}

const handleDelete = () => {
  emit('delete', props.object.id)
  if (socket?.value && gameStore.sessionId) {
    socket.value.emit('object:delete', {
      sessionId: gameStore.sessionId,
      objectId: props.object.id
    })
  }
  if (isDeck.value) {
    gameStore.removeDeck(props.object.id)
  }
  showContextMenu.value = false
}

const handleAddHand = () => {
  emit('add-to-hand', props.object.id)
}

const handleDuplicate = () => {
  const newObject = {
    ...props.object,
    id: `obj_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
    position: {
      x: props.object.position.x + 20,
      y: props.object.position.y + 20
    }
  }
  // Only emit to parent — GameBoard handles the socket:create broadcast
  emit('duplicate', newObject)
  showContextMenu.value = false
}

const handleRotate = () => {
  const newRotation = ((props.object.rotation || 0) + 90) % 360
  
  emit('rotate', { 
    objectId: props.object.id, 
    rotation: newRotation 
  })
}

const handleFlip = () => {
  emit('flip', props.object.id)

  if (socket?.value && gameStore.sessionId) {
    socket.value.emit('object:sync', {
      sessionId: gameStore.sessionId,
      userId: userStore.userId,
      update: {
        objectId: props.object.id,
        changes: { faceUp: !props.object.faceUp },
        type: 'flip'
      }
    })
  }

  showContextMenu.value = false
}

const closeContextMenu = () => {
  showContextMenu.value = false
}

// --- Dice ---
const isRolling = ref(false)

const diceDots = computed(() => {
  const v = Math.min(6, Math.max(1, props.object.value || 1))
  // 3×3 grid: true = dot present
  const patterns = {
    1: [0,0,0, 0,1,0, 0,0,0],
    2: [1,0,0, 0,0,0, 0,0,1],
    3: [1,0,0, 0,1,0, 0,0,1],
    4: [1,0,1, 0,0,0, 1,0,1],
    5: [1,0,1, 0,1,0, 1,0,1],
    6: [1,0,1, 1,0,1, 1,0,1],
  }
  return patterns[v] || patterns[1]
})

const rollDice = () => {
  if (isRolling.value || props.object.locked) return
  const sides = props.object.diceSides || 6
  isRolling.value = true

  // Animate through random values before landing
  let ticks = 0
  const maxTicks = 8
  const interval = setInterval(() => {
    const interim = Math.floor(Math.random() * sides) + 1
    gameStore.updateObjectSilent(props.object.id, { value: interim })
    ticks++
    if (ticks >= maxTicks) {
      clearInterval(interval)
      const result = Math.floor(Math.random() * sides) + 1
      gameStore.updateObject(props.object.id, { value: result })
      isRolling.value = false
      if (socket?.value && gameStore.sessionId) {
        socket.value.emit('object:sync', {
          sessionId: gameStore.sessionId,
          userId: userStore.userId,
          update: { objectId: props.object.id, changes: { value: result }, type: 'dice-roll' }
        })
      }
    }
  }, 60)
}

// --- Counter ---
const changeCounter = (delta) => {
  if (props.object.locked) return
  const newCount = Math.max(0, (props.object.count ?? 0) + delta)
  gameStore.updateObject(props.object.id, { count: newCount })
  if (socket?.value && gameStore.sessionId) {
    socket.value.emit('object:sync', {
      sessionId: gameStore.sessionId,
      userId: userStore.userId,
      update: { objectId: props.object.id, changes: { count: newCount }, type: 'counter-update' }
    })
  }
}

const stackCount = computed(() => {
  if (!props.object.stackId) return 0
  return props.object._stackCount || 0
})

const isTopOfStack = computed(() => {
  if (!props.object.stackId) return false
  return props.object.stackIndex === Math.max(0, stackCount.value - 1)
})
</script>

<template>
  <div ref="objectRef" class="absolute select-none game-object group" :style="objectStyles" @click="handleClick"
    @contextmenu.prevent="handleContextMenu" @mouseenter="isHovered = true" @mouseleave="isHovered = false">
    <div class="w-full h-full relative transition-all duration-300 ease-out" :class="[
      isDragging ? 'cursor-grabbing z-50 scale-105' : 'cursor-grab hover:scale-[1.02]',
      object.locked ? 'cursor-not-allowed opacity-80' : '',
      isHovered && !isSelected && 'ring-2 ring-violet-400/30 shadow-[0_0_20px_rgba(139,92,246,0.2)]'
    ]">

      <template v-if="object.stackId && !isTopOfStack">
        <div class="absolute inset-0 bg-slate-700/50"
          :style="{ transform: `translate(${-(stackCount - stackIndex - 1) * 2}px, ${-(stackCount - stackIndex - 1) * 2}px)` }">
        </div>
      </template>

      <div
        class="absolute inset-0 bg-gradient-to-br from-white/15 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none">
      </div>

      <div v-if="isSelected && !isDragging && object.faceUp !== false"
        class="absolute -top-5 left-1/2 -translate-x-1/2 z-20 pointer-events-none">
        <div
          class="px-3 py-1 rounded-full bg-slate-900/80 backdrop-blur-md border border-violet-500/40 shadow-lg text-[10px] font-semibold text-violet-200 tracking-wide uppercase">
          {{ object.label || object.type }}
        </div>
      </div>

      <div v-if="stackCount > 1"
        class="absolute -top-2.5 -right-2.5 z-20 w-7 h-7 rounded-full bg-violet-600 text-white text-xs font-bold flex items-center justify-center shadow-lg border-2 border-slate-900">
        {{ stackCount }}
      </div>

      <div class="w-full h-full relative overflow-hidden transition-all duration-300" :class="[
        object.shape === 'circle' ? 'rounded-full' : object.shape === 'rounded' ? 'rounded-2xl' : 'rounded-xl',
        isSelected ? 'ring-2 ring-violet-400 shadow-[0_0_30px_rgba(139,92,246,0.4)]' : 'hover:ring-1 hover:ring-white/20',
        object.locked ? 'border-2 border-amber-500/60' : 'border border-white/10',
        object.type === 'deck' ? 'bg-gradient-to-br from-violet-950 to-slate-900' : '',
        object.type === 'card' ? 'bg-slate-800/60' : '',
        object.type === 'character' ? (object.isEnemy ? 'bg-gradient-to-br from-red-950/90 to-slate-900' : 'bg-gradient-to-br from-emerald-950/90 to-slate-900') : '',
        (object.type === 'model2d' || object.type === 'image') ? 'bg-slate-800/40' : ''
      ]">

        <template v-if="isDeck">
          <div class="w-full h-full flex flex-col items-center justify-center p-3">
            <div class="text-white font-bold text-2xl drop-shadow-md">{{ deckCardCount }}</div>
            <div class="text-slate-400 text-[10px] font-medium uppercase tracking-wider mt-1">карт</div>
            <div class="text-slate-300 text-[10px] mt-2 text-center px-2 line-clamp-2 max-w-[90%] font-medium">
              {{ object.label || 'Колода' }}
            </div>
          </div>
          <div v-if="deckCardCount === 0"
            class="absolute inset-0 flex items-center justify-center bg-slate-900/70 backdrop-blur-sm pointer-events-none">
            <div class="text-slate-400 text-[10px] font-medium">Пусто</div>
          </div>
        </template>

        <template v-else-if="object.type === 'card'">
          <div v-if="object.faceUp !== false" class="w-full h-full flex flex-col items-center justify-center p-2">
            <template v-if="object.cardData?.frontImage">
              <img :src="object.cardData.frontImage" class="w-full h-full object-cover" draggable="false" />
            </template>
            <template v-else>
              <div v-if="object.label && !object.cardData?.frontImage"
                class="absolute bottom-2 left-0 right-0 text-center">
                <span
                  class="text-[10px] font-medium px-2 py-1 rounded-full bg-black/40 text-slate-200 backdrop-blur-sm border border-white/10">{{
                  object.label }}</span>
              </div>
            </template>
          </div>
          <div v-else class="w-full h-full flex items-center justify-center">
            <template v-if="object.cardData?.backImage">
              <img :src="object.cardData.backImage" class="w-full h-full object-cover" draggable="false" />
            </template>
          </div>
        </template>

        <template v-else-if="object.type === 'model2d' || object.type === 'image'">
          <template v-if="object.url">
            <img :src="object.url" class="w-full h-full object-cover"
              :class="object.shape === 'circle' ? 'object-center' : 'object-contain'" draggable="false" />
          </template>
          <template v-else>
            <div class="w-full h-full flex flex-col items-center justify-center text-slate-400">
              <Box class="w-8 h-8 mb-2 opacity-50" />
              <span class="text-[10px] font-medium">Нет изображения</span>
            </div>
          </template>
          <div v-if="object.label && !object.url && object.faceUp !== false"
            class="absolute bottom-0 left-0 right-0 px-2 py-1.5 bg-gradient-to-t from-black/80 to-transparent text-center">
            <span class="text-[10px] text-slate-200 font-medium truncate block">{{ object.label }}</span>
          </div>
        </template>

        <template v-else-if="object.type === 'character'">
          <div v-if="object.characterImage" class="w-full h-full relative">
            <img :src="object.characterImage" class="w-full h-full object-cover"
              :class="object.shape === 'circle' ? 'object-center' : 'object-contain'" draggable="false" />
            <div v-if="object.isEnemy" class="absolute inset-0 bg-red-900/20 pointer-events-none"></div>
          </div>

          <div class="absolute bottom-6 left-2 right-2 px-1">
            <div class="h-1.5 bg-slate-700 rounded-full overflow-hidden shadow-inner">
              <div
                class="h-full bg-gradient-to-r from-red-500 via-yellow-500 to-emerald-500 transition-all duration-500"
                :style="{ width: `${Math.min(100, object.health ?? 100)}%` }"></div>
            </div>
            <div class="text-center text-[9px] text-white/90 mt-1 font-bold drop-shadow-md">
              {{ object.health ?? 100 }} HP
            </div>
          </div>
          <div v-if="object.label && !object.characterImage && object.faceUp !== false"
            class="absolute bottom-1 left-0 right-0 text-center">
            <span class="text-[9px] px-1.5 py-0.5 rounded bg-black/50 text-white backdrop-blur-sm font-medium">{{
              object.label }}</span>
          </div>
        </template>

        <template v-else-if="object.type === 'dice'">
          <div
            class="w-full h-full flex flex-col items-center justify-center cursor-pointer relative select-none"
            :class="isRolling ? 'animate-spin-once' : 'hover:brightness-110 active:scale-95'"
            style="background: linear-gradient(145deg, #1e293b 0%, #0f172a 100%); border: 2px solid rgba(255,255,255,0.12);"
            @click.stop="rollDice">

            <!-- Dots for d6 -->
            <template v-if="(object.diceSides || 6) === 6">
              <div class="grid gap-1 p-2" style="grid-template-columns: repeat(3, 1fr); grid-template-rows: repeat(3, 1fr);"
                :style="{ width: `${Math.min(object.width, object.height) * 0.7}px`, height: `${Math.min(object.width, object.height) * 0.7}px` }">
                <div v-for="(hasDot, i) in diceDots" :key="i" class="flex items-center justify-center">
                  <div v-if="hasDot" class="rounded-full bg-white shadow-md"
                    :style="{ width: `${Math.max(4, Math.min(object.width, object.height) * 0.13)}px`, height: `${Math.max(4, Math.min(object.width, object.height) * 0.13)}px` }">
                  </div>
                </div>
              </div>
            </template>

            <!-- Number for non-d6 -->
            <template v-else>
              <div class="text-white font-black drop-shadow-lg leading-none"
                :style="{ fontSize: `${Math.min(object.width, object.height) * 0.42}px` }">
                {{ object.value || 1 }}
              </div>
            </template>

            <!-- Dice type badge -->
            <div class="absolute bottom-1.5 left-0 right-0 text-center">
              <span class="text-[9px] text-slate-400 font-bold tracking-widest uppercase">d{{ object.diceSides || 6 }}</span>
            </div>

            <!-- Roll hint -->
            <div v-if="!isRolling"
              class="absolute inset-0 flex items-center justify-center opacity-0 hover:opacity-100 transition-opacity duration-200 rounded-xl"
              style="background: rgba(139, 92, 246, 0.12);">
              <span class="text-[10px] text-violet-300 font-semibold">Бросить</span>
            </div>

            <!-- Rolling overlay -->
            <div v-if="isRolling"
              class="absolute inset-0 flex items-center justify-center rounded-xl"
              style="background: rgba(139, 92, 246, 0.15);">
              <div class="w-2 h-2 rounded-full bg-violet-400 animate-ping"></div>
            </div>
          </div>
        </template>

        <template v-else-if="object.type === 'counter'">
          <div
            class="w-full h-full flex flex-col items-center justify-center cursor-pointer transition-all duration-200 relative select-none"
            :style="{ background: `linear-gradient(135deg, ${object.color || '#f59e0b'}cc, ${object.color || '#f59e0b'}66)` }">
            <div class="text-white font-black drop-shadow-lg leading-none mb-1"
              :style="{ fontSize: `${Math.min(object.width || 50, object.height || 50) * 0.38}px` }">
              {{ object.count ?? 0 }}
            </div>
            <!-- +/- buttons -->
            <div class="flex gap-1.5">
              <button @click.stop="changeCounter(-1)"
                class="w-6 h-6 rounded-full bg-black/30 hover:bg-black/50 text-white font-bold text-sm flex items-center justify-center transition-colors border border-white/20 leading-none">
                −
              </button>
              <button @click.stop="changeCounter(1)"
                class="w-6 h-6 rounded-full bg-black/30 hover:bg-black/50 text-white font-bold text-sm flex items-center justify-center transition-colors border border-white/20 leading-none">
                +
              </button>
            </div>
            <div v-if="object.label" class="absolute bottom-1 left-0 right-0 text-center">
              <span class="text-[9px] px-1.5 py-0.5 rounded bg-black/40 text-white backdrop-blur-sm font-medium">{{ object.label }}</span>
            </div>
          </div>
        </template>

        <template v-else-if="object.url">
          <img :src="object.url" class="w-full h-full object-contain" draggable="false" />
        </template>

        <template v-else>
          <div v-if="object.label && object.faceUp !== false" class="absolute bottom-2 left-0 right-0 text-center">
            <span
              class="text-[10px] font-medium px-2 py-1 rounded-full bg-black/40 text-slate-200 backdrop-blur-sm border border-white/10">{{
              object.label }}</span>
          </div>
        </template>
      </div>

      <template v-if="isSelected">
        <div
          class="absolute -top-1.5 -left-1.5 w-3 h-3 rounded-full bg-violet-400 shadow-[0_0_12px_rgba(139,92,246,0.9)] border-2 border-slate-900">
        </div>
        <div
          class="absolute -top-1.5 -right-1.5 w-3 h-3 rounded-full bg-violet-400 shadow-[0_0_12px_rgba(139,92,246,0.9)] border-2 border-slate-900">
        </div>
        <div
          class="absolute -bottom-1.5 -left-1.5 w-3 h-3 rounded-full bg-violet-400 shadow-[0_0_12px_rgba(139,92,246,0.9)] border-2 border-slate-900">
        </div>
        <div
          class="absolute -bottom-1.5 -right-1.5 w-3 h-3 rounded-full bg-violet-400 shadow-[0_0_12px_rgba(139,92,246,0.9)] border-2 border-slate-900">
        </div>
      </template>

      <div
        class="absolute -top-14 left-1/2 -translate-x-1/2 flex gap-1.5 bg-slate-900/95 backdrop-blur-xl rounded-xl p-1.5 shadow-2xl border border-white/10 opacity-0 group-hover:opacity-100 transition-all duration-300 transform translate-y-2 group-hover:translate-y-0 z-30">
        <button v-if="object.type === 'card'" @click.stop="handleFlip"
          class="p-2 rounded-lg hover:bg-amber-500/20 text-slate-300 hover:text-amber-300 transition-colors"
          :title="object.faceUp === false ? 'Повернуть лицом вверх' : 'Повернуть лицом вниз'">
          <FlipVertical class="w-4 h-4" />
        </button>
        <button @click.stop="handleRotate"
          class="p-2 rounded-lg hover:bg-violet-500/20 text-slate-300 hover:text-violet-300 transition-colors"
          title="Повернуть">
          <RotateCw class="w-4 h-4" />
        </button>
        <button v-if="!isDeck" @click.stop="handleDuplicate"
          class="p-2 rounded-lg hover:bg-cyan-500/20 text-slate-300 hover:text-cyan-300 transition-colors"
          title="Копировать">
          <Copy class="w-4 h-4" />
        </button>
        <button v-if="object.type === 'card'" @click.stop="handleAddHand"
          class="p-2 rounded-lg hover:bg-orange-500/20 text-slate-300 hover:text-orange-300 transition-colors"
          title="Взять в руку">
          <Hand class="w-4 h-4" />
        </button>
        <button v-if="isDeck && deckCardCount > 0" @click.stop="handleDrawFromDeck"
          class="p-2 rounded-lg hover:bg-emerald-500/20 text-slate-300 hover:text-emerald-300 transition-colors"
          title="Достать карту на стол">
          <Plus class="w-4 h-4" />
        </button>
        <button v-if="isDeck && deckCardCount > 0" @click.stop="handleSecretDraw"
          class="p-2 rounded-lg hover:bg-indigo-500/20 text-slate-300 hover:text-indigo-300 transition-colors"
          title="Взять карту в руку тайно (другие видят только уменьшение колоды)">
          <EyeOff class="w-4 h-4" />
        </button>
        <button v-if="isDeck && deckCardCount > 1" @click.stop="handleShuffleDeck"
          class="p-2 rounded-lg hover:bg-blue-500/20 text-slate-300 hover:text-blue-300 transition-colors"
          title="Перемешать">
          <Shuffle class="w-4 h-4" />
        </button>
        <button v-if="isDeck && deckCardCount > 0" @click.stop="handleSpreadDeck"
          class="p-2 rounded-lg hover:bg-orange-500/20 text-slate-300 hover:text-orange-300 transition-colors"
          title="Разложить">
          <LayoutGrid class="w-4 h-4" />
        </button>
        <button @click.stop="handleDelete"
          class="p-2 rounded-lg hover:bg-red-500/20 text-slate-300 hover:text-red-400 transition-colors"
          title="Удалить">
          <Trash2 class="w-4 h-4" />
        </button>
      </div>
    </div>

    <Teleport to="body">
      <div v-if="showContextMenu"
        class="fixed bg-slate-900/95 backdrop-blur-xl rounded-2xl shadow-2xl py-2 z-[200] min-w-[220px] border border-white/10 animate-slide-in"
        :style="{ left: `${contextMenuPosition.x}px`, top: `${contextMenuPosition.y}px` }" @click.stop>
        <div
          class="px-4 py-2.5 text-xs font-semibold text-slate-400 border-b border-white/10 mb-1.5 flex items-center gap-2">
          <span class="w-2 h-2 rounded-full bg-violet-500"></span>
          {{ object.label || object.type }}
        </div>
        <button @click="handleDuplicate"
          class="w-full px-4 py-2.5 text-left text-sm text-slate-300 hover:bg-violet-500/10 hover:text-violet-300 flex items-center gap-3 transition-colors rounded-lg mx-1">
          <Copy class="w-4 h-4" /> Копировать
        </button>
        <button v-if="object.type === 'card'" @click="handleFlip"
          class="w-full px-4 py-2.5 text-left text-sm text-slate-300 hover:bg-amber-500/10 hover:text-amber-300 flex items-center gap-3 transition-colors rounded-lg mx-1">
          <FlipVertical class="w-4 h-4" /> {{ object.faceUp === false ? 'Повернуть лицом вверх' : 'Повернуть лицом вниз'
          }}
        </button>
        <button v-if="object.stackId" @click="emit('stack-remove', object.id); showContextMenu.value = false"
          class="w-full px-4 py-2.5 text-left text-sm text-slate-300 hover:bg-orange-500/10 hover:text-orange-300 flex items-center gap-3 transition-colors rounded-lg mx-1">
          <Layers class="w-4 h-4" /> Убрать из стопки
        </button>
        <button @click="toggleObjectLock"
          :class="['w-full px-4 py-2.5 text-left text-sm flex items-center gap-3 transition-colors rounded-lg mx-1', object.locked ? 'text-amber-400 hover:bg-amber-500/10' : 'text-slate-300 hover:bg-slate-500/10']">
          <Lock class="w-4 h-4" />
          {{ object.locked ? 'Открепить' : 'Закрепить' }}
        </button>
        <button @click="handleRotate"
          class="w-full px-4 py-2.5 text-left text-sm text-slate-300 hover:bg-cyan-500/10 hover:text-cyan-300 flex items-center gap-3 transition-colors rounded-lg mx-1">
          <RotateCw class="w-4 h-4" /> Повернуть на 90°
        </button>
        <hr class="border-white/10 my-1.5" />
        <button @click="handleDelete"
          class="w-full px-4 py-2.5 text-left text-sm text-red-400 hover:bg-red-500/10 flex items-center gap-3 transition-colors rounded-lg mx-1">
          <Trash2 class="w-4 h-4" /> Удалить
        </button>
        <button @click="closeContextMenu"
          class="w-full px-4 py-2 text-left text-xs text-slate-500 hover:text-slate-400 mt-1.5 rounded-lg mx-1">
          Закрыть
        </button>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.game-object {
  will-change: transform;
}
</style>