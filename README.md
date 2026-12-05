# synxbridge-tradingview-templates

> **Compilation and testing status:** The example MetaTrader 5 expert advisor (`ea/LocalWebhookReceiverEA.mq5`) has **not** been compiled and has **not** been live-tested. Please compile it yourself in MetaEditor, then test on a **demo** account first.

Educational TradingView alert JSON templates and a **standalone local** MetaTrader 5 expert advisor that shows how to parse a webhook-style JSON message and place or close orders on the terminal in front of you.

This repository does **not** connect to SynxBridge production servers. It does **not** include production keys, private webhook URLs, account logins, or any internal engine.

SynxBridge itself is a separate, already-live SaaS product: [https://synxbridge.com](https://synxbridge.com). If you are a SynxBridge customer, please use the alert message generated inside your account on the official website. These files are a teaching starting point for people who want to study the public JSON shape or experiment on a local demo terminal.

---

## What is included

| Path | Purpose |
| --- | --- |
| `templates/` | Ready-to-copy TradingView alert bodies: buy, sell, close long, close short, close all, and a **demo-only** reverse (flip) action. |
| `ea/LocalWebhookReceiverEA.mq5` | A lightweight MT5 expert advisor that reads a local JSON file and demonstrates the order flow. |
| `tools/local_webhook_receiver.py` | A localhost-only HTTP helper that writes posted JSON to a file the EA can read. It never forwards requests anywhere else. |
| `examples/` | `curl` commands for local testing. |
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
| `secret` | Yes | A password **you** choose and type into the EA input. Do not reuse a production webhook secret. Replace `YOUR_LOCAL_SECRET` before use. |
| `symbol` | Yes | In TradingView you may use `{{ticker}}`. The symbol must exist on your MT5 broker, or you must edit it to the broker's name. |
| `action` | Yes | See the table below. |
| `lots` | For entries and reverse | Volume in lots, for example `0.1`. Not needed for close actions. |
| `sl` / `tp` | Optional | In this demo they are **broker points**. The public guide's example is: 300 points on gold means a 3.00 price move, when one point is 0.01. Close signals do not need them. |
| `account` | Optional | If present, the EA compares it with the terminal's current login and rejects the signal on mismatch. Leave it out unless you want that check. Never put a real login in a shared file. |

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

## Local test flow (no official servers)

1. In MetaEditor, open `ea/LocalWebhookReceiverEA.mq5` and compile it. Attach the expert to a **demo** chart.
2. In the EA inputs, set `InpSecret` to the same value you will put in the JSON `secret` field, and confirm `InpDryRun` is `true` for the first tests.
3. Copy the compiled file path in mind: the EA reads `LocalWebhookSignal.json` from the terminal's `MQL5/Files` folder (or the Common files folder if you enable that input).
4. Run the local receiver **bound to 127.0.0.1 only**:

```bash
python3 tools/local_webhook_receiver.py --out-dir ./signals
```

5. POST a template (see `examples/curl_tests.sh`), then copy or write the resulting JSON to the Files folder the EA is watching. On the next timer tick, the EA parses the file and either logs the intended order (`InpDryRun=true`) or sends it.

TradingView cannot reach `127.0.0.1` from the internet. This demo does not include a public tunnel, and it will not send your alerts to any third-party or SynxBridge URL. If you later expose your own HTTPS endpoint, that is your responsibility; do not point it at anyone else's server.

---

## Installing the expert advisor

1. Copy `LocalWebhookReceiverEA.mq5` into your terminal's `MQL5/Experts` folder.
2. Compile it in MetaEditor (`F7`).
3. Allow the expert to trade. If you enable the optional localhost poll, also allow WebRequest for `http://127.0.0.1` in Tools → Options → Expert Advisors. The EA refuses any host other than `127.0.0.1`.
4. Start with `InpDryRun=true` on a demo account.

### Compilation status

This `.mq5` file has **not** been compiled or live-tested in this draft package. A MetaEditor binary happened to exist on the author's machine, but no working Wine/`metaeditor` command-line compile path was available, so no `.ex5` is shipped. Please compile it yourself in MetaEditor and test only on a demo account.

---

## Safety notes

- Trading involves risk of loss. This is educational software, with no warranty, as stated in the MIT license.
- Never commit real secrets, broker logins, or private webhook URLs.
- The EA caps volume with `InpMaxLots` and only closes positions that use its magic number.
- `tools/local_webhook_receiver.py` only binds to `127.0.0.1` (or `localhost` / `::1`). It refuses any other address, including `0.0.0.0`.

---

## Licence

MIT. See [LICENSE](LICENSE).

---

# 繁體中文說明

> **編譯與實測狀況：** EA 範例（`ea/LocalWebhookReceiverEA.mq5`）還沒經過編譯和實測。請使用者自行在 MetaEditor 編譯，並先用模擬帳戶測試。

這是一套教學用的 TradingView 快訊 JSON 範本，加上一個**只在本機運作**的 MetaTrader 5 示範程式，用來說明如何解析 webhook 風格的 JSON，並在眼前這台終端機下單或平倉。

這個專案**不會**連到 SynxBridge 的正式伺服器，也**不含**正式環境的金鑰、私人 webhook 網址、帳戶登入資料或任何內部引擎。

SynxBridge 本身是另一套已經上線的 SaaS 產品，網站是 [https://synxbridge.com](https://synxbridge.com)。若您是 SynxBridge 的使用者，請直接用官網帳戶裡產生的快訊訊息。這裡的檔案是給想研究公開 JSON 格式、或想在本機模擬帳戶上練習的人當起點。

## 裡面有什麼

| 路徑 | 用途 |
| --- | --- |
| `templates/` | 可直接複製的快訊內容：多、空、平多、平空、全部平倉，以及**僅供本機示範**的翻向。 |
| `ea/LocalWebhookReceiverEA.mq5` | 輕量 MT5 示範程式，讀取本機 JSON 檔並示範下單流程。 |
| `tools/local_webhook_receiver.py` | 只綁在本機的 HTTP 小工具，把收到的 JSON 寫成檔案給 EA 讀取，不會再轉送到別的地方。 |
| `examples/` | 本機測試用的 `curl` 指令。 |
| `LICENSE` | MIT 授權。 |

## 快訊 JSON 格式

欄位名稱跟 SynxBridge 公開教學裡的例子一致。這裡的值都只是占位，不是真實資料。

公開教學裡的動作是：`buy`＝買進、`sell`＝賣出、`close_buy`＝平掉多單、`close_sell`＝平掉空單、`close_all`＝全部平倉。進場和出場要各建一個快訊。平倉不需要手數、停損、停利。停損／停利在本示範裡以「點數」計算；公開教學的例子是：黃金填 300 點，代表價格差 3.00（在每點為 0.01 時）。

`reverse_buy`、`reverse_sell` 是本專案自行加上的教學用翻向動作（先平掉反向部位，再朝新方向開倉），**不是**公開教學裡列出的正式動作，請勿當成正式產品的 API。

## 本機測試（不會連到正式系統）

1. 用 MetaEditor 開啟並編譯 `ea/LocalWebhookReceiverEA.mq5`，掛到**模擬帳戶**的圖表上。
2. 在 EA 參數把 `InpSecret` 設成你要寫在 JSON 裡的同一個密碼，第一次請先把 `InpDryRun` 設成 `true`，只記錄、不下單。
3. 用下面的指令在本機啟動接收程式（預設只接受 `127.0.0.1`）：

```bash
python3 tools/local_webhook_receiver.py --out-dir ./signals
```

4. 再依 `examples/curl_tests.sh` 送出一筆範本，把產生的 JSON 放到 EA 監看的 `MQL5/Files` 資料夾。下一個計時週期，EA 就會解析並依設定記錄或下單。

TradingView 沒辦法從網際網路連到你電腦的 `127.0.0.1`。本專案故意不含對外隧道，也不會把快訊送到任何第三方或 SynxBridge 網址。若你之後自己架了公開的 HTTPS 端點，風險由你自行負責；請不要指向別人的伺服器。

## 編譯狀況

這份草稿**尚未編譯，也尚未在交易帳戶上實測**。作者的環境裡雖有 MetaEditor 的執行檔，但沒有可用的命令列編譯方式，因此不附上 `.ex5`。請你在 MetaEditor 自行編譯，並只在模擬帳戶測試。

## 授權與風險

MIT 授權，詳見 [LICENSE](LICENSE)。交易有虧損風險，本軟體僅供教學，不提供任何保證。請勿把真實密鑰、券商登入或私人 webhook 網址提交到版本庫。
