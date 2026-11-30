# DOCX 稿表逐格核查器

[English](README.md)

依照獨立準備的 CSV 和表格契約，核對 DOCX 中的具名表格。工具只以 Python 標準函式庫讀取 ZIP／XML，不啟動 Word、不估計模型、不連線。建議使用 Python 3.10 以上版本。

## 執行內附合成範例

在本套件目錄執行：

```sh
python3 -B scripts/verify_manuscript_cells.py \
  --docx examples/synthetic/manuscript.docx \
  --config examples/synthetic/config.json \
  --reference-csv examples/synthetic/reference.csv \
  --output output/example.json
```

預期為 `PASS`，核對 2 張表、9 個逐字儲存格。範例包含虛構數字、星號、列標籤、Unicode 文字及未被引用的合併 Panel 行，沒有研究觀測。輸出檔必須尚未存在；再次執行時另給新路徑。

在新位置重建相同三個輸入：

```sh
python3 -B examples/make_example.py --output-dir output/new-input
python3 -B scripts/verify_manuscript_cells.py \
  --docx output/new-input/manuscript.docx \
  --config output/new-input/config.json \
  --reference-csv output/new-input/reference.csv \
  --output output/new-result.json
```

四個核查參數全部必填；相對路徑以執行時的工作目錄為準。舊設定若含 `reference_csv.path`，工具會忽略它：參考資料只由 `--reference-csv` 指定，且 SHA-256 仍須符合設定。套件沒有預設論文或參考資料集。

## 綁定另一份文稿

參考資料應來自已確認的外部來源，不能從待核文稿抄寫期望值。依照[合成設定](examples/synthetic/config.json)準備：

| 欄位 | 契約 |
|---|---|
| `schema_version` | `1` |
| `reference_csv.sha256` | 參考 CSV 完整位元組的 SHA-256 |
| `reference_column` | `corrected_text` |
| `expected_total_cells` | CSV 參考紀錄的精確總數 |
| `tables[].csv_table` | 不重複的 `T` 加數字，對應 CSV 的 `table` |
| `tables[].caption` | 不重複的完整表題，只去除首尾空白 |
| `tables[].expected_rows` | 直接表格行的總數，包含兩行表頭 |
| `tables[].header_rows` | 恰好兩個逐字儲存格陣列，空白標籤也須保留 |
| `tables[].expected_cells` | 該表參考紀錄的精確數量 |

UTF-8 CSV 必須包含 `table,paper_row,paper_col,corrected_text`。座標為**從 1 起算的直接 `w:tr`／`w:tc` 位置**，不是視覺格線位置；第 1、2 行由設定中的表頭核對。逗號、引號與換行依標準 CSV 規則引述。可選的 `snapshot`、`parameter`、`kind` 會帶入讀回紀錄；若列標籤也是核查目標，請將它列入參考 CSV。未列入的資料格文字不會被逐字比較。

表題取頂層表格之前最後一個非空的 body 直接段落；相鄰表格若沒有新段落，不能沿用前表表題。表格連同表題移動時，其 CSV 身分保持。巢狀表、文字方塊或其他包裝節點中的表不會依本契約選作頂層表。

工具依序串接 `w:t` 後逐字比較，不轉數值、不去星號、不四捨五入、不整理內部空白。表題重複或缺失、行數／表頭錯誤、缺格、參考數量或雜湊不符、輸入中途改變都會失敗。表頭與參考行若有不明格線偏移、合併格或巢狀表，會被拒絕；所選表格或表題中的內容修訂、儲存格合併修訂也會被拒絕。未被參考的整行合併 Panel 標題可保留。核查保留表格身分與結構，不只比較數字。

## 結果與界線

退出碼 `0` 表示 `PASS`；`1` 表示已記錄的 `FAIL` 或輸入 `ERROR`。缺少參數或輸出已存在時為 `2`；其他非預期 I/O 問題也會非零退出。新 JSON 回執保存輸入雜湊、表格綁定、全部受查值及差異。回執含本機路徑與受查文字，私有回執請保留在發布套件之外；工具不覆蓋既有輸出。

`PASS` 只表示設定範圍內的 XML 字串與表格契約符合固定參考，不證明參考的科學正確性、全文儲存格完整覆蓋、模型重估或 Word／PDF 版面。隱藏文字、欄位、換行呈現等顯示行為需另外檢查。本工具不接受／拒絕修訂，也不修改 DOCX。

## 有限離線檢查

```sh
python3 -B tests/test_cli.py
```

12 項合成 CLI 檢查涵蓋異目錄執行與明確輸入、參考必填、雜湊及輸出保護、依表題重排、重複表題、數字未改但表頭錯誤、逐字格式、合併／修訂拒絕和缺行缺列。測試只建立並移除自己的暫存範例，不啟動應用程式、網路或研究流程，也不要求重跑既有專案測試。

可發布目錄只含程式和合成範例；私有兼容驗收回執與原始碼沿革保存在目錄之外。
