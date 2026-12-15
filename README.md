# IBKR Terminal

A TradingView-style charting terminal for US stocks, powered by Interactive Brokers (IBKR).

- **Backend:** Python (FastAPI + `ib_async`) talking to TWS / IB Gateway
- **Frontend:** a single HTML page using the TradingView `lightweight-charts` library
- **Features:** candlestick charts for US stocks, live streaming candles while the market is open, indicators, drawing tools, a clickable strategy backtester with a parameter menu, a scanner watchlist, and a 60-second auto-refresh on the open chart

---
## Running Display
![alt](https://github.com/MoSolver/IBKRStockTerminal/blob/main/images/demo.png)
---
---

## Project structure

```
usdviz/
├── server.py          # FastAPI server + IBKR connection
├── requirements.txt
├── README.md
└── static/
    ├── index.html     # the terminal UI
    └── lw.js          # lightweight-charts library (must be lowercase "lw.js")
```

---

## 1. Install Interactive Brokers (TWS or IB Gateway)

The app does not talk to IBKR's servers directly. It connects to a program running on your computer, either **Trader Workstation (TWS)** or the lighter **IB Gateway**. Either works.

### 1.1 Get an account

1. Create an account at <https://www.interactivebrokers.com>.
2. A free **paper trading** account is recommended for development. Create it from Account Management (Settings → Account Settings → Paper Trading Account). It has its own username and password.

### 1.2 Download and install

1. Go to <https://www.interactivebrokers.com/en/trading/tws.php> (TWS) or the IB Gateway download page linked from it.
2. Choose your operating system and download the installer.
3. Install:
   - **Windows / macOS:** run the installer and follow the prompts.
   - **Linux (Ubuntu):** make the downloaded `.sh` installer executable and run it:
     ```bash
     chmod +x <downloaded-installer>.sh
     ./<downloaded-installer>.sh
     ```
4. Launch TWS (or IB Gateway) and log in. Choose **Paper Trading** to use your paper account.

### 1.3 Enable the API

In TWS: **File → Global Configuration → API → Settings** (in IB Gateway: **Configure → Settings → API → Settings**).

| Setting | Value |
|---|---|
| Enable ActiveX and Socket Clients | **Checked** |
| Socket port | `7497` for paper trading, `7496` for live |
| Read-Only API | Checked is fine (this app never places orders) |
| Trusted IPs | Include `127.0.0.1` |

Click **Apply**, then **OK**. If TWS shows an "accept incoming connection" prompt when the server starts, accept it.

### 1.4 Market data

- Without a market-data subscription, IBKR supplies **delayed** data. The server requests delayed data automatically as a fallback, so charts still work.
- For real-time quotes, subscribe to US market data in **Account Management → Settings → Market Data Subscriptions**.

---

## 2. Set up the application

### 2.1 Requirements

- Python 3.10 or newer
- TWS or IB Gateway running and logged in (section 1)

### 2.2 Install dependencies

From the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2.3 Add the chart library

The page needs `static/lw.js` (lightweight-charts v4.1.3). To get it:

```bash
npm pack lightweight-charts@4.1.3
tar xzf lightweight-charts-4.1.3.tgz
cp package/dist/lightweight-charts.standalone.production.js static/lw.js
```

The filename is case-sensitive on Linux: it must be `lw.js` in lowercase, inside the `static` folder.

### 2.4 Run it

```bash
python3 server.py
```

Open <http://127.0.0.1:8000> in your browser. Chrome or Firefox is recommended. VS Code's built-in browser limits WebSockets and hides console errors.

### 2.5 Configuration

Set these environment variables if your setup differs from the defaults:

| Variable | Default | Meaning |
|---|---|---|
| `IB_HOST` | `127.0.0.1` | Where TWS / Gateway runs |
| `IB_PORT` | `7497` | `7497` paper, `7496` live (Gateway uses `4002` paper, `4001` live) |
| `IB_CLIENT_ID` | `17` | Any unique integer |

Example: `IB_PORT=4002 python3 server.py`

---

## 3. Using the terminal

- **Symbol box:** type any US ticker and press Enter, or pick from the search dropdown.
- **Timeframes:** 1m, 5m, 15m, 1h, 1D, 1W.
- **Watchlist (right):** IBKR scanner tabs for Active, Gainers, Losers and Volume. Click a row to load it.
- **Indicators:** SMA 20, SMA 50, EMA 21, Bollinger Bands.
- **Drawing tools (left):** trend line, horizontal line, clear.
- **Strategy Tester:** choose SMA Cross, RSI, Bollinger Revert or Breakout, edit its parameters (plus capital, position size, commission, stop loss and take profit), then click **Run backtest**. Buy and sell markers are drawn on the chart, with stats and a trade list below.
- **Live stream:** when the US market is open (Mon–Fri, 09:30–16:00 ET) the status pill shows **Live** and candles update in real time.
- **Auto-refresh:** the "⟳ 60s" button refreshes only the currently open chart every minute. Click it to turn it off.

---

## 4. Troubleshooting

| Symptom | Fix |
|---|---|
| Page shows "Connecting" and the chart is empty | `static/lw.js` is missing or misnamed. Check it exists and hard refresh with Ctrl+Shift+R. |
| Python traceback about connecting on startup | TWS / Gateway isn't running, the API isn't enabled, or the port is wrong (section 1.3). |
| Connection accepted prompt in TWS | Accept it, and add `127.0.0.1` to Trusted IPs. |
| "Error 162 ... cancelled" in the log | Harmless. IBKR confirms that a finished request was closed. The server hides these. |
| No live updates | The market is closed, or you lack a real-time data subscription. |

## 5. Known limitations

- IBKR has no API call that lists every stock. Use search for any symbol, and scanners for the most active names.
- Exchange holidays are not modelled. On a holiday the stream stays quiet.
- Backtests run in the browser on the bars currently loaded, entering long only at the next bar's open.
- This is a charting tool. It does not place orders.

---

## Prompt history

The prompts used to build this project, in order.

**Prompt 1**

> You programmed TradingView and now want to make a seperate interactive price chart with a lot of features from tradingview, but this time from Interactive Brokers. Build a full stack web terminal which looks at every stock on the US stock market on interactive brokers and places a request to plot candlesticks. If the us stock market is open, subscribe to the interactive brokers websocket api and stream live OHLC candlesticks. Allow a feature to backtest a strategy on each price chart with clickable buttons and a customizer menu for parameters. Build the server in Python using interactive brokers api and build the frontend using html. Make this tool look just like TradingView

**Prompt 2**

> *(Uploaded a screenshot of the VS Code window showing the terminal stuck on "Connecting" with an empty chart.)*
>
> This is my window

**Prompt 3**

> which directory do I save Lw.js in?

**Prompt 4**

> Add a refresh timer for every minute on a currently clicked stock (Not every single one)

**Prompt 5**

> *(Pasted the server terminal output showing the "Error 162 ... query cancelled" messages.)*

**Prompt 6**

> export this chat into a readme and also include how to install interactive brokers in the readme, how to set up this application. do not export the code, i just want the prompts i typed in to show on the readme
