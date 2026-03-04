# YieldMax Dividend Payout Dashboard

Tkinter desktop app to track YieldMax ticker positions, fetch latest Group 2 dividend data from GlobeNewswire, estimate weekly/monthly payout totals, and export a portfolio summary to Excel.

## Features

- Enter/share holdings for multiple YieldMax tickers
- Pull latest dividend amounts from GlobeNewswire (Group 2 feed)
- Weekly + monthly payout projections
- Countdown to next Friday 9:00 PM (America/Los_Angeles)
- Export active positions to `dividend_summary_all_tickers.xlsx`
- Auto-refresh dividend data every 15 minutes

## Project Files

- `yieldmax_dividend_payout.py` — main application
- `requirements.txt` — runtime Python dependencies
- `requirements-build.txt` — runtime + PyInstaller build dependencies

## Requirements

- Python 3.10+ (recommended)
- Tkinter available in Python install

## Run Locally

```bash
cd yieldmax_dividend_payout
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python3 yieldmax_dividend_payout.py
```

## Build Executable (PyInstaller)

Install build deps:

```bash
pip install -r requirements-build.txt
```

Build single-file executable:

```bash
pyinstaller --onefile --windowed --name YieldMaxDashboard yieldmax_dividend_payout.py
```

Output executable:

- Linux/macOS: `dist/YieldMaxDashboard`
- Windows: `dist/YieldMaxDashboard.exe`

## Notes / Behavior

- Portfolio values are saved in `portfolio_data.json` (created at runtime).
- Export file is written as `dividend_summary_all_tickers.xlsx` in the app folder.
- If dividend fetch fails, app keeps running and shows a failure status.

## Screenshot

![YieldMax Dashboard](assets/dashboard.png)
