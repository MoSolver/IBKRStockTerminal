"""IBKR charting terminal - FastAPI backend.
Requires TWS or IB Gateway running with API enabled (paper: 7497, live: 7496).
Run:  python server.py   then open http://localhost:8000
"""
import asyncio, datetime as dt, logging, os
from contextlib import asynccontextmanager
from zoneinfo import ZoneInfo

import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from ib_async import IB, ScannerSubscription, Stock

NY = ZoneInfo("America/New_York")
IB_HOST = os.getenv("IB_HOST", "127.0.0.1")
IB_PORT = int(os.getenv("IB_PORT", "7497"))
IB_CLIENT_ID = int(os.getenv("IB_CLIENT_ID", "17"))
US_EXCH = {"NYSE", "NASDAQ", "ARCA", "AMEX", "BATS", "IEX", "NYSE ARCA", "NASDAQ.NMS", "PINK"}

# timeframe -> (IB bar size, history duration)
TF = {
    "1m": ("1 min", "2 D"), "5m": ("5 mins", "5 D"), "15m": ("15 mins", "10 D"),
    "1h": ("1 hour", "30 D"), "1D": ("1 day", "2 Y"), "1W": ("1 week", "10 Y"),
}
SCANS = {"active": "MOST_ACTIVE", "gainers": "TOP_PERC_GAIN", "losers": "TOP_PERC_LOSE", "volume": "HOT_BY_VOLUME"}

ib = IB()


class _HideCancelNoise(logging.Filter):
    """TWS reports every cancelled historical/scanner request as 'Error 162 ... cancelled'. Harmless."""
    def filter(self, record):
        m = record.getMessage()
        return not ("162" in m and "cancelled" in m)


logging.getLogger("ib_async.wrapper").addFilter(_HideCancelNoise())


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ib.connectAsync(IB_HOST, IB_PORT, clientId=IB_CLIENT_ID)
    ib.reqMarketDataType(3)  # fall back to delayed data when no live subscription
    yield
    ib.disconnect()


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")), name="static")


def market_open() -> bool:
    """Regular US session, Mon-Fri 09:30-16:00 ET. (Exchange holidays are not modelled;
    on a holiday the stream simply stays quiet.)"""
    n = dt.datetime.now(NY)
    return n.weekday() < 5 and dt.time(9, 30) <= n.time() < dt.time(16, 0)


def conv(b):
    """IB bar -> JSON candle. Intraday times are shifted so the chart axis shows New York time."""
    d = b.date
    if isinstance(d, dt.datetime):
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        t = int(d.timestamp()) + int(d.astimezone(NY).utcoffset().total_seconds())
    else:
        t = d.isoformat()
    return {"time": t, "open": b.open, "high": b.high, "low": b.low, "close": b.close, "volume": b.volume}


async def qualify(sym: str):
    c = Stock(sym.upper(), "SMART", "USD")
    ok = await ib.qualifyContractsAsync(c)
    if not ok:
        raise HTTPException(404, f"Unknown symbol {sym}")
    return c


@app.get("/")
async def index():
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))


@app.get("/api/search")
async def search(q: str):
    res = await ib.reqMatchingSymbolsAsync(q)
    out, seen = [], set()
    for r in res or []:
        c = r.contract
        if c.secType == "STK" and c.currency == "USD" and c.primaryExchange in US_EXCH and c.symbol not in seen:
            seen.add(c.symbol)
            out.append({"symbol": c.symbol, "exchange": c.primaryExchange})
    return out[:15]


@app.get("/api/scan")
async def scan(kind: str = "active"):
    sub = ScannerSubscription(instrument="STK", locationCode="STK.US.MAJOR",
                              scanCode=SCANS.get(kind, "MOST_ACTIVE"), numberOfRows=50)
    rows = await ib.reqScannerDataAsync(sub)
    return [{"symbol": r.contractDetails.contract.symbol,
             "exchange": r.contractDetails.contract.primaryExchange} for r in rows]


@app.get("/api/history")
async def history(symbol: str, tf: str = "5m"):
    if tf not in TF:
        raise HTTPException(400, "bad timeframe")
    c = await qualify(symbol)
    size, dur = TF[tf]
    bars = await ib.reqHistoricalDataAsync(c, "", dur, size, "TRADES", useRTH=True, formatDate=2)
    return {"symbol": symbol.upper(), "market_open": market_open(), "bars": [conv(b) for b in bars]}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    """Client sends {"symbol": "AAPL", "tf": "1m"}. If the market is open we subscribe to IB's
    keepUpToDate stream and push every candle update; otherwise we just report 'closed'."""
    await ws.accept()
    live = None

    def drop():
        nonlocal live
        if live is not None:
            try:
                ib.cancelHistoricalData(live)
            except Exception:
                pass
            live = None

    try:
        while True:
            msg = await ws.receive_json()
            drop()
            opened = market_open()
            await ws.send_json({"type": "status", "open": opened})
            if not opened:
                continue
            c = await qualify(msg["symbol"])
            size, dur = TF[msg["tf"]]
            live = await ib.reqHistoricalDataAsync(c, "", "1 D", size, "TRADES",
                                                   useRTH=True, formatDate=2, keepUpToDate=True)

            def on_update(bars, has_new, _ws=ws):
                if bars:
                    asyncio.create_task(_ws.send_json({"type": "bar", "bar": conv(bars[-1])}))
            live.updateEvent += on_update
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        drop()


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
