# 🤖 Binance Futures Testnet Trading Bot

A clean, well-structured Python CLI trading bot that places orders on the **Binance USDT-M Futures Testnet**.  
Built for the *Python Developer (Trading Bot)* application task.

---

## Table of Contents

- [Features](#features)
- [Project Structure](#project-structure)
- [Setup](#setup)
- [Configuration](#configuration)
- [How to Run](#how-to-run)
- [Command Reference](#command-reference)
- [Log Files](#log-files)
- [Assumptions & Design Decisions](#assumptions--design-decisions)

---

## Features

| Feature | Details |
|---|---|
| **Order types** | MARKET, LIMIT, STOP_MARKET (bonus) |
| **Sides** | BUY and SELL |
| **CLI** | `argparse` with sub-commands, `--help` on every command |
| **Validation** | Symbol, side, type, quantity, and price validated before any API call |
| **Logging** | Structured logs to `logs/trading_bot.log` (rotating, 5 MB max) |
| **Error handling** | API errors, network failures, and bad input handled gracefully |
| **Credentials** | Loaded from `.env` (never hard-coded) |
| **Structure** | Separate client, orders, validators, logging, and CLI layers |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package exports
│   ├── client.py            # Binance REST client (auth, signing, HTTP)
│   ├── orders.py            # Order placement logic + OrderResult dataclass
│   ├── validators.py        # Input validation (raises ValueError on bad input)
│   └── logging_config.py   # Rotating file + console logger setup
├── cli.py                   # CLI entry point (argparse sub-commands)
├── logs/
│   └── trading_bot.log      # Auto-created on first run
├── .env.example             # Template for credentials
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Python version

Requires **Python 3.8+**.

```bash
python --version   # should be 3.8 or higher
```

### 2. Clone / unzip the project

```bash
# If using git:
git clone <repo-url>
cd trading_bot

# Or unzip:
unzip trading_bot.zip && cd trading_bot
```

### 3. Create and activate a virtual environment

```bash
python -m venv .venv

# macOS / Linux:
source .venv/bin/activate

# Windows (PowerShell):
.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Get Binance Futures Testnet credentials

1. Visit **<https://testnet.binancefuture.com>**
2. Log in with your GitHub account (no KYC needed)
3. Go to **API Management** → **Create API Key**
4. Copy the **API Key** and **Secret Key**

### 6. Configure credentials

```bash
cp .env.example .env
```

Open `.env` and fill in your credentials:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> ⚠️ Never commit your `.env` file. It's in `.gitignore` by default.

---

## How to Run

All commands are run from the project root with `python cli.py`.

### Place a Market BUY order

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Place a Limit SELL order

```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 107000
```

### Place a Stop-Market BUY order (bonus)

```bash
python cli.py place --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000
```

### View account balances

```bash
python cli.py account
```

### View open orders

```bash
python cli.py open-orders --symbol BTCUSDT
```

### Get help

```bash
python cli.py --help
python cli.py place --help
```

---

## Command Reference

### `place` — Place a new order

| Flag | Short | Required | Description |
|---|---|---|---|
| `--symbol` | `-s` | ✅ | Trading pair (e.g. `BTCUSDT`) |
| `--side` | | ✅ | `BUY` or `SELL` |
| `--type` | `-t` | ✅ | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--quantity` | `-q` | ✅ | Base asset quantity (e.g. `0.001`) |
| `--price` | `-p` | LIMIT only | Limit price |
| `--stop-price` | | STOP_MARKET only | Stop trigger price |

### `account` — Show account balances

No additional flags required.

### `open-orders` — List open orders

| Flag | Short | Required | Description |
|---|---|---|---|
| `--symbol` | `-s` | ❌ | Filter by symbol (optional) |

---

## Sample Output

```
  ╔══════════════════════════════════════════════╗
  ║        Binance Futures Testnet Bot           ║
  ╚══════════════════════════════════════════════╝

  Order Request
  ────────────────────────────────────────────
  Symbol:                        BTCUSDT
  Side:                          BUY
  Order Type:                    MARKET
  Quantity:                      0.001

  Order Response
  ────────────────────────────────────────────
  Order ID:                      3847291045
  Client Order ID:               x-abc123def456
  Symbol:                        BTCUSDT
  Side:                          BUY
  Type:                          MARKET
  Status:                        FILLED
  Price:                         —
  Avg Fill Price:                104213.50
  Quantity:                      0.001
  Executed Qty:                  0.001
  Time in Force:                 GTC

  ✓  Order placed successfully!
```

---

## Log Files

Logs are written to `logs/trading_bot.log` automatically on first run.  
The file rotates at 5 MB with up to 3 backup files kept.

Sample entries are included in `logs/trading_bot.log` demonstrating:
- A successful MARKET order
- A successful LIMIT order
- A successful STOP_MARKET order (bonus)
- Validation error examples

Log format:
```
YYYY-MM-DD HH:MM:SS | LEVEL    | logger.name | message
```

---

## Assumptions & Design Decisions

| Item | Decision |
|---|---|
| **API layer** | Direct `requests` calls (no `python-binance`) — fewer dependencies, full control over request signing |
| **Credentials** | `python-dotenv` loads from `.env`; never passed via CLI flags |
| **Decimal precision** | `Decimal` used internally for quantity/price validation; converted to `str` before sending to API |
| **Time in force** | Defaults to `GTC` for LIMIT orders; not exposed as a CLI flag to keep the interface simple |
| **STOP_MARKET** | Uses `stopPrice` parameter; the `--price` flag is re-used as `--stop-price` for this type |
| **Console logging** | Only `WARNING` and above shown in console; `INFO`/`DEBUG` goes to the log file only |
| **Testnet URL** | Hard-coded to `https://testnet.binancefuture.com`; not configurable by design (this is a testnet bot) |

---

## Dependencies

```
requests>=2.31.0      # HTTP client
python-dotenv>=1.0.0  # .env file loading
```

Both are lightweight, production-grade, and widely used.
