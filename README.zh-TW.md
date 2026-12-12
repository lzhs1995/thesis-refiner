<div align="center">

<img src="assets/logo.svg" alt="Thesis Refiner 論文精煉助手" width="720">

# Thesis Refiner · 論文精煉助手

**讓 AI agent 以可重複的流程，把論文主張對回資料、用 NotebookLM 審閱凍結的 PDF，再於本地核驗結果。**

[![Offline contracts](https://github.com/lzhs1995/thesis-refiner/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/lzhs1995/thesis-refiner/actions/workflows/test.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-39744b)](https://github.com/lzhs1995/thesis-refiner/blob/main/LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-356484)
![POSIX with fcntl](https://img.shields.io/badge/POSIX-fcntl-555)

[English](README.md) · 繁體中文

[觀看示範](#demo) · [功能](#features) · [架構](#architecture) · [開始使用](#start) · [不做什麼](#boundaries) · [自我檢查](#check) · [相關專案](#related-projects) · [更新紀錄](#更新紀錄) · [引用](#引用) · [Star 歷史](#star-歷史)

<img src="assets/hero.svg" alt="審閱循環示意圖：01 凍結候選稿（DOCX + PDF），02 在 NotebookLM 按主題審閱，03 在本機核對文字與表格，04 對同一份凍結 PDF 複審，05 交付檔案與紀錄；以獨立對話完成兩輪完整審查" width="960">

<sub>審閱流程示意圖，不含任何文稿資料。</sub>

</div>

**線上審閱前：** NotebookLM 需要 Google 帳號，此流程會將文稿來源上傳至 Google。請先確認材料允許上傳，包括未發表內容或受限制的研究資料。單獨試用本地檢查不需要 Google 帳號。詳見[安全與資料處理](SECURITY.md)。

Thesis Refiner 為 AI agent 提供可重複執行的流程：將論文主張對回資料與分析、修訂文稿、審閱凍結版本的 PDF，最後整理可核驗的交付。研究與寫作由 agent 完成；程式負責檢查檔案身分、證據契約、額度、審閱紀錄及交付一致性。紀錄格式正確，不等於科學結論已經成立。

<a id="demo"></a>

## 示範

<a href="https://www.youtube.com/watch?v=SltgxIEEnI0"><img src="https://i.ytimg.com/vi/SltgxIEEnI0/maxresdefault.jpg" alt="修訂文字，也核對數字來源" width="400"></a> <a href="https://www.youtube.com/watch?v=hlrzT_IOQVk"><img src="https://i.ytimg.com/vi/hlrzT_IOQVk/maxresdefault.jpg" alt="合成短章的數字溯源與修訂" width="400"></a>
<br><sub>修訂文字，也核對數字來源（0:34）· 合成短章的數字溯源與修訂（4:16）· English / 繁體中文字幕 · 合成短章</sub>

以合成短章與 Codex 彩排修訂產物示範本地數字溯源，保留原稿的失敗檢查並展示修訂後結果；本片未重跑統計模型，也未執行 NotebookLM 複核。兩支影片皆為無聲剪輯版，附繁中／英文燒錄字幕。

## 為什麼用

| 沒有它 | 有了 Thesis Refiner |
| --- | --- |
| 文稿裡的數字對不上它所來自的分析輸出。 | 審閱前，把每項實證主張追溯至資料、變數、樣本定義、模型規格與輸出。 |
| 模型說讀完了整份 PDF，你卻無法知道它實際看了哪些內容。 | 章名、HTTP 200、串流完成或模型自述都不算數；正式終驗要求在同一凍結 PDF 上，以獨立對話完成兩輪完整審查。 |
| 審閱意見把真實問題和模型誤報混在一起。 | 每項意見都對回凍結文稿，分成真實文稿問題、模型誤報、經核實而保留的內容，或覆蓋缺口。 |

<a id="features"></a>

## 功能

<p align="center"><img src="assets/features-overview.png" width="100%" alt="圖 1：六格編號的終端畫面。1 短章寫 121 人，原始 CSV 只有 120 個 ID；2 empirical_trace.py 回報 pass false、NUMERICAL_MISMATCH 與 OPEN；3 修訂依據表；4 短章差異；5 同一檢查器對修訂後的表格回報 pass true 與 CLOSED；6 原始檔案仍是修訂前記錄的雜湊"></p>
<p align="center">圖 1. 一份合成短章的溯源、修訂與複查（取自<a href="https://www.youtube.com/watch?v=hlrzT_IOQVk">合成短章的數字溯源與修訂</a>影片畫面）</p>

畫面只經裁切、縮放與標框。短章與資料均為合成。終端執行的是提交 `5e7479c` 的 `scripts/empirical_trace.py`，該檔在 `main` 上沒有改動。修訂由 Codex 在彩排時撰寫。沒有重跑統計模型，也沒有使用 NotebookLM。圖內文字為英文。

1. **把主張對回原始資料。** 短章寫樣本 121 人、第 0 組 58 人。清點 CSV 得到 120 個不重複的人員 ID：第 0 組 57 人，第 1 組 63 人。
2. **執行數字溯源。** `scripts/empirical_trace.py` 把短章聲稱的表格對回資料，回報 `"pass": false`、`NUMERICAL_MISMATCH` 與狀態 `OPEN`，結束碼為 2。
3. **每處修改都附證據。** 修訂依據逐項列出原主張、修訂內容與證據。
4. **修訂短章。** 差異顯示人數已改正，並刪去「組別造成分數差異」一句。隨機產生的組別無法支持這個因果主張。
5. **用同一檢查器複查。** 對修訂後的表格，檢查器回報 `"pass": true`、`max_absolute_error` 為 `"0"`、`"tolerance_modified": false` 與狀態 `CLOSED`。檢查器不執行模型，因此 `full_reproduction` 仍為 `false`。
6. **保留原始檔案。** 修訂前，`REVISION-START.json` 記下每個原始檔案的 SHA-256。修訂後，原短章、聲稱表格與第一次審核結果的雜湊仍與記錄相同。

<a id="architecture"></a>

## 架構

<p align="center"><a href="assets/architecture.svg"><img src="assets/architecture.png" width="100%" alt="圖 2：左側為離線檢查：1 私有任務目錄，2 workflow.py inventory，3 empirical_trace.py，4 workflow.py audit-chain、affected 與 acceptance，5 delivery_manifest.py 與 delivery_audit.py。右側為選用的 NotebookLM 路徑：6 nlm_sdk_entry.py，7 multi-agent-collaboration 的 resource_broker.py，8 網路防護，9 單次嘗試的 HTTPS 接縫，10 NotebookLM"></a></p>
<p align="center">圖 2. 離線檢查與選用的 NotebookLM 路徑（main 05f33ac）</p>

實線表示請求或寫入，虛線表示結果或讀取；編號與方框對應。圖內文字為英文。

- **離線檢查（1–5）。** 研究者把文稿、Word 匯出的 PDF、資料、模型輸出與審閱紀錄放在私有任務目錄（1）。`workflow.py inventory` 列出 DOCX 的段落、表格、公式與圖，附 SHA-256（2）。`empirical_trace.py` 把聲稱的表格儲存格對回資料，回報 `OPEN`、`CLOSED_WITH_DOCUMENTED_PARTIALS` 或 `CLOSED`；它不執行模型，也不修改容差（3）。`workflow.py audit-chain`、`affected` 與 `acceptance` 串起數字裁決、修改波及的節點與審閱輪次；證據鏈、溯源與每份文件都通過時，終驗才為 `COMPLETE`（4）。`delivery_manifest.py` 核對交付清單或 ZIP，`delivery_audit.py` 離線檢查 DOCX 衍生檔（5）。
- **選用的 NotebookLM 複核（6–10）。** `nlm_sdk_entry.py prepare` 與 `run` 核對輸入、釘選的 SDK 檔案樹與路線政策，使用已綁定的快取帳號，拒絕登入與權杖更新（6）。每次執行向 [multi-agent-collaboration](https://github.com/lzhs1995/multi-agent-collaboration) 的 `scripts/resource_broker.py` 取得帳號租約與額度（7）。`nlm_route_gate.py` 在送出前核對固定的本機代理；若你啟用客戶端 hook，`nlm_network_guard.py` 只允許釘選的入口連網（8）。在 `nlm_sdk_adapter_v3.py` 裡，由釘選的 SDK 建構請求，並在 SDK 送出前攔下；接著由 adapter 向 `notebooklm.google.com` 只送一次、不重試，並封存 HTTP 紀錄與原始回應（9、10）。解析後的回答與引用回到審閱紀錄，供終驗檢查（4）。

<a id="start"></a>

## 開始使用

**交給 agent**

> 我已把 thesis-refiner 複製到 /path/to/thesis-refiner。請讀它的 SKILL.md 和 docs/agent-quickstart.md，然後對我的私有任務目錄 /path/to/task 做一次範圍明確的本地清點，並告訴我在送出任何 NotebookLM 請求前你會檢查哪些項目。

把工作副本中 [SKILL.md](SKILL.md) 的絕對路徑交給 agent；第一次使用見 [Agent 快速上手](docs/agent-quickstart.md)。文稿、證據與檢查點放在獨立私有任務目錄；先完成本地清點，再准入線上請求。

**執行離線測試**（需提供 `fcntl` 的 POSIX 系統，不支援原生 Windows）

```bash
git clone https://github.com/lzhs1995/thesis-refiner.git && cd thesis-refiner
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements-test.txt
python -B -m unittest discover -s tests -v
```

這就是 CI 在 `main` 上執行的命令，使用 Python 3.10 與 3.12 及 Node.js 22；部分測試會用 `node` 執行 hook。安裝相依套件時會使用套件索引；測試本身不提交 NotebookLM 查詢。跨儲存庫整合測試預設跳過，除非旁邊有相容的 multi-agent-collaboration 工作副本，或 `COLLABORATION_BROKER` 指向它的 `scripts/resource_broker.py`。

若要改為重現 2026-11-10 文件所核對的執行期基線，請在 `cd thesis-refiner` 之後執行 `git checkout --detach c2e14fc86aa51a1efa6cee98fc0c802a02850bba`。該版本早於 NotebookLM SDK 傳輸（#60）與兩個選用技能（#66、#69），其中的 README 仍是舊版，請另外保留本指南頁面。

完整測試命令需要提供 `fcntl` 的 POSIX 環境，因為安裝測試會實際執行檔案鎖定。這套完整測試不支援原生 Windows；僅更換虛擬環境啟用命令不能消除這項要求。測試也不代表原生 Word 自動化或 NotebookLM 線上傳輸已可用。

## 審閱流程

1. **凍結候選稿。** 明確指定 Word 文稿、匯出的 PDF、來源檔案及雜湊。將實證主張追溯至資料、變數、樣本定義、模型規格與輸出，另外備份研究原件，並在具名副本上操作。
2. **按專題審閱。** 將 NotebookLM 綁定至已核收的 PDF／來源，依約定範圍檢查理論與方法、資料圖表、結構、語言術語、引文及格式六個主題。保存原始回答與原生引用。
3. **在本地核驗。** 將引用文字與結構化表格對回凍結文稿，區分真實文稿問題、模型誤報、經核實而保留的內容，以及覆蓋缺口。視覺問題須查看實際渲染頁面；純文字抽取不能證明版面有缺陷。
4. **對同版稿再複審。** 正式終驗要求在同一凍結 PDF／來源上，以獨立對話完成兩輪完整審查。列出章名、HTTP 200、串流完成或模型自稱讀完整篇，都不能直接證明覆蓋。修訂改變文稿後，須綁定新版本，並使受影響的舊檢查失效。
5. **交付證據。** 提供目前有效資產、檔案指紋、問題處置、原始審閱紀錄、本地裁定與實際資源歸還回執。只關閉已核實的事項。

詳細規則見[兩個交叉推進的工作循環](references/dual-loop-workflow.md)、[審查與帳號額度](references/nlm-review-and-budget.md)及[交付契約](references/delivery-contract.md)。

## 儲存庫內容

| 部分 | 用途 |
| --- | --- |
| [SKILL.md](SKILL.md) 與 [references](references/) | 實證追溯、修訂、審查及恢復的任務規則 |
| [scripts](scripts/) 與 [schemas](schemas/) | 本地驗證、任務檢查點、帳號額度控制及交付檢查 |
| [tests](tests/) | 合成資料的離線契約測試，包含本機迴路 TLS 探測 |
| [skills](https://github.com/lzhs1995/thesis-refiner/tree/main/skills) | 選用的 Spatial Reproduction Audit 與 Census Source Trace 技能，各附離線工具與合成資料 |
| [adapters](adapters/) 與 [hooks](hooks/) | 需要明確配置與驗證的客戶端整合材料 |
| [CHANGELOG.md](CHANGELOG.md) | 版本歷史及已記錄的驗證邊界 |

## 三個互補專案

核查既有空間研究時，可直接讓 agent 讀取選用的 [Spatial Reproduction Audit 技能](skills/spatial-reproduction-audit/README.md)，搭配包外的私有專案綁定，檢查樣本與權重順序、估計量、自訂公式及歷史證據。它沿用獲授權的專案腳本，不安裝模型執行器，也不變更在途論文任務。

人口普查與統計年鑑取件可選用 [Census Source Trace 技能](skills/census-source-trace/README.zh-TW.md)，沿用既有授權工具定位來源、復用已驗下載，登記頁碼／儲存格、單位、年份、地域及口徑，並分開記錄候選審核與研究正式採用。已有一次 Codex 離線虛構範例演練；它不是盲測，也不證明線上取件或 Claude／Gemini 已實際運作。

| 專案 | 用途 | 在本流程中的需要時機 |
| --- | --- | --- |
| **Thesis Refiner** | 證據追溯、文稿審閱與本地裁定 | 研究流程及獨立本地檢查可從這裡開始 |
| [OfficeCLI Academic Word](https://github.com/lzhs1995/officecli-word-revision) | 文件檢查、修訂及支援的 Word 操作 | 本地審閱可選用；流程進入 Word／Zotero 階段時，須先驗證其原生工具 |
| [Multi-Agent Collaboration](https://github.com/lzhs1995/multi-agent-collaboration) | Agent 協作、交接及共用資源控制 | 閱讀規則與獨立檢查可選用；本倉的共用帳號 NotebookLM 執行器需要它 |

每個專案都有獨立安裝方式，可用於各自文件說明的任務；離線入門不必同時安裝三個專案。組合使用須核相容版本與實際工具配置，安裝其中一個不會自動安裝或啟用另外兩個。統計分析仍由對應工具執行。NotebookLM 線上工作另需既有已認證帳號及設定完成的傳輸入口；原生操作則另需可用的 Word 與 Zotero。

<a id="boundaries"></a>

## 不做什麼

- 不判定科學主張是否正確；紀錄格式正確，不代表結論成立。
- 測試與示範影片都不重跑統計模型；統計分析仍由你的分析工具執行。
- 離線測試不代表原生 Word 自動化或 NotebookLM 線上傳輸已可用。
- 讀取本儲存庫不會讓任何 agent 取得瀏覽器、Word 工作階段、帳號或操作權限。
- 安裝器不安裝相依套件、不註冊 hook、不重啟客戶端、不切換全域探索別名，也不遷移執行中的控制器。
- 遠端結果不明時，不盲目重試，也不改用另一套 SDK 重送同一請求。
- 完整測試與安裝器都不支援原生 Windows。

## 選用安裝

公開安裝器會複製受維護的技能檔案，並可建立薄型 Codex 轉接入口。**預設只預覽、不寫入。** 請選擇工作副本以外、全新的絕對版本路徑；技能與轉接目錄須彼此獨立，路徑各層不得使用符號連結。實際安裝需要 POSIX `fcntl` 鎖，因此它不是原生 Windows 安裝器。

```bash
python -B scripts/install.py --canonical /absolute/releases/thesis-refiner-VERSION/source --codex-adapter /absolute/releases/thesis-refiner-VERSION/adapter
# 先核對輸出的計畫，再對相同路徑執行安裝。
python -B scripts/install.py --canonical /absolute/releases/thesis-refiner-VERSION/source --codex-adapter /absolute/releases/thesis-refiner-VERSION/adapter --apply
```

若既有受維護檔案的位元組不同，安裝器會拒絕覆寫；完全相同的重裝則允許。舊任務繼續使用原本的來源與轉接路徑。此安裝器不封存完整儲存庫、不切換全域探索別名、不安裝相依套件、不註冊 hook、不重啟客戶端，也不遷移執行中的控制器。受維護檔案安裝器不複製整個文件目錄；這份指南與圖像也不在前述固定的舊版工作副本中。若需要不可變部署，須另外凍結完整來源並核對清單。詳見[安裝與執行期核驗](references/runtime-validation.md)。

## Agent 與工具

Codex、Claude Code、Gemini CLI 及其他 agent 都可以讀取 Markdown 指令並檢視工具。**規則可讀，不等於每個 agent 都已安裝、載入或執行流程。** 薄型 [AGENTS.md](AGENTS.md)、[CLAUDE.md](CLAUDE.md) 與 [GEMINI.md](GEMINI.md) 只指向共同規則；客戶端如何載入、工具是否存在、帳號認證與實際任務執行，都須分別確認。讀取儲存庫不會自動取得瀏覽器、Word 工作階段、帳號或操作權限。

保留每個執行中任務綁定的控制器與原次嘗試。遠端結果不明時，只能沿原協議做有界核回，不能盲目重試，也不能改用另一套 SDK 重送同一請求。

## Main 與開發狀態

以下狀態依 GitHub 儲存庫記錄於 **2026-12-05**：

| 來源 | 狀態 | 內容邊界 |
| --- | --- | --- |
| [`main`](https://github.com/lzhs1995/thesis-refiner/tree/main) 於 `4f78a2e`（2026-11-30） | Offline contracts CI 通過；尚未發布 | 技能版本 `2026.11.02-herdr.1`。[#70](https://github.com/lzhs1995/thesis-refiner/pull/70) 將 #55、#56 的章節團隊工作合入 `main`，其中包含 #60 的任務綁定 NotebookLM SDK 傳輸。#66、#69 加入選用的空間與普查技能及離線驗證器；#63 讓既有任務在強制 NotebookLM 路線下沿用固定的舊入口。詳見 [CHANGELOG.md](CHANGELOG.md) 的 `Unreleased`。 |
| [Release `v2026.10.24.1`](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.24.1)（`a10b25c`，2026-10-23） | GitHub 最新 release | 技能版本 `2026.10.24.1` |
| [`c2e14fc`](https://github.com/lzhs1995/thesis-refiner/commit/c2e14fc86aa51a1efa6cee98fc0c802a02850bba)（2026-10-24） | 2026-11-10 文件所核對的執行期基線 | 比 release tag 晚兩個提交；技能版本 `2026.10.24.1` |

[開發狀態](docs/development-status.md)是 2026-11-10 的日期快照，記錄 SDK 的精確版本、測試觀察及剩餘限制；其中 PR #60 的狀態早於合併。請明確選擇已審閱版本；分支名稱或可讀文件不會切換執行中任務的工具。

<a id="check"></a>

## 自我檢查

`Offline contracts` workflow 在每次 push 與 pull request 時執行三個 job：

```bash
# 主測試（Python 3.10 與 3.12，Node.js 22）
python -m pip install -r requirements-test.txt
python -B -m unittest discover -s tests -v
# SDK 傳輸（Python 3.12）
python -m pip install -r requirements-sdk-test.txt
python -BE -m unittest discover -s tests -p 'test_nlm_sdk*.py' -v
# 兩次查詢的配對控制器（Python 3.11 與 3.12）
python -BE tests/run_pair_offline.py
```

主測試的結尾如下。數字取自 `4f78a2e` 在 Python 3.12 的 CI 執行；測試數與跳過數會隨 Python 版本及是否有選用工作副本而不同。

```text
Ran 425 tests in 6.820s

OK (skipped=64)
```

配對控制器會輸出含 `"status": "PASS_PAIR_OFFLINE"` 的 JSON 摘要。

## 開發與證據

真實論文、憑證、帳號識別資料、原始工作階段及特定機器的驗收紀錄，應保留在私有任務目錄。資料處理與弱點回報方式見 [SECURITY.md](SECURITY.md)。公開測試資料為合成資料，不計入論文驗收。依修改範圍執行適當測試，將跳過的跨儲存庫測試與原生檢查分開報告。

舊 README 已保留於[維護筆記](docs/MAINTENANCE-NOTES.md)，並調整搬移後的相對連結。該檔記錄歷史版本與特定任務觀察，不能自動用來選擇安裝版本。請一併核對 [CHANGELOG.md](CHANGELOG.md)、實際取得的來源版本，以及目前任務綁定的證據。

<a id="related-projects"></a>

## 相關專案

Thesis Refiner 不是 GitHub fork，也沒有複製下列專案的程式碼。選用的 NotebookLM 傳輸在另行安裝後才會匯入兩個獨立的 NotebookLM SDK 與 HTTPX。SDK 的 CI 作業依 [requirements-sdk-test.txt](requirements-sdk-test.txt) 安裝釘選版本；本儲存庫不附帶這些套件，離線檢查也都用不到。

<p align="center"><a href="assets/related-projects.svg"><img src="assets/related-projects.png" width="100%" alt="圖 3：thesis-refiner 以雜湊綁定 multi-agent-collaboration 的 resource_broker.py，並綁定 officecli-word-revision 的一個版本；teng-lin/notebooklm-py、jacob-bd/gemini-notebook-mcp-cli 與 encode/httpx 是 NotebookLM 傳輸的選用執行期依賴"></a></p>
<p align="center">圖 3. 本儲存庫綁定或呼叫的專案（核查於 2026-12-09，圖內文字為英文）</p>

| 專案 | 關係 | 授權 | ★ / 最近提交（UTC） | Thesis Refiner 用到什麼 | 不同之處 |
| --- | --- | --- | --- | --- | --- |
| [teng-lin/notebooklm-py](https://github.com/teng-lin/notebooklm-py) | 選用依賴，PyPI `notebooklm-py` 0.8.6 | MIT | 20,528 / 2026-12-08 | provider 為 `teng` 時，由 [`build_streaming_chat_request`](https://github.com/teng-lin/notebooklm-py/blob/f72b808af26004b34bf2e350470bdb48450c4535/src/notebooklm/_web/params/chat_stream.py#L31) 建構對話請求，[`parse_streaming_chat_response`](https://github.com/teng-lin/notebooklm-py/blob/f72b808af26004b34bf2e350470bdb48450c4535/src/notebooklm/_web/rows/chat_stream.py#L138) 解析回答。兩種 provider 都用它的分塊解析確認已收到標記為最終回答的分塊與結尾分塊 | 它是呼叫 NotebookLM 未公開 API 的通用非官方 Python 函式庫。Thesis Refiner 只用它的請求建構與解析，請求由自己送出 |
| [jacob-bd/gemini-notebook-mcp-cli](https://github.com/jacob-bd/gemini-notebook-mcp-cli) | 選用依賴，PyPI `notebooklm-mcp-cli` 0.16.1 | MIT | 6,690 / 2026-11-30 | 入口以它的 `AuthManager` 與 [`NotebookLMClient`](https://github.com/jacob-bd/gemini-notebook-mcp-cli/blob/8f33b8e646f3bd65b00d4ebb48fdfa5a85a8bf41/src/notebooklm_tools/core/client.py#L45) 載入快取的登入資料。provider 為 `jacob` 時，由 [`query()`](https://github.com/jacob-bd/gemini-notebook-mcp-cli/blob/8f33b8e646f3bd65b00d4ebb48fdfa5a85a8bf41/src/notebooklm_tools/core/conversation.py#L363) 建構請求，adapter 在 SDK 送出前攔下，再由 SDK 解析回答 | 它是 Gemini Notebook（原 NotebookLM）的 CLI 與 MCP 伺服器。Thesis Refiner 停用它的權杖更新與 RPC 方法，每個行程只送一個請求，因為攔截會替換模組全域物件，不是執行緒安全的 |
| [encode/httpx](https://github.com/encode/httpx) | 傳輸依賴，`httpx[http2]` 0.28.1 | BSD-3-Clause | 16,067 / 2026-11-26 | `nlm_sdk_adapter.py` 的 `BoundedHTTP` 透過 [`AsyncHTTPTransport`](https://github.com/encode/httpx/blob/e347fb5e93b91f7cf63a575f595f33db8d90fe20/httpx/_transports/default.py#L279) 以 HTTP/2 送出唯一一次 POST，設定 `retries=0` 與 `trust_env=False` | 它是通用 HTTP 用戶端。Thesis Refiner 另加只送一次的限制、期限與原始回應封存 |

星標、授權與最近提交於臺北時間 2026-12-09 01:39 由 GitHub API 讀取；最近提交指預設分支上最新的提交。原始碼連結指向這些提交，它們比釘選的版本新。呼叫位置在 [`scripts/nlm_sdk_adapter.py`](scripts/nlm_sdk_adapter.py)（`BoundedHTTP`、`jacob_request`、`teng_request`、`parse_answer`）與 [`scripts/nlm_sdk_entry.py`](scripts/nlm_sdk_entry.py)（`transport`）。另見 [NOTICE](NOTICE)。

同作者的專案：

- [OfficeCLI Academic Word](https://github.com/lzhs1995/officecli-word-revision)：學術 Word 修訂、論文格式檢查與 Zotero 功能變數保留。
- [Multi-Agent Collaboration](https://github.com/lzhs1995/multi-agent-collaboration)：macOS 終端裡 Codex 與 Claude Code 的證據綁定交接。
- [Yang PPT Framework](https://github.com/lzhs1995/yang-ppt-framework)：學術框架圖與原生 PowerPoint 方框連線排版的 agent 技能。
- [Academic LLM Wiki](https://github.com/lzhs1995/academic-llm-wiki)：多個 agent 共用的 Obsidian 研究知識庫，附引用與連結驗證器。
- [RUC-thesisdown](https://github.com/lzhs1995/RUC-thesisdown)：人大 bookdown 論文範本規劃中，尚無範本原始碼。

## 更新紀錄

| 版本 | 改動 | 發布日期 |
| --- | --- | --- |
| main | 有界雙查詢 NotebookLM 配對控制器、可移植空間復現與普查溯源技能、全域 NLM hook 須明示授權，以及精確 SHA Codex 別名預覽/套用。 | 未發布 |
| [2026.10.24.1](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.24.1) | 採用 MAC 0.4.67 公平檔案掃描、語意繼任預覽、釘選審閱邊界與自有 PDF／Zotero 分流。 | 2026-10-24 |
| [2026.10.22.1](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.22.1) | 對齊 MAC 0.4.61：每位作者未審交件上限為二、不可變最終產出與工具不可用標記 `NOT_RUN`。 | 2026-10-22 |
| [2026.10.21.1](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.21.1) | 依任務綁定主管 STANDBY 精確 SHA 消費與 MAC 0.4.59 穩定 hook 指南。 | 2026-10-21 |
| [2026.10.20.2](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.20.2) | 文稿修訂時保留字元格式，並對齊 MAC 0.4.58 受保護投遞契約。 | 2026-10-20 |
| [2026.10.20.1](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.20.1) | 三模式任務連續性契約（常規協作、Codex 接續與雙 Claude 同伴協調）。 | 2026-10-20 |
| [2026.10.19.8](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.19.8) | 論文協作轉接器對齊 MAC 0.4.54 通訊契約。 | 2026-10-20 |
| [2026.10.19.7](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.19.7) | 協作指南對齊 MAC 0.4.53 與 Claude 2.1.303 版面修正。 | 2026-10-19 |

完整紀錄見 [CHANGELOG.md](CHANGELOG.md)（英文）與 [Releases](https://github.com/lzhs1995/thesis-refiner/releases)。

## 引用

如果 thesis-refiner 對已發表的研究有幫助，請引用：

```text
Lu, R. (2026). thesis-refiner (Version 2026.10.24.1) [Computer software]. https://github.com/lzhs1995/thesis-refiner
```

```bibtex
@software{Lu_thesis-refiner_2026,
author = {Lu, Ruipeng},
license = {MIT},
month = oct,
title = {{thesis-refiner}},
url = {https://github.com/lzhs1995/thesis-refiner},
version = {2026.10.24.1},
year = {2026}
}
```

GitHub 儲存庫側欄的「Cite this repository」按鈕會根據 [CITATION.cff](CITATION.cff) 給出相同的 APA 與 BibTeX 條目。

## Star 歷史

[![Star History Chart](https://api.star-history.com/svg?repos=lzhs1995/thesis-refiner&type=Date)](https://star-history.com/#lzhs1995/thesis-refiner&Date)

[MIT 授權](https://github.com/lzhs1995/thesis-refiner/blob/main/LICENSE) · © 2026 lzhs1995 and contributors
