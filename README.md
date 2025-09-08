# YouTube 繁體字幕輔助學習工具

以 **Tkinter** 製作的桌面應用（`main.py`），幫你：
- 用 **yt-dlp** 下載 YouTube 影片（可選擇 mp4 / webm / mkv / 自動 / 任何）。
- （可選）輸入起訖時間 `HH:MM:SS` 只抓需要的片段。
- 用 **OpenAI Whisper** 自動產生 **SRT 字幕**（支援語言下拉選單；*選 `auto` 會**不**生成字幕*）。
- 用 **googletrans** 翻譯為 **繁體中文**，並輸出**雙語 SRT**（英文 + 中文）。若 Google 翻譯失敗，會退回到**簡易字典翻譯**以確保流程不中斷（僅示範性質）。
- 自動在畫面**下方新增黑邊並置中燒入字幕**（可調底邊距與字體大小）。
- 提供工具按鈕：**測試依賴項**、**列出可用格式**、**測試裁切**（10 秒驗證）。
- 內建**進度條 + 百分比**與詳盡日誌輸出。

> ⚠️ 目前 UI 的「字幕格式（.srt / .vtt / .ass）」僅顯示，實際輸出與流程以 **SRT** 為主；「擷取生字 / 顯示例句」為**預留開關**，尚未實作語言學習功能。

---

## 目錄
- [環境需求](#環境需求)
- [安裝](#安裝)
- [快速開始](#快速開始)
- [主要功能與流程](#主要功能與流程)
- [輸出與檔名規則](#輸出與檔名規則)
- [常見問題](#常見問題)
- [開發筆記](#開發筆記)
- [授權與致謝](#授權與致謝)

---

## 環境需求

- **作業系統**：Windows / macOS / Linux
- **Python**：3.9+（需含 `tkinter`）
- **FFmpeg**：可在命令列呼叫 `ffmpeg` / `ffprobe`
- **必要套件**：
  - `yt-dlp`
  - `openai-whisper`（需 PyTorch，安裝 whisper 後若缺 `torch` 請依平台指引安裝）
  - `googletrans==4.0.0rc1`

---

## 安裝

1) 建議先更新 pip：
```bash
python -m pip install -U pip
```

2) 安裝 Python 套件：
```bash
pip install yt-dlp openai-whisper googletrans==4.0.0rc1
# 若匯入 whisper 時缺少 torch，請依 https://pytorch.org/ 的指引安裝對應版本
```

3) 安裝 FFmpeg（擇一）：
- Windows：至 ffmpeg.org 下載並將 `bin` 路徑加入 **PATH**
- macOS：`brew install ffmpeg`
- Linux：`sudo apt install ffmpeg`（或使用發行版套件管理器）

---

## 快速開始

```bash
python main.py
```

執行後會自動**檢查依賴項**並開啟 GUI。

在主畫面依序：
1. 貼上 **YouTube 網址**
2. （可選）設定 **起始 / 結束時間**（格式 `HH:MM:SS`；留空 = 整部）
3. 選擇 **語音辨識語言**（預設 `en`；**選 `auto` 將不進行轉錄與產生字幕**）
4. 選擇 **翻譯語言**（`繁體中文` 會自動生成**雙語 SRT**）
5. 選擇 **字幕格式**（顯示用；實作以 SRT 為主）
6. 選擇 **影片格式**（`自動選擇`/`mp4`/`webm`/`mkv`/`任何格式`）
7. 視需要勾選：**跳過音視訊合併**、**跳過時間裁切**（其他兩項為預留）
8. 按 **下載**

> 介面右下方提供：**測試依賴項**、**測試格式**（列出該影片可下載格式）、**測試裁切**（對現有 mp4 做 10 秒試切）。

---

## 主要功能與流程

### 1) 下載與裁切
- 使用 **yt-dlp** 下載最佳可用格式；若選擇 `mp4`/`webm`/`mkv` 會優先該副檔名。
- 可輸入 `開始/結束` 時間；若時間格式有誤，會**跳過裁切**並保留原片。
- 下載路徑固定為專案目錄下 **`downloads/`**。

### 2) 音訊檢查與合併
- 下載後以 `ffprobe` 檢查影音流。
- 若僅有視訊流（無音訊），會自動以 `anullsrc` 產生**靜音音軌**並合併為 `*_with_audio.mp4`（可勾選「跳過音視訊合併」略過此步）。

### 3) 轉錄（Whisper）
- 預設語言 `en`，因此**會產生 SRT**：`<標題>_captions.srt`。
- 若語言選 `auto`，會**跳過轉錄**（不產生字幕）。
- 首次執行 Whisper 會下載模型，時間視網速而定。安裝了具備 CUDA 的 PyTorch 時，Whisper 可自動使用 GPU。

### 4) 翻譯（googletrans）與雙語 SRT
- 選擇翻譯為「繁體中文」時，會生成 **`*_captions_bilingual.srt`**（英文在上、中文在下）。
- 若 Google 翻譯出錯，會退回**簡易字典翻譯**（僅示範功能，品質有限）。

### 5) 底部黑邊燒字
- 以 FFmpeg 自動在畫面**底部新增黑邊**並**置中燒入 SRT**（可調整邊距與字體大小）。
- 成功燒字後，輸出同在 `downloads/`。

---

## 輸出與檔名規則

- 下載影片：`downloads/<YouTube 標題>.<ext>`
- 轉錄字幕：`downloads/<標題>_captions.srt`
- 雙語字幕：`downloads/<標題>_captions_bilingual.srt`
- 燒字後影片：`downloads/<原影片檔名>_<字幕檔名>.mp4`  
  例：`MyVideo_MyVideo_captions_bilingual.mp4`

> 「測試裁切」功能會在 `downloads/` 產生 `*_test_trimmed.mp4`。

---

## 常見問題

- **找不到 FFmpeg / yt-dlp / whisper / googletrans**
  - 先執行視窗中的 **「測試依賴項」** 看提示，再依建議安裝：  
    `pip install yt-dlp`、`pip install openai-whisper`、`pip install googletrans==4.0.0rc1`；
    並確認 FFmpeg 已安裝且在 PATH 中。

- **Whisper 速度慢 / 第一次很久**
  - 首次會下載模型；之後會快很多。若裝有 GPU（CUDA）與對應 PyTorch，速度更快。

- **Windows 主控台亂碼**
  - 程式呼叫 FFmpeg 已使用 `encoding='utf-8', errors='ignore'`，可避開多數解碼問題。

- **選了 `auto` 為何沒有字幕？**
  - `auto` 設計為**不進行**轉錄（便於僅下載影片）。要產生字幕請選特定語言（如 `en`/`zh-TW`/`ja` 等）。

---

## 開發筆記

- 入口點：`main()` → `YouTubeSubtitleTool`（Tkinter GUI）。
- 核心流程：`download_video_audio()` → （可選）`transcribe_audio_to_srt()` → `translate_srt_with_google_translate()` → `burn_subtitles_bottom()`。
- 輔助工具：`list_available_formats()`（列出可下載格式）、`test_dependencies()`/`print_dependency_status()`、`check_and_merge_video()`（自動補靜音音軌）。
- 預留功能：`擷取生字`、`顯示例句`。

---

## 授權與致謝

- 授權：未設定（如需開源，建議新增 `LICENSE`）。
- 第三方：**yt-dlp**、**FFmpeg**、**OpenAI Whisper**、**googletrans**（及其相依）。

---

### 貢獻
歡迎送 PR / Issues 改進功能與文件。

