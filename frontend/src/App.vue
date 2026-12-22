<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import type { DailyContent } from './types'
import AudioControls from './components/AudioControls.vue'

const content = ref<DailyContent | null>(null)
const error = ref('')
const showTranslation = ref(false)
const showArticleTranslation = ref(false)
const loading = ref(true)
const rate = ref(1)
const dateLabel = computed(() => content.value ? new Intl.DateTimeFormat('zh-TW',{dateStyle:'long',timeZone:'Asia/Taipei'}).format(new Date(`${content.value.date}T12:00:00+08:00`)) : '')
const dataBase = import.meta.env.BASE_URL + 'data/'
onMounted(async () => {
  try {
    const response = await fetch(`${dataBase}daily.json`)
    if (!response.ok) throw new Error('今日學習資料尚未產生，請稍後再試或啟用範例模式。')
    let json: DailyContent
    try { json = await response.json() as DailyContent }
    catch { throw new Error('學習資料格式無效，請重新產生 daily.json。') }
    const validHttpUrl = (value:string) => { try { return ['https:','http:'].includes(new URL(value).protocol) } catch { return false } }
    const requiredText = (value:unknown) => typeof value === 'string' && value.trim().length > 0
    const validWords = Array.isArray(json.vocabularies) && json.vocabularies.length === 5 && json.vocabularies.every(item => item && ['word','part_of_speech','meaning_zh_tw','definition','example','example_zh_tw'].every(key => requiredText(item[key as keyof typeof item])) && validHttpUrl(item.cambridge_url))
    if (!requiredText(json.date) || !requiredText(json.category) || !requiredText(json.summary_en) || !requiredText(json.summary_zh_tw) || !requiredText(json.brief_en) || !requiredText(json.dialogue_en) || !requiredText(json.dialogue_zh_tw) || !requiredText(json.article?.title) || !requiredText(json.article?.publisher) || !validHttpUrl(json.article?.url) || !validWords) throw new Error('學習資料格式不完整。')
    content.value = json
  } catch (e) { error.value = e instanceof Error ? e.message : '無法載入學習內容。' }
  finally { loading.value = false }
})
function setRate(value:number) { rate.value=value }
function printPdf() { window.print() }
</script>

<template>
  <main class="shell">
    <header class="topbar"><a class="brand" href="#top"><span class="brand-mark">Aa</span><span>Daily English<span class="brand-sub">NEWS LEARNING ASSISTANT</span></span></a><span class="date-pill">{{ dateLabel || '每日英文' }}</span></header>
    <section v-if="loading" class="notice">正在載入今日學習內容…</section>
    <section v-else-if="error" class="notice error"><strong>目前無法顯示內容</strong><p>{{ error }}</p><p>如果是第一次啟動，請先在專案根目錄執行 <code>.venv\Scripts\python.exe -m pipeline.main --mock</code>。</p></section>
    <template v-else-if="content">
      <section class="hero" id="top"><div><div class="eyebrow font-medium">{{ content.weekday }} · {{ content.category }}</div><h1><em>News Focus Every Day</em></h1><p class="hero-note">每天讀一則英文新聞，練習用英文自然聊一聊。</p></div><div class="hero-index"><span>DAILY</span><b>{{ content.date.slice(5).replace('-',' / ') }}</b><small>TAIPEI · {{ content.category }}</small></div></section>
      <div v-if="content.content_type==='sample'" class="sample-banner">範例資料 · 示意內容，並非即時新聞</div>
      <section class="summary-grid"><article class="panel summary-panel"><div class="section-kicker">01 / GOOGLE NEWS RSS SUMMARY <button class="toggle" @click="showTranslation=!showTranslation">{{ showTranslation?'隱藏翻譯':'顯示中文' }}</button></div><h2>In brief</h2><p class="summary-en">{{ content.summary_en }}</p><p v-if="showTranslation" class="translation">{{ content.summary_zh_tw }}</p><p class="translation print-only">{{ content.summary_zh_tw }}</p><AudioControls label="Summary audio" :src="content.audio?.summary ? dataBase+content.audio.summary : ''" :rate="rate" @rate="setRate" /><a class="text-link" :href="content.article.url" target="_blank" rel="noopener noreferrer">查看來源新聞連結 ↗</a></article><aside class="panel insight"><span class="insight-icon">✳</span><div class="section-kicker">LEARNING NOTE</div><p>摘要根據 Google News RSS 標題與摘要整理。接著用輕鬆的英文，和朋友聊聊這則新聞。</p></aside></section>
      <section class="panel translation-panel"><div class="section-kicker">02 / AI-GENERATED CONVERSATION <button class="toggle" @click="showArticleTranslation=!showArticleTranslation">{{ showArticleTranslation?'隱藏翻譯':'顯示繁中翻譯' }}</button></div><div class="ai-disclaimer">AI 生成雙人對話 · 根據 Google News RSS 標題與摘要撰寫</div><h2>Talk it over</h2><p class="article-text">{{ content.dialogue_en }}</p><p v-if="showArticleTranslation" class="zh-copy">{{ content.dialogue_zh_tw }}</p><p v-else class="muted screen-only">展開繁體中文翻譯，搭配英文練習。</p><p class="zh-copy print-only">{{ content.dialogue_zh_tw }}</p><AudioControls label="Conversation audio" :src="content.audio?.dialogue ? dataBase+content.audio.dialogue : ''" :rate="rate" @rate="setRate" /></section>
      <section class="vocab-section"><div class="section-kicker">03 / WORDS TO KEEP <span>5 WORDS · {{ content.category }}</span></div><div class="vocab-grid"><article v-for="(item,index) in content.vocabularies" :key="item.word" class="vocab-card"><div class="word-top"><span class="word-index">0{{ index+1 }}</span><span class="part">{{ item.part_of_speech }}</span></div><h3>{{ item.word }}</h3><p class="meaning">{{ item.meaning_zh_tw }}</p><p class="definition">{{ item.definition }}</p><div class="example"><p>{{ item.example }}</p><small>{{ item.example_zh_tw }}</small></div><a class="dictionary-link" :href="item.cambridge_url" target="_blank" rel="noopener noreferrer">View in Cambridge Dictionary ↗</a></article></div></section>
      <section class="download panel"><div><div class="section-kicker">TAKE IT WITH YOU</div><h2>Keep learning, offline.</h2><p>下載適合列印的今日學習講義。</p></div><button class="primary-button" @click="printPdf">下載學習 PDF <span>↗</span></button></section>
    </template>
    <footer>Made for curious minds <span>·</span> AI English News Learning Assistant</footer>
  </main>
</template>
