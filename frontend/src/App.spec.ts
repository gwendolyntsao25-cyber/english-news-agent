import { createApp, nextTick } from 'vue'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App.vue'
import AudioControls from './components/AudioControls.vue'
import sample from '../public/sample/daily.json'

let app: ReturnType<typeof createApp> | undefined
let root: HTMLDivElement

async function mount(component: Parameters<typeof createApp>[0], props = {}) {
  root = document.createElement('div')
  document.body.append(root)
  app = createApp(component, props)
  app.mount(root)
  await Promise.resolve()
  await nextTick()
  await nextTick()
  return root
}

describe('daily learning page', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok:true, json:async()=>sample }))
  })
  afterEach(() => { app?.unmount(); root?.remove(); vi.unstubAllGlobals() })

  it('renders five vocabulary cards and reveals Chinese translations', async () => {
    const page = await mount(App)
    expect(page.querySelectorAll('.vocab-card')).toHaveLength(5)
    expect(page.textContent).toContain('Sample: A community library')
    expect(page.querySelector('h2')?.textContent).toBe('Sample: A community library opens a free technology workshop')
    expect(page.querySelector('.translation-panel h2')?.textContent).toBe('Read the full article')
    expect(page.querySelector('.article-text')?.textContent).toBe(sample.article.content)
    ;(page.querySelector('.summary-panel .toggle') as HTMLButtonElement).click()
    await nextTick()
    expect(page.querySelector('.summary-panel p.translation:not(.print-only)')?.textContent).toBe(sample.summary_zh_tw)
    expect(page.querySelector('.translation-panel p.zh-copy:not(.print-only)')).toBeNull()
    ;(page.querySelector('.translation-panel .toggle') as HTMLButtonElement).click()
    await nextTick()
    expect(page.querySelector('.translation-panel p.zh-copy:not(.print-only)')?.textContent).toBe(sample.translation_zh_tw)
    expect(page.textContent).toContain('WORDS TO KEEP')
  })

  it('shows a clear error when daily JSON is missing', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok:false }))
    const page = await mount(App)
    await new Promise(resolve => setTimeout(resolve, 0))
    await nextTick()
    expect(page.textContent).toContain('目前無法顯示內容')
    expect(page.textContent).toContain('尚未產生')
  })

  it('rejects incomplete daily content instead of rendering broken cards', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok:true, json:async()=>({ ...sample, vocabularies:[] }) }))
    const page = await mount(App)
    await new Promise(resolve => setTimeout(resolve, 0))
    await nextTick()
    expect(page.textContent).toContain('學習資料格式不完整')
  })

  it('provides play, pause, restart and speed controls when audio exists', async () => {
    const page = await mount(AudioControls, { label:'Summary audio', src:'/summary.mp3', rate:1 })
    expect(page.querySelectorAll('button')).toHaveLength(3)
    expect(page.querySelectorAll('select option')).toHaveLength(3)
  })

  it('starts browser print for the learning PDF', async () => {
    const print = vi.fn()
    vi.stubGlobal('print', print)
    const page = await mount(App)
    ;(page.querySelector('.primary-button') as HTMLButtonElement).click()
    expect(print).toHaveBeenCalledOnce()
  })
})
