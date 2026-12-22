# AI English News Learning Assistant

個人使用的每日英文新聞學習網站。每天從 Google News RSS 取得新聞標題與摘要，使用 OpenAI 產生英文摘要及繁體中文翻譯、約三分鐘的雙人英文閒聊對話及翻譯，並挑選五個重點單字。網站也提供英文朗讀和來源新聞連結。對話會清楚標示為 AI 生成內容，並非新聞原文。

英文以現實生活和外國朋友、同事閒聊時會用到的自然表達為主。網站最小字級為 12px。使用者可在瀏覽器列印頁面並另存為 PDF。

網站是 Vue 產生的靜態頁面，不需要常駐伺服器或資料庫。Python pipeline 產生 JSON 和選用的 MP3，再由 Vite 打包網站。GitHub Actions 可每天產生並自動部署到 GitHub Pages。

## 功能

1. **Google News RSS 新聞摘要**：英文摘要、繁體中文翻譯、英文朗讀和來源新聞連結。
2. **AI 生成對話**：雙人英文日常閒聊、完整繁體中文翻譯和英文朗讀，頁面標示對話是 AI 生成內容，並非新聞原文。對話根據 Google News RSS 標題與摘要撰寫。
3. **五個重點單字**：中文意思、英文解釋、例句和 Cambridge 字典連結。

Pipeline 固定以 RSS 標題與摘要產生學習內容，不會擷取或儲存新聞全文，也不會把 RSS 摘要冒充新聞全文。

## 專案內容

```text
pipeline/                  Python 新聞及內容產生流程
  news/                    Google News RSS、連結解析及選用的新聞擷取
  llm/generate.py          OpenAI 學習內容生成
  schemas.py               Pydantic 輸出驗證
  tts.py                   Google Cloud Text-to-Speech
frontend/                  Vue 3、TypeScript、Vite 靜態網站
  public/sample/           清楚標示為虛構範例的內容
  public/data/             本機產生的 JSON 和音訊（不提交 Git）
.github/workflows/         每日產生內容並部署 GitHub Pages
tests/                     Python pipeline 測試
.env.example               本機環境變數範本
```

## 本機安裝

需要 Python 3.12、Node.js 22 和 npm。從 GitHub 取得專案後，請在專案根目錄開啟終端機。

Windows PowerShell：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

macOS / Linux：

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

## 第一次執行與本機預覽

先用範例資料啟動網站，不需要 API key，也不會產生 API 費用：

```powershell
# Windows，在專案根目錄
.\.venv\Scripts\python.exe -m pipeline.main --mock --no-audio
cd frontend
npm run dev
```

```bash
# macOS / Linux，在專案根目錄
.venv/bin/python -m pipeline.main --mock --no-audio
cd frontend
npm run dev
```

開啟終端機顯示的 Vite 網址。範例故事是虛構示範，頁面會清楚標示。輸出會寫入 `frontend/public/data/`。

正式產生今日新聞前，先把 `.env.example` 複製為專案根目錄的 `.env`，填入 `OPENAIAPIKEY`。之後在根目錄執行：

```powershell
.\.venv\Scripts\python.exe -m pipeline.main
```

```bash
.venv/bin/python -m pipeline.main
```

若不需要音訊，可加上 `--no-audio`。若今天已經產生過內容而要重新生成，可加上 `--force`。完成後重新整理本機網站即可看到內容。按「下載學習 PDF」會開啟瀏覽器列印視窗，選擇另存為 PDF。

### 環境變數

| 名稱 | 必要性 | 說明 |
| --- | --- | --- |
| `OPENAIAPIKEY` | 正式產生內容時必要 | OpenAI API key；只在 Python pipeline 使用，不會放進前端。 |
| `OPENAI_MODEL` | 選用 | 模型名稱，預設 `gpt-4o-mini`。 |
| `DAILY_LLM_CALL_BUDGET` | 選用 | 每次流程最多 OpenAI 呼叫次數，預設 2；設為 1 可停用一次 JSON 修正呼叫。它不是金額上限，請在供應商控制台另設用量警示。 |
| `GOOGLE_APPLICATION_CREDENTIALS` | 產生音訊時選用 | Google Cloud service account JSON 憑證檔路徑；須先啟用 Text-to-Speech API。沒有設定時仍可產生文字內容。 |
| `TTS_VOICE` | 選用 | 英文朗讀語音，預設 `en-US-Neural2-D`。 |

OpenAI 和 Google TTS 依供應商費率計費。範例模式及測試不呼叫這些服務。

## 測試與建置

在專案根目錄執行 Python 測試：

```powershell
.\.venv\Scripts\python.exe -m pytest
```

```bash
.venv/bin/python -m pytest
```

前端測試和正式建置：

```bash
cd frontend
npm test
npm run build
```

建置後的靜態網站位於 `frontend/dist/`。可用 `npm run preview` 在本機預覽建置結果。

## 部署到 GitHub Pages 並每日更新

Repository 已包含 `.github/workflows/daily-content.yml`。每日排程會在 **23:00 UTC（台灣時間隔日 07:00）** 執行，產生當日內容、建置 Vue 網站，並部署到 GitHub Pages。GitHub Actions 排程偶爾可能延遲；流程會使用台灣當地日期產生內容。

首次設定步驟：

1. 在 GitHub 建立 repository，將專案提交並推送至預設分支（通常是 `main`）。確保 `.github/workflows/daily-content.yml` 已在預設分支。
2. 在 repository 開啟 **Settings → Pages**，將 **Build and deployment → Source** 設成 **GitHub Actions**。
3. 開啟 **Settings → Secrets and variables → Actions**，在 **Repository secrets** 新增 `OPENAIAPIKEY`，貼上 OpenAI API key。
4. 若要每日產生朗讀音訊，新增 `GCP_CREDENTIALS_JSON` repository secret，值為完整 Google Cloud service account JSON。先在 Google Cloud 啟用 Text-to-Speech API。不設定此 secret 時，文字內容仍會更新，朗讀音訊則不會產生。
5. 回到 **Actions**，確認允許 repository 執行 workflows。可手動啟動 **Generate and deploy daily learning site** workflow，確認首度部署成功。
6. 完成後從 **Settings → Pages** 開啟 GitHub 提供的網站網址。

每日 workflow 會自動部署最新版頁面與當日 JSON / MP3，不需手動下載 artifact 或再觸發另一個部署流程。若要立即更新，在 Actions 選擇 **Generate and deploy daily learning site → Run workflow**；`force` 選項可略過「今日已產生」檢查並重新產生。排程只會在預設分支上的 workflow 執行。

workflow 透過 GitHub Pages 官方 Actions 部署，權限限於讀取 repository、寫入 Pages 與取得 OIDC token。不要將 `.env`、API key 或 Google 憑證提交到 Git。`frontend/public/data/` 已加入 `.gitignore`，正式內容由 Actions 產生並隨網站部署。

## 注意事項

- RSS 摘要和來源網站內容可能變動或不可用；內容品質取決於 RSS 資料及模型生成結果，請點選原文核對重要資訊。
- GitHub Pages 網站是公開網站。部署後，網站訪客可讀取當日生成的新聞學習內容；API 憑證不會放入網站。
- 每日排程會呼叫 OpenAI；啟用音訊時也會呼叫 Google Cloud TTS。請自行設定供應商帳務預算和用量警示。
