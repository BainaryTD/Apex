# 🤖 Trading Bot Pro — MVP

> **แอปพลิเคชัน Desktop สำหรับ Algorithmic Trading**  
> รองรับ หุ้น · Crypto · ทองคำ | Paper Trading · Backtesting | PyQt5 Dark UI

---

## 📋 สารบัญ

- [ภาพรวมโปรเจกต์](#ภาพรวมโปรเจกต์)
- [คุณสมบัติหลัก](#คุณสมบัติหลัก)
- [System Architecture](#system-architecture)
- [โครงสร้างโฟลเดอร์](#โครงสร้างโฟลเดอร์)
- [Database Schema](#database-schema)
- [การติดตั้ง](#การติดตั้ง)
- [การตั้งค่า .env](#การตั้งค่า-env)
- [วิธีรัน](#วิธีรัน)
- [การใช้งาน UI](#การใช้งาน-ui)
- [Strategy ที่รองรับ](#strategy-ที่รองรับ)
- [Risk Management](#risk-management)
- [Backtesting](#backtesting)
- [Threading & Thread Safety](#threading--thread-safety)
- [วิธีขยายระบบ](#วิธีขยายระบบ)
- [Dependencies](#dependencies)
- [Roadmap](#roadmap)

---

## ภาพรวมโปรเจกต์

Trading Bot Pro คือแอปพลิเคชัน Desktop ที่พัฒนาด้วย Python สำหรับการเทรดแบบ Algorithmic  
ออกแบบด้วย **Layered Clean Architecture** โดยแยก UI, Business Logic, Data, และ Execution ออกจากกันอย่างชัดเจน

```
UI Layer (PyQt5)
     ↕ pyqtSignal/slot เท่านั้น
Service Layer (BotService, BacktestService)
     ↕
Core Logic (Strategy Engine · Risk Manager · Executor)
     ↕
Data Layer (yfinance · Binance · DataManager)
     ↕
Database Layer (SQLite → PostgreSQL-ready)
```

### โหมดการทำงาน

| โหมด | คำอธิบาย | สถานะ |
|------|----------|--------|
| **Paper Trading** | จำลองการเทรดด้วยเงินสมมติ | ✅ พร้อมใช้ |
| **Backtesting** | ทดสอบย้อนหลังกับข้อมูลจริง | ✅ พร้อมใช้ |
| **Live Trading** | เชื่อมต่อ Broker API จริง | 🔧 Architecture ready (ต้อง implement executor) |

---

## คุณสมบัติหลัก

### 📊 Trading Engine
- ✅ EMA Crossover + RSI Filter Strategy (พร้อม slot เพิ่ม strategy ใหม่)
- ✅ Signal generation: BUY / SELL / HOLD พร้อม confidence score
- ✅ Real-time polling loop (configurable interval)

### 🛡️ Risk Management
- ✅ Fixed-Fractional Position Sizing
- ✅ Stop Loss / Take Profit อัตโนมัติ
- ✅ Max Open Positions limit
- ✅ Daily Loss Limit
- ✅ Max Drawdown Protection
- ✅ Fee + Slippage simulation

### 🔬 Backtesting
- ✅ Bar-by-bar event-driven backtesting
- ✅ Equity curve
- ✅ Win Rate, Sharpe Ratio, Sortino Ratio, Profit Factor
- ✅ Max Drawdown %, Best/Worst Trade
- ✅ รวม Fee + Slippage จริง

### 📈 Market Data
- ✅ **Crypto**: Binance REST API (ไม่ต้องใช้ API Key สำหรับ public data)
- ✅ **Stock**: yfinance (AAPL, MSFT, NVDA ฯลฯ)
- ✅ **ทองคำ**: yfinance (GC=F, GLD)
- ✅ **หุ้นไทย**: yfinance (PTT.BK, AOT.BK ฯลฯ)
- ✅ In-memory OHLCV caching

### 🖥️ Desktop UI (PyQt5)
- ✅ Dark Professional Theme
- ✅ Sidebar Navigation
- ✅ 9 หน้าจอ: Dashboard, Market Watch, Chart, Strategy, Backtest, Portfolio, Trade History, Logs, Settings
- ✅ Candlestick Chart ด้วย pyqtgraph (real-time capable)
- ✅ EMA + RSI Indicator overlay
- ✅ Live Log Console
- ✅ Real-time Price Polling

---

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    PyQt5 Desktop UI                      │
│   Dashboard · Market Watch · Chart · Strategy · ...     │
│   (ห้ามเรียก DB หรือ API โดยตรง — ผ่าน Service เท่านั้น)  │
└──────────────────────┬──────────────────────────────────┘
                       │ pyqtSignal / slot
┌──────────────────────▼──────────────────────────────────┐
│                   Service Layer                          │
│   BotService · BacktestService · MarketService          │
└───┬──────────┬───────────────┬─────────────────────┬───┘
    │          │               │                     │
┌───▼──┐  ┌───▼────┐  ┌───────▼────┐  ┌────────────▼──┐
│ Data │  │Strategy│  │  Backtest  │  │  Execution    │
│Module│  │Engine  │  │  Engine    │  │  (Paper/Live) │
└───┬──┘  └───┬────┘  └───────┬────┘  └────────────┬──┘
    │         │               │                    │
    └─────────┴───────────────┴────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────┐
│              Database Layer (SQLite)                     │
│   market_data · trades · positions · settings · logs    │
└─────────────────────────────────────────────────────────┘
```

---

## โครงสร้างโฟลเดอร์

```
bot_trade/
│
├── main.py                        # Entry point — Boot sequence
├── requirements.txt               # Python dependencies
├── .env.example                   # Template สำหรับ config
├── .env                           # ❌ ห้าม commit ไปยัง git
│
├── config/
│   ├── __init__.py
│   └── settings.py                # โหลด .env → AppSettings dataclass
│
├── core/
│   ├── __init__.py
│   ├── enums.py                   # Enums ทั้งหมด: BotMode, Side, SignalType ฯลฯ
│   └── signal_model.py            # Dataclasses: TradeSignal, Order, Position, TradeRecord
│
├── data/
│   ├── __init__.py
│   ├── base_adapter.py            # Abstract interface สำหรับ data adapters
│   ├── stock_adapter.py           # yfinance: หุ้น + ทองคำ
│   ├── crypto_adapter.py          # Binance REST API
│   └── data_manager.py            # Unified routing + in-memory cache
│
├── strategies/
│   ├── __init__.py
│   ├── base_strategy.py           # Abstract BaseStrategy
│   ├── ema_rsi_strategy.py        # EMA Crossover + RSI Filter
│   └── strategy_factory.py        # Registry pattern: สร้าง strategy จากชื่อ
│
├── risk/
│   ├── __init__.py
│   └── risk_manager.py            # Position sizing, SL/TP, guards
│
├── execution/
│   ├── __init__.py
│   └── paper_executor.py          # Paper trading simulator (slippage + fee)
│
├── backtest/
│   ├── __init__.py
│   ├── engine.py                  # Bar-by-bar backtesting loop
│   └── metrics.py                 # Sharpe, Sortino, max drawdown, win rate
│
├── database/
│   ├── __init__.py
│   ├── connection.py              # Thread-local SQLite connection manager
│   ├── schema.py                  # DDL: CREATE TABLE statements
│   ├── trade_repo.py              # Trade CRUD + stats queries
│   ├── position_repo.py           # Position CRUD
│   └── settings_repo.py           # Key-value settings store
│
├── services/
│   ├── __init__.py
│   └── bot_service.py             # Orchestration: Strategy → Risk → Executor
│
├── ui/
│   ├── __init__.py
│   ├── styles.py                  # Dark QSS theme (GitHub-inspired)
│   ├── workers.py                 # QThread workers (thread-safe)
│   ├── main_window.py             # QMainWindow + sidebar + navigation
│   ├── screens/
│   │   ├── dashboard.py           # ภาพรวม Bot Status + PnL + Signal
│   │   ├── market_watch.py        # ตารางราคา real-time
│   │   ├── chart_panel.py         # Candlestick + EMA + RSI (pyqtgraph)
│   │   ├── strategy_control.py    # ตั้งค่า Strategy + Start/Stop Bot
│   │   ├── backtest_screen.py     # Backtest UI + Equity Curve
│   │   ├── portfolio_screen.py    # Open Positions
│   │   ├── trade_history.py       # ประวัติการเทรด
│   │   ├── log_viewer.py          # Real-time Log Console
│   │   └── settings_screen.py     # API Keys + App Settings
│   └── widgets/
│       └── stat_card.py           # Reusable KPI card widget
│
├── utils/
│   ├── __init__.py
│   ├── logger.py                  # Colored logging + Qt signal bridge
│   └── formatters.py             # Price, PnL, date formatters
│
├── logs/                          # Log files (auto-created)
└── data/                          # SQLite database (auto-created)
    └── trading_bot.db
```

---

## Database Schema

### `market_data` — ข้อมูล OHLCV cache
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto |
| symbol | TEXT | เช่น BTCUSDT |
| timeframe | TEXT | 1m, 1h, 1d |
| timestamp | INTEGER | Unix epoch ms |
| open/high/low/close/volume | REAL | ข้อมูลราคา |
| source | TEXT | binance, yfinance |

### `trades` — ประวัติการเทรดทั้งหมด
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto |
| symbol | TEXT | Symbol |
| strategy_name | TEXT | ชื่อ strategy |
| side | TEXT | BUY / SELL |
| qty | REAL | จำนวน |
| entry_price / exit_price | REAL | ราคาเข้า/ออก |
| entry_time / exit_time | INTEGER | Epoch ms |
| stop_loss / take_profit | REAL | ระดับ SL/TP |
| fee | REAL | ค่าธรรมเนียม |
| pnl | REAL | กำไร/ขาดทุน |
| status | TEXT | OPEN / CLOSED |
| mode | TEXT | PAPER / LIVE |

### `positions` — Open positions ปัจจุบัน
| Column | Type | Description |
|--------|------|-------------|
| symbol | TEXT UNIQUE | 1 row ต่อ symbol |
| side | TEXT | BUY / SELL |
| qty / avg_entry / current_price | REAL | สถานะ position |
| stop_loss / take_profit | REAL | ระดับออก |
| unrealized_pnl | REAL | กำไรขาดทุนที่ยังไม่ realize |

### `settings` — Key-value configuration store
| Column | Type | Description |
|--------|------|-------------|
| key | TEXT PK | ชื่อ setting |
| value | TEXT | ค่า |

### `app_logs` — Application logs
| Column | Type | Description |
|--------|------|-------------|
| level | TEXT | INFO, WARNING, ERROR |
| module | TEXT | ชื่อ module |
| message | TEXT | Log message |
| timestamp | INTEGER | Epoch |

### `backtest_results` — ผลลัพธ์ backtest
| Column | Type | Description |
|--------|------|-------------|
| symbol / strategy_name | TEXT | Parameters |
| win_rate / sharpe_ratio / max_drawdown | REAL | Metrics |
| result_json | TEXT | Full trade list JSON |

---

## การติดตั้ง

### ความต้องการของระบบ
- **Python 3.12+** (ทดสอบบน 3.13.4)
- **Windows 10/11** (ทดสอบแล้ว)
- RAM ขั้นต่ำ 4GB (แนะนำ 8GB+)

### ขั้นตอน

```bash
# 1. Clone หรือ Download โปรเจกต์
cd bot_trade

# 2. ติดตั้ง dependencies
pip install -r requirements.txt

# 3. คัดลอก .env template
copy .env.example .env

# 4. แก้ไข .env ตามต้องการ (ดูหัวข้อถัดไป)
notepad .env

# 5. รันแอป
python main.py
```

---

## การตั้งค่า .env

```env
# ── โหมดการทำงาน ──────────────────────────────────────────
APP_MODE=paper              # paper | live
LOG_LEVEL=INFO              # DEBUG | INFO | WARNING | ERROR

# ── Database ──────────────────────────────────────────────
DB_PATH=./data/trading_bot.db

# ── Binance (Crypto) ──────────────────────────────────────
BINANCE_API_KEY=           # ไม่จำเป็นสำหรับ paper trading
BINANCE_API_SECRET=
BINANCE_TESTNET=true       # true = ใช้ testnet (ปลอดภัย)

# ── Default ───────────────────────────────────────────────
DEFAULT_SYMBOL=BTCUSDT
DEFAULT_TIMEFRAME=1h
DEFAULT_INITIAL_CAPITAL=10000.0

# ── Risk ──────────────────────────────────────────────────
DEFAULT_RISK_PER_TRADE=1.0        # % ของ capital ต่อเทรด
DEFAULT_STOP_LOSS_PCT=2.0          # % stop loss
DEFAULT_TAKE_PROFIT_PCT=4.0        # % take profit
DEFAULT_MAX_OPEN_POSITIONS=5
DEFAULT_MAX_DAILY_LOSS_PCT=5.0
DEFAULT_MAX_DRAWDOWN_PCT=15.0

# ── Strategy ──────────────────────────────────────────────
DEFAULT_EMA_FAST=9
DEFAULT_EMA_SLOW=21
DEFAULT_RSI_PERIOD=14
DEFAULT_RSI_OVERSOLD=30
DEFAULT_RSI_OVERBOUGHT=70
```

> ⚠️ **สำคัญ**: อย่า commit ไฟล์ `.env` ขึ้น Git  
> เพิ่ม `.env` ใน `.gitignore` เสมอ

---

## วิธีรัน

```bash
# รันแอปพลิเคชัน
python main.py
```

### Boot Sequence อัตโนมัติ
1. โหลด `.env` → `AppSettings`
2. Setup logging (colored console + rotating file)
3. สร้าง SQLite DB + tables (ถ้ายังไม่มี)
4. สร้าง `DataManager` (stock/crypto/gold adapters)
5. สร้าง `BotService`
6. Launch PyQt5 → แสดง `MainWindow`

---

## การใช้งาน UI

### 1. 📊 Dashboard
- ดู **Bot Status**, **Balance**, **PnL**, จำนวนเทรดวันนี้
- ดู **Latest Signal** และ trend
- ดู **Recent Log** แบบ mini console

### 2. 📈 Market Watch
- ตาราง real-time ราคาทุก symbol ใน watchlist
- อัปเดตทุก 30 วินาที (PricePollWorker)
- พิมพ์ filter symbol ได้

### 3. 📉 Chart
- เลือก Symbol + Timeframe → คลิก **Load Chart**
- แสดง Candlestick + EMA Fast (เหลือง) + EMA Slow (น้ำเงิน)
- RSI panel แยกด้านล่าง พร้อมเส้น 70/30

### 4. ⚙️ Strategy Control
- ตั้งค่า EMA period, RSI threshold
- ตั้งค่า Risk: SL%, TP%, Risk per trade, Max positions
- คลิก **💾 Save Config** → บันทึกลง DB
- คลิก **▶ Start Bot (Paper)** → เริ่ม trading loop
- คลิก **■ Stop Bot** → หยุดสะอาด

### 5. 🔬 Backtest
- เลือก Symbol, Timeframe, ช่วงวันที่
- คลิก **▶ Run Backtest** → รันใน background thread
- ดู Equity Curve + Metrics (Win Rate, Sharpe, Max DD ฯลฯ)
- ดู Trade List แต่ละเทรด

### 6. 💼 Portfolio
- ตาราง Open Positions ปัจจุบัน
- แสดง Avg Entry, Current Price, SL, TP, Unrealized PnL

### 7. 📋 Trade History
- ตาราง closed trades ทั้งหมด
- Filter: All / Winners / Losers

### 8. 📜 Logs
- Real-time log console เชื่อมกับ Python logging
- Filter level: DEBUG / INFO / WARNING / ERROR

### 9. 🔧 Settings
- API Keys (Binance, Alpaca)
- Paper/Live mode
- Watchlist symbols, Polling interval
- Fee rate, Slippage simulation

---

## Strategy ที่รองรับ

### EMA Crossover + RSI Filter (`EMA_RSI`)

**Logic:**
```
BUY  เมื่อ: EMA_fast ตัดขึ้นเหนือ EMA_slow  AND  RSI < rsi_overbought
SELL เมื่อ: EMA_fast ตัดลงใต้ EMA_slow     AND  RSI > rsi_oversold
HOLD: ในทุกกรณีอื่น
```

**Parameters:**
| Parameter | Default | Description |
|-----------|---------|-------------|
| ema_fast | 9 | Fast EMA period |
| ema_slow | 21 | Slow EMA period |
| rsi_period | 14 | RSI period |
| rsi_overbought | 70 | RSI ห้ามซื้อถ้า > ค่านี้ |
| rsi_oversold | 30 | RSI ห้ามขายถ้า < ค่านี้ |

### เพิ่ม Strategy ใหม่

```python
# 1. สร้างไฟล์ strategies/my_strategy.py
from strategies.base_strategy import BaseStrategy, StrategyConfig
from core.signal_model import TradeSignal

class MyStrategy(BaseStrategy):
    def get_min_required_bars(self) -> int:
        return 50  # จำนวน candle ขั้นต่ำที่ต้องการ

    def generate_signal(self, df, symbol) -> TradeSignal:
        # วิเคราะห์ df และ return TradeSignal
        ...

# 2. ลงทะเบียนใน strategies/strategy_factory.py
from strategies.my_strategy import MyStrategy
_REGISTRY["MY_STRATEGY"] = MyStrategy

# เท่านี้พอ — UI จะแสดงใน dropdown อัตโนมัติ
```

---

## Risk Management

### Position Sizing (Fixed Fractional)
```
risk_amount   = capital × (risk_per_trade% / 100)
stop_distance = entry_price × (stop_loss% / 100)
qty           = (risk_amount / stop_distance) / entry_price
```

**ตัวอย่าง:**
- Capital: $10,000 | Risk/Trade: 1% | Stop Loss: 2%
- Risk Amount = $100
- ถ้า BTC = $43,000 → qty = ($100/0.02)/$43,000 ≈ 0.116 BTC

### Guards (ทำงานทุกครั้งก่อน execute)
1. **Max Open Positions**: บล็อกถ้า positions ≥ limit
2. **Daily Loss Limit**: หยุดเทราดถ้าขาดทุนวันนี้ > X%
3. **Max Drawdown**: หยุดถ้า portfolio drawdown > X%
4. **Invalid Size**: บล็อกถ้า qty = 0

---

## Backtesting

```
วิธีทำงาน (Bar-by-bar simulation):

Bar 1 → 50: warm-up (คอมพิวต์ indicator)
Bar 51: strategy.generate_signal(df[0:51]) → สัญญาณแรก
  → ถ้า BUY: คำนวณ qty/SL/TP → เปิด position
Bar 52: ตรวจสอบ SL/TP ก่อน → generate signal ใหม่
  ...
Bar N (สุดท้าย): ปิด open position ที่เหลือด้วย "end_of_data"
→ คำนวณ metrics: winrate, sharpe, max_drawdown, PF
```

**Simulation รวม:**
- ✅ Fee ทั้งขาเข้าและขาออก
- ✅ Slippage (adverse)
- ✅ SL/TP trigger จาก High/Low ของแท่งเทียน

---

## Threading & Thread Safety

### Workers ทั้งหมด

```
Main Thread (Qt Event Loop)
│
├── BotWorker (QThread)         ← Trading loop ทุก N วินาที
│   └── emit cycle_complete → MainWindow.on_bot_cycle()
│
├── BacktestWorker (QThread)    ← รัน backtest ใน background
│   └── emit progress/result_ready → BacktestScreen.display_result()
│
├── DataFetchWorker (QThread)   ← Fetch OHLCV สำหรับ chart
│   └── emit data_ready → ChartPanel.update_chart()
│
└── PricePollWorker (QThread)   ← Market Watch polling ทุก 30s
    └── emit prices_updated → MarketWatchScreen.update_prices()
```

### กฎที่ต้องทำตามเสมอ

| ✅ ทำ | ❌ อย่าทำ |
|-------|---------|
| ใช้ `pyqtSignal.emit()` เพื่อส่งข้อมูลกลับ UI | เรียก `widget.setText()` จาก thread |
| แต่ละ thread มี SQLite connection ของตัวเอง | Share connection ระหว่าง threads |
| เก็บ reference worker ไว้ใน `self._worker` | ปล่อยให้ GC destroy thread ที่ยังทำงานอยู่ |
| เรียก `worker.stop()` + `worker.wait()` ก่อนปิดแอป | `worker.terminate()` โดยไม่ cleanup |

---

## วิธีขยายระบบ

### Paper Trading → Live Trading

```
1. สร้าง execution/live_executor.py
   └── Implement interface เดียวกับ PaperExecutor
   └── เชื่อม Binance/Alpaca API สำหรับ order placement

2. แก้ไข services/bot_service.py
   if mode == BotMode.LIVE:
       self._executor = LiveExecutor(api_key, api_secret)
   else:
       self._executor = PaperExecutor(...)

3. ใส่ API Keys ใน Settings screen
4. เปลี่ยน Mode → "live"
5. ทดสอบบน Testnet ก่อนเสมอ
```

### SQLite → PostgreSQL

```python
# database/connection.py — เปลี่ยนแค่ฟังก์ชันเดียว
import psycopg2

def get_connection():
    return psycopg2.connect(
        host=settings.db_host,
        database=settings.db_name,
        user=settings.db_user,
        password=settings.db_password,
    )
# Repositories ทั้งหมดไม่ต้องเปลี่ยน
```

### เพิ่ม Broker ใหม่ (เช่น Alpaca)

```python
# data/alpaca_adapter.py
from data.base_adapter import BaseMarketDataAdapter

class AlpacaAdapter(BaseMarketDataAdapter):
    def fetch_ohlcv(self, symbol, timeframe, ...):
        ...
    def get_current_price(self, symbol):
        ...

# data/data_manager.py
self._adapters["stock"] = AlpacaAdapter(api_key, api_secret)
```

---

## Dependencies

```
PyQt5==5.15.10          # GUI Framework
pyqtgraph==0.13.7       # Real-time charts (candlestick, indicators)
pandas==2.2.2           # DataFrame processing
numpy==1.26.4           # Numerical computation
ta==0.11.0              # Technical Analysis indicators
yfinance==0.2.40        # Stock/Gold market data (free)
python-binance==1.0.19  # Crypto market data + trading
requests==2.32.3        # HTTP fallback
python-dotenv==1.0.1    # .env configuration loader
colorlog==6.8.2         # Colored terminal logging
pytz==2024.1            # Timezone support
```

**ไม่ต้องติดตั้งเพิ่ม:**
- `sqlite3` — built-in Python
- `logging` — built-in Python
- `threading` — built-in Python
- `dataclasses` — built-in Python 3.7+

---

## Roadmap

### v1.0 MVP (ปัจจุบัน) ✅
- [x] Paper Trading Engine
- [x] Backtesting System
- [x] EMA + RSI Strategy
- [x] Full PyQt5 Desktop UI (9 screens)
- [x] SQLite Database
- [x] Thread-safe Architecture

### v1.1 (ถัดไป)
- [ ] MACD Strategy
- [ ] Bollinger Bands Strategy
- [ ] Multi-symbol simultaneous trading
- [ ] Telegram notification alerts
- [ ] Export trade history to CSV/Excel

### v2.0 (Production)
- [ ] Live Trading (Binance + Alpaca)
- [ ] PostgreSQL migration
- [ ] Portfolio optimization
- [ ] Machine Learning signals
- [ ] Web dashboard (FastAPI + React)

---

## โครงสร้างไฟล์สำคัญ (Quick Reference)

| ต้องการทำอะไร | ไปดูที่ |
|-------------|--------|
| เพิ่ม Strategy | `strategies/` + ลงทะเบียน `strategy_factory.py` |
| เปลี่ยน Risk Rules | `risk/risk_manager.py` |
| เพิ่ม Data Source | `data/` + ลงทะเบียน `data_manager.py` |
| แก้ UI หน้าจอ | `ui/screens/` |
| เพิ่ม DB table | `database/schema.py` + สร้าง `_repo.py` ใหม่ |
| แก้สี/theme | `ui/styles.py` |
| เพิ่ม settings | `.env.example` + `config/settings.py` + `database/schema.py` |

---

## License

MIT License — ใช้งาน แก้ไข ต่อยอดได้อิสระ

---

> **⚠️ คำเตือน**: ระบบนี้พัฒนาเพื่อการศึกษาและทดสอบ  
> การเทรดด้วยเงินจริงมีความเสี่ยง โปรด backtest และ paper trade ก่อนเสมอ  
> ผู้พัฒนาไม่รับผิดชอบต่อผลขาดทุนจากการใช้งาน
