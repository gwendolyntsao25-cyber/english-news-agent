<script setup lang="ts">
import { ref, watch } from 'vue'
const props = defineProps<{ label:string; src?:string; rate:number }>()
const emit = defineEmits<{ rate:[value:number] }>()
const player = ref<HTMLAudioElement>()
watch(() => props.rate, value => { if(player.value) player.value.playbackRate=value })
function restart(){ if(player.value){player.value.currentTime=0; void player.value.play()} }
</script>
<template>
  <div class="audio-control">
    <div class="audio-label"><span class="sound-dot"></span>{{ label }}</div>
    <audio v-if="src" ref="player" :src="src" preload="none"></audio>
    <div v-if="src" class="audio-buttons">
      <button aria-label="播放" @click="player && (player.playbackRate=rate,player.play())">▶</button>
      <button aria-label="暫停" @click="player?.pause()">Ⅱ</button>
      <button aria-label="重新播放" @click="restart">↻</button>
      <select :value="rate" aria-label="播放速度" @change="emit('rate',Number(($event.target as HTMLSelectElement).value))"><option value="0.75">0.75×</option><option value="1">1.0×</option><option value="1.25">1.25×</option></select>
    </div>
    <span v-else class="audio-unavailable">音訊尚未產生</span>
  </div>
</template>
