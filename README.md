# synxbridge-tradingview-templates

[![CI](https://github.com/yiyanglin0319/synxbridge-tradingview-templates/actions/workflows/ci.yml/badge.svg)](https://github.com/yiyanglin0319/synxbridge-tradingview-templates/actions/workflows/ci.yml)

Educational TradingView alert JSON templates and a **standalone local** MetaTrader 5 expert advisor. The Python helper receives a webhook-style JSON message on `127.0.0.1` only, writes it to a file, and the expert shows how to parse that file and place or close orders on **this** terminal.

> **Compilation and testing status:** The example MetaTrader 5 expert advisor (`ea/LocalWebhookReceiverEA.mq5`) has **not** been compiled and has **not** been live-tested in this repository. Please compile it yourself in MetaEditor, then test on a **demo** account first, with `InpDryRun=true`.

This repository does **not** connect to SynxBridge production servers. It does **not** include production keys, private webhook URLs, account logins, or any internal engine.

**This is educational software, not financial advice.** Trading involves a risk of loss. The MIT license provides no warranty. Do not use this on a live account until you have compiled it, tested it on a demo account, and understood every order it can send.

SynxBridge itself is a separate, already-live SaaS product: [https://synxbridge.com](https://synxbridge.com). If you are a SynxBridge customer, please use the alert message generated inside your account on the official website. These files are a teaching starting point for people who want to study the public JSON shape or experiment on a local demo terminal.

This repository is developed with the help of Grok (Grok Bots and Grok Build). Human review is still required, and you must compile and test the expert advisor yourself.

---

## Five-minute quick start

These steps only exercise the local Python receiver. They do not place trades.

1. Clone this repository and open a terminal in the project folder.
2. Start the receiver. It will refuse to bind to any address other than loopback:

   ```bash
   python3 tools/local_webhook_receiver.py --out-dir ./signals
   ```

3. In a second terminal, from the same project folder, post the buy template:

   ```bash
   curl -sS -X POST http://127.0.0.1:8765/signal \
     -H "Content-Type: application/json" \
     --data @templates/buy.json
   ```

4. You should see `{"ok": true, "file": "signal_....json"}`. Check `signals/latest.json`. To also validate every bundled template:

   ```bash
   pip install -r requirements-dev.txt
   python3 tools/validate_templates.py
   pytest -q
   ```

5. Optional, on your own MetaTrader 5 demo terminal: copy `ea/LocalWebhookReceiverEA.mq5` into `MQL5/Experts`, compile it in MetaEditor (`F7`), attach it to a demo chart with `InpDryRun=true`, and copy `signals/latest.json` to `MQL5/Files/LocalWebhookSignal.json` (or turn on the expert's localhost poll and allow WebRequest only for `http://127.0.0.1`).

TradingView on the internet **cannot** reach `127.0.0.1`. This project deliberately does not include a public tunnel.

---

## Architecture

```mermaid
flowchart LR
  subgraph local [Your computer]
    Curl["curl or another local client"]
    RX["local_webhook_receiver.py<br/>127.0.0.1 only"]
    File["signals/latest.json<br/>or MQL5/Files"]
    EA["LocalWebhookReceiverEA.mq5<br/>DryRun recommended"]
    MT5["This MT5 terminal only"]
    Curl -->|POST JSON| RX
    RX -->|write file| File
    File -->|OnTimer read| EA
    EA -->|market / close / reverse| MT5
  end
  TV["TradingView in the cloud"] -.->|"cannot reach 127.0.0.1<br/>no tunnel is included"| RX
```

You can also skip the Python helper and drop a JSON file directly into the terminal's `MQL5/Files` folder.

---

## What is included

| Path | Purpose |
| --- | --- |
| `templates/` | Ready-to-copy alert bodies: buy, sell, close long, close short, close all, and a **demo-only** reverse (flip) action. |
| `schema/alert.schema.json` | JSON Schema for those templates. |
| `tools/validate_templates.py` | Validates every `templates/*.json` file against the schema. |
| `tools/local_webhook_receiver.py` | Localhost-only HTTP helper. It never forwards requests. |
| `ea/LocalWebhookReceiverEA.mq5` | Teaching expert that reads a local JSON file and demonstrates the order flow. |
| `examples/curl_tests.sh` | Posts every bundled template to a running local receiver. |
| `tests/` | Unit and HTTP tests for the receiver, schema, and templates. |
| `LICENSE` | MIT. |

---

## Alert JSON format

The field names below follow the **public** example in the SynxBridge user guide. Values here are placeholders only.

```json
{
  "secret": "YOUR_LOCAL_SECRET",
  "symbol": "{{ticker}}",
  "action": "buy",
  "lots": 0.1,
  "sl": 300,
  "tp": 500
}
```

| Field | Required | Notes |
| --- | --- | --- |
| `secret` | Yes | A password **you** choose. Put the same value in the EA input `InpSecret`. Do not reuse a production webhook secret. Replace `YOUR_LOCAL_SECRET` before use. The receiver also accepts `--expected-secret` or the `LOCAL_WEBHOOK_SECRET` environment variable. |
| `symbol` | Yes, except `close_all` may omit it | In TradingView you may use `{{ticker}}`. The symbol must exist on your MT5 broker, or you must edit it to the broker's name. The demo EA strips an exchange prefix such as `FX:`. |
| `action` | Yes | See the table below. |
| `lots` | For entries and reverse | Volume in lots, for example `0.1`. Not needed for close actions. The EA caps volume with `InpMaxLots` and normalises to the broker's volume step. |
| `sl` / `tp` | Optional | In this demo they are **broker points**. The public guide's example is: 300 points on gold means a 3.00 price move, when one point is 0.01. Close signals do not need them. The EA also rejects stops that are closer than the broker's minimum stop or freeze level. |
| `account` | Optional | If present, the EA compares it with the terminal's current login and rejects a mismatch. Leave it out unless you want that check. Never put a real login in a shared file. |

### Actions

| `action` | Meaning |
| --- | --- |
| `buy` | Open a long (market buy). |
| `sell` | Open a short (market sell). |
| `close_buy` | Close long positions on the symbol (this EA's magic number only). |
| `close_sell` | Close short positions on the symbol (this EA's magic number only). |
| `close_all` | Close this EA's positions on the symbol (or all symbols if `symbol` is empty). |
| `reverse_buy` | **Demo extension:** close shorts on the symbol, then open a long. |
| `reverse_sell` | **Demo extension:** close longs on the symbol, then open a short. |

`reverse_buy` and `reverse_sell` are provided for teaching a flip. They are **not** documented as official SynxBridge production webhook actions in the public guide. The official public actions are `buy`, `sell`, `close_buy`, `close_sell`, and `close_all`.

Create **separate** TradingView alerts for entry and exit (for example one `buy` alert and one `close_buy` alert).

---

## Installing the expert advisor

1. Copy `LocalWebhookReceiverEA.mq5` into your terminal's `MQL5/Experts` folder.
2. Compile it in MetaEditor (`F7`). This repository does not ship a compiled `.ex5`.
3. Allow the expert to trade. If you enable the optional localhost poll, also allow WebRequest for `http://127.0.0.1` only, in Tools → Options → Expert Advisors. The EA refuses any host other than `127.0.0.1`.
4. Start with `InpDryRun=true` on a demo account. Choose your own `InpSecret` (at least 8 characters; the built-in placeholder is rejected).
5. The EA uses its magic number (`InpMagic`) when opening and when closing, so it will not close positions opened by something else. Slippage is `InpDeviationPoints`. Filling mode is chosen from the symbol's allowed filling flags.

See [ea/COMPILE_NOTES.md](ea/COMPILE_NOTES.md) for why this tree is source-only.

---

## Safety notes

- Bind address: the Python receiver only listens on `127.0.0.1`, `localhost`, or `::1`. It refuses `0.0.0.0` and any other interface.
- Request size: POST bodies larger than 16,384 bytes are rejected.
- Shared secret: optional on the receiver (`--expected-secret` / `LOCAL_WEBHOOK_SECRET`); required in the JSON. Secrets are not written to the receiver's logs.
- The EA defaults to dry-run, caps lots, checks the symbol, magic number, spread (optional), and stop levels, and does not call any remote host other than the optional `http://127.0.0.1` poll.
- Never commit real secrets, broker logins, or private webhook URLs.
- Do not point this expert or the Python helper at SynxBridge production URLs, or at anyone else's server.
- If you later expose your own HTTPS endpoint, that is your responsibility. This demo does not include a public tunnel.

---

## Development

```bash
pip install -r requirements-dev.txt
python3 tools/validate_templates.py
pytest -q
ruff check tools tests
ruff format --check tools tests
```

CI on GitHub Actions runs the same checks, plus ShellCheck on `examples/curl_tests.sh`. See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Licence and disclaimer

MIT. See [LICENSE](LICENSE).

This project is for education and local experimentation. It is **not financial advice**, **not a managed trading service**, and **not** the SynxBridge production platform. You are responsible for how you use it.

---

# 繁體中文說明

[![CI](https://github.com/yiyanglin0319/synxbridge-tradingview-templates/actions/workflows/ci.yml/badge.svg)](https://github.com/yiyanglin0319/synxbridge-tradingview-templates/actions/workflows/ci.yml)

這是一套教學用的 TradingView 快訊 JSON 範本，加上一個**只在本機運作**的 MetaTrader 5 示範程式。Python 小工具只在 `127.0.0.1` 接收 webhook 風格的 JSON，寫成檔案；EA 再讀取該檔案，示範如何在**眼前這台**終端機下單或平倉。

> **編譯與實測狀況：** EA 範例（`ea/LocalWebhookReceiverEA.mq5`）還沒經過編譯，也還沒在交易帳戶上實測。請使用者自行在 MetaEditor 編譯，並先用**模擬帳戶**、把 `InpDryRun` 設成 `true` 測試。

這個專案**不會**連到 SynxBridge 的正式伺服器，也**不含**正式環境的金鑰、私人 webhook 網址、帳戶登入資料或任何內部引擎。

**本軟體僅供教學，不是投資建議。** 交易有虧損風險，MIT 授權不提供任何保證。在正式帳戶使用前，請先自行編譯、在模擬帳戶測試，並完全了解它會送出哪些指令。

SynxBridge 本身是另一套已經上線的 SaaS 產品，網站是 [https://synxbridge.com](https://synxbridge.com)。若您是 SynxBridge 的使用者，請直接用官網帳戶裡產生的快訊訊息。這裡的檔案是給想研究公開 JSON 格式、或想在本機模擬帳戶上練習的人當起點。

本專案在開發時有使用 Grok（Grok Bot 與 Grok Build）協助撰寫與檢查。即便如此，仍須由使用者自行編譯、測試並判斷是否使用。

## 五分鐘快速開始

以下步驟只測試本機 Python 接收程式，**不會**下單。

1. 複製本專案，在專案資料夾打開終端機。
2. 啟動接收程式。它只接受迴路位址，拒絕綁到其他網卡：

   ```bash
   python3 tools/local_webhook_receiver.py --out-dir ./signals
   ```

3. 另開一個終端機，送出買進範本：

   ```bash
   curl -sS -X POST http://127.0.0.1:8765/signal \
     -H "Content-Type: application/json" \
     --data @templates/buy.json
   ```

4. 應會看到 `{"ok": true, "file": "signal_....json"}`，並可在 `signals/latest.json` 檢查內容。若要一次核對全部範本：

   ```bash
   pip install -r requirements-dev.txt
   python3 tools/validate_templates.py
   pytest -q
   ```

5. 若要在自己的 MT5 **模擬帳戶**繼續試：把 `ea/LocalWebhookReceiverEA.mq5` 放到 `MQL5/Experts`，用 MetaEditor 按 `F7` 編譯，掛到圖表並把 `InpDryRun` 設成 `true`，再把 `signals/latest.json` 複製到 `MQL5/Files/LocalWebhookSignal.json`。

TradingView 沒辦法從網際網路連到你電腦的 `127.0.0.1`。本專案故意不含對外隧道，也不會把快訊送到任何第三方或 SynxBridge 網址。

## 架構

請見上方的流程圖：本機的 curl 把 JSON 送到只聽 `127.0.0.1` 的接收程式，寫成檔案後由 EA 讀取，並只在這台 MT5 終端機下單。你也可以略過 Python，直接把 JSON 放到 `MQL5/Files`。

## 快訊欄位與動作

欄位名稱跟 SynxBridge 公開教學裡的例子一致。這裡的值都只是占位，不是真實資料。

公開教學裡的動作是：`buy`＝買進、`sell`＝賣出、`close_buy`＝平掉多單、`close_sell`＝平掉空單、`close_all`＝全部平倉。進場和出場要各建一個快訊。平倉不需要手數、停損、停利。停損／停利在本示範裡以「點數」計算；公開教學的例子是：黃金填 300 點，代表價格差 3.00（在每點為 0.01 時）。

`reverse_buy`、`reverse_sell` 是本專案自行加上的教學用翻向動作（先平掉反向部位，再朝新方向開倉），**不是**公開教學裡列出的正式動作，請勿當成正式產品的 API。

## 安全注意事項

- 接收程式只綁在 `127.0.0.1`／`localhost`／`::1`，拒絕 `0.0.0.0`。
- POST 內容超過 16,384 位元組會被拒絕。
- JSON 必須有 `secret`；接收程式可再加上 `--expected-secret` 或環境變數 `LOCAL_WEBHOOK_SECRET`。密鑰不會寫進接收程式的日誌。
- EA 預設只記錄不下單，會限制手數、檢查商品名稱、魔術號、停損距離，且除了可選的 `http://127.0.0.1` 輪詢外，不會連到其他主機。
- 請勿把真實密鑰、券商登入或私人 webhook 網址提交到版本庫，也請勿指向 SynxBridge 正式系統或別人的伺服器。

## 授權

MIT 授權，詳見 [LICENSE](LICENSE)。本專案只供教學與本機實驗，**不是投資建議**，也**不是** SynxBridge 正式平台。如何使用由你自己負責。
