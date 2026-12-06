# log-assistant

用地端模型診斷 log 的小工具：解析出錯誤、歸併重複訊息、從知識庫檢索相關條目，再由本機的 LLM 整理成 Markdown 報告。推論與檢索都在本機完成。

```
log 檔 → logparser.py → 向量檢索 (bge-m3 + Chroma) → qwen3 (Ollama) → Markdown 報告
```

## 安裝

需要 Python（開發環境為 3.13）和 [Ollama](https://ollama.com)。以下為 Windows PowerShell，請在專案根目錄執行。

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull bge-m3
ollama pull qwen3:4b-instruct
.venv\Scripts\python.exe build_index.py
```

Linux 請把 `.venv\Scripts\python.exe` 換成 `.venv/bin/python`（尚未在 Linux 上驗證）。

## 使用

```powershell
.venv\Scripts\python.exe diagnose.py samples\drc_run.log -o report.md
```

| 參數 | 作用 |
|---|---|
| `-o FILE` | 報告寫入檔案，預設印到畫面 |
| `--no-llm` | 只做解析，不需要 Ollama 和索引 |
| `--warnings` | 連 WARNING 一起列 |
| `--max-issues N` | 最多診斷幾類問題，預設 5 |

只想看解析結果的 JSON：

```powershell
.venv\Scripts\python.exe logparser.py samples\install.log
```

直接問知識庫：

```powershell
.venv\Scripts\python.exe rag.py "license server 連不上怎麼辦"
```

## 檔案

| 檔案 | 內容 |
|---|---|
| `diagnose.py` | CLI 入口與報告產生 |
| `logparser.py` | 規則式 log 解析，只用標準函式庫 |
| `rag.py` | 檢索與模型回答 |
| `build_index.py` | 由 `kb/*.md` 重建向量索引，每個 `##` 標題一個條目 |
| `evaluate.py`、`eval/cases.tsv` | 檢索評測 |
| `samples/` | 模擬 log |
| `tests/` | parser 單元測試 |
| `chat.py`、`embed.py`、`search.py` | 早期的單項實驗腳本 |

新增知識：在 `kb/` 的 Markdown 加一個 `## 標題` 段落，重新執行 `build_index.py`。

## 測試與評測

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -t .
```

```powershell
.venv\Scripts\python.exe evaluate.py
```

檢索門檻 `MIN_SIM = 0.50` 由 dev 組選出。test 組（16 題）結果：

| 指標 | 結果 |
|---|---|
| 正確條目排第一 | 10/12 |
| 正確條目在前三 | 12/12 |
| 知識庫沒有答案時正確拒答 | 2/4 |

這些數字偏樂觀：知識庫與測試案例出自同一來源、樣本很少，而且只評檢索，沒有評模型回答的正確性。

## 用真實工具輸出驗證 parser

`eval/real/` 是 KLayout、Magic、Netgen、Yosys、Icarus Verilog 的實際輸出（Ubuntu 24.04 套件版本），案例很小，錯誤是刻意製造的。dev 組用來調整規則，holdout 組只用來回報。以人工標記的行為準，偵測 ERROR 以上：

| 組別 | 修改規則前 | 修改規則後 |
|---|---|---|
| dev | 8/12 行，誤抓 0 | 12/12 行，誤抓 0 |
| holdout | 12/13 行，誤抓 0 | 13/13 行，誤抓 1 |

唯一的誤抓是 KLayout 一行 `Warning: Could not create ...` 被判成 ERROR。標記與規則由同一來源完成、樣本很少，不代表實際工作環境的表現。

```powershell
.venv\Scripts\python.exe eval\real\score.py
```

重新產生 log（需在 Linux／WSL 安裝上述工具）：`bash eval/real/generate.sh`

### 用真實訊息測檢索

query 是 parser 從 `eval/real/` 抓到的訊息，預期條目列在 `eval/real/retrieval.tsv`。知識庫和門檻都沒有為這批資料調整：

| 組別 | 正確條目排第一 | 正確條目在前三 | 知識庫沒答案時正確拒答 |
|---|---|---|---|
| dev | 4/6 | 5/6 | 4/6 |
| holdout | 7/8 | 7/8 | 3/6 |

實跑完整診斷時，檢索配錯條目後模型常照著錯的資料回答，例如把 Yosys 的多重驅動說成 LVS 不一致。磁碟寫滿（errno=28）的訊息則沒有任何條目過門檻。

```powershell
.venv\Scripts\python.exe eval\real\retrieval.py
```

## 已知限制

- `samples/` 是模擬資料，不是任何實際 EDA 工具的輸出；parser 只用小型的開源工具案例驗證過（見上節），沒有用商用 EDA 工具的 log。
- 知識庫是一般性的排查方向，執行指令前請自行查證。
- 解析靠關鍵字規則，可能漏抓或誤抓；以 `Warning:` 開頭但含錯誤字眼的行會被判成 ERROR；結尾的統計行（如 `errors: 1`）也會被當成問題。
- 不會把有因果關係的錯誤串起來（例如磁碟滿導致 DRC 中止）。
- 知識庫沒收錄的問題，仍可能配到不相關的條目。

## 離線環境部署（尚未驗證）

在有網路、且作業系統與 Python 版本相同的機器上：

```powershell
pip download -r requirements.txt -d wheels
```

把 `wheels/` 帶進內網後：

```powershell
pip install --no-index --find-links wheels -r requirements.txt
```

模型需另外把 Ollama 的模型目錄（Windows 預設為 `%USERPROFILE%\.ollama\models`）複製到目標機器。
