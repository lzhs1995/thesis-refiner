# 國家統計局 2000 年人口普查：四表離線核驗工具

針對明確指定的一個地區，核驗已下載的 **中國國家統計局第五次人口普查四份 HTML 表**。工具不發送網路請求，也不依賴任何研究工作簿。

限定表 1-1（全部）、1-1a（城市）、1-1b（鎮）、1-1c（鄉村），資料年份固定為 **2000 年**，不是下載或出版年份。這是固定版式核驗器，不是通用普查爬蟲，也不證明跨年或行政區劃可比性。

## 安裝與使用

需要 Python 3.10 以上及 `lxml`。在此目錄執行：

```sh
python3 -m pip install -r requirements.txt
python3 verify_nbs_census.py --source-dir fixtures/synthetic --region '合成地区' --output synthetic-result.json
python3 -B -m unittest discover -s tests -v
```

範例只建立**新檔案**；再次執行請另選輸出名稱，或自行管理原輸出。三個參數皆為必填，沒有預設地區或私人路徑；輸出的父目錄必須已存在。

已有下載檔時，明確提供來源目錄與原表地區文字：

```sh
python3 verify_nbs_census.py --source-dir ./downloaded-four-tables --region '合计' --output national-result.json
```

來源目錄需包含以下名稱，其他無關檔案會被忽略：

| HTML | 來源紀錄 | 範圍 |
|---|---|---|
| `t0101.htm` | `t0101.json` | 全部 |
| `t0101a.htm` | `t0101a.json` | 城市 |
| `t0101b.htm` | `t0101b.json` | 鎮 |
| `t0101c.htm` | `t0101c.json` | 鄉村 |

HTML 以 GB18030 解碼。JSON 來源紀錄使用 UTF-8，必要欄位是 `url`、`final_url`、`status`、`retrieved_utc`、`bytes`、`sha256`。`bytes` 必須是原始 HTML 的整數位元組數，`sha256` 必須等於原始位元組的 SHA-256，`status` 必須為整數 200；時間必須是有 UTC 時區的 ISO 格式。選填 `year` 如存在必須為整數 2000；選填布林值 `fixture_only` 預設 false，四表必須一致。

來源與最終 URL 都必須精確符合官方 [全部](https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/t0101.htm)、[城市](https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/t0101a.htm)、[鎮](https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/t0101b.htm)、[鄉村](https://www.stats.gov.cn/sj/pcsj/rkpc/5rp/html/t0101c.htm) 的對應路徑，包含 HTTPS 與 `5rp`。重複的 JSON 欄位名稱會被拒絕。來源紀錄格式範例見 [英文說明](README.md)；正式下載的紀錄須記下實際取得資訊，不能沿用合成 fixture 的時間或其他模擬資訊。

## 實際核驗內容

- 四頁原始位元組的長度、SHA-256、紀錄所宣告的 HTTP 狀態、來源及最終 URL、時間與選填年份。
- 每頁只有一個表格，表名與範圍精確符合；六列標題／表頭的文字、跨列與跨欄結構精確符合。文字比對忽略空白。
- 指定地區在每表恰好出現一次，資料列有 17 個未合併儲存格；不推斷別名或行政區劃對應。
- 「人口數 → 合計 → 合計／男／女」，對應實體 HTML 第 5／6／7 格（從 1 起算），含家庭戶與集體戶。三欄須為非負整數，各表均檢查男 + 女 = 人口數。
- 對人口數、男性、女性分別檢查「全部 = 城市 + 鎮 + 鄉村」，並衍生「城鎮人口 = 城市人口 + 鎮人口」。

結果保存實際表名、HTML 列／格定位、數值、URL、HTML 與紀錄檔的雜湊及長度、檢查結果與限制。來源檔不變動；輸出採排他建立，已有檔案、目錄或符號連結皆拒絕覆蓋。退出碼 0 表示本地核驗及輸出成功；輸入錯誤、核驗失敗或輸出錯誤皆非 0（通常為 2）。核驗不依賴 Python `assert`，使用 `python3 -O` 仍然生效。若寫檔發生 I/O 錯誤，可能留下未完成的新檔；非 0 退出不能當作成功結果。

## 證據限制與測試

離線來源紀錄是宣告，不能獨立認證下載。SHA 一致只證明所給 HTML 與所給紀錄相符，無法識別兩者同步竄改，也不證明當時確有 HTTP 200；工具不連網查證。

小型 fixture 的「合成地区」、人口數、時間與紀錄皆為測試構造，URL 也只是用於契約測試的模擬資訊。四份紀錄明確標記 `fixture_only: true`，成功狀態為 `VERIFIED_SYNTHETIC_FIXTURE`，不可引用為官方人口證據。其他資料成功時是 `VERIFIED_LOCAL_SOURCE_CONSISTENCY`。

數值核驗只涵蓋所選地區的三個人口欄位；其他地區、戶數、性別比、家庭戶／集體戶小計不在數值核驗範圍內。本工具不能證明區劃可比性、教育變項定義、工作簿合併或模型正確性。版式改變時直接拒絕，交由人工確認。

測試使用合成 fixture 的小型副本，涵蓋正確值、SHA／位元組數／HTTP 錯誤、錯表名與表頭層級、地區缺失或重複、非整數、男女和與城鄉和錯誤、錯年份／URL，以及已有輸出保護。公開包不含原研究資料。
