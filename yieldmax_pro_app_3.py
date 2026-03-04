import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
import zoneinfo
import pandas as pd
import json
import os
import re
import requests
from bs4 import BeautifulSoup
from threading import Thread

# =============================
# CONFIG
# =============================

YIELDMAX_TICKERS = [
    "ABNY","AIYY","AMDY","AMZY","APLY","BABO","BRKC","CONY",
    "CRCO","CRSH","CVNY","DIPS","DISO","DRAY","FBY","FIAT",
    "GDXY","GMEY","GOOY","HIYY","HOOY","JPMO","MARO","MRNY",
    "MSFO","MSTY","NFLY","NVDY","OARK","PLTY","PYPY","RBLY",
    "RDYY","SMCY","SNOY","TSLY","TSMY","WNTR","XOMO","XYZY",
    "YBIT","YQQQ"
]

SAVE_FILE = "portfolio_data.json"
PACIFIC = zoneinfo.ZoneInfo("America/Los_Angeles")

# =============================
# MODEL
# =============================

class PortfolioModel:
    def __init__(self):
        self.shares = {}
        self.dividends = {}
        self.is_fetching = False

    def load(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r") as f:
                    self.shares = json.load(f)
            except:
                self.shares = {}
        else:
            self.shares = {}

    def save(self):
        with open(SAVE_FILE, "w") as f:
            json.dump(self.shares, f)

model = PortfolioModel()
model.load()

# =============================
# SCRAPER
# =============================

def fetch_group2_dividends():
    try:
        search_url = "https://www.globenewswire.com/en/search/keyword/YIELDMAX%252520GROUP2?pageSize=10"
        response = requests.get(search_url, timeout=10)
        if response.status_code != 200:
            return {}

        soup = BeautifulSoup(response.text, "html.parser")

        href = ""
        for paragraph in soup.find_all("div", class_="mainLink"):
            for a in paragraph("a"):
                link = a.get("href")
                if link and "Group-2" in link:
                    href = link
                    break
            if href:
                break

        if not href:
            return {}

        detail_url = f"https://www.globenewswire.com{href}"
        response = requests.get(detail_url, timeout=10)
        if response.status_code != 200:
            return {}

        soup = BeautifulSoup(response.text, "html.parser")
        table = soup.find("table")
        if not table:
            return {}

        dividends = {}

        for tr in table.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) < 4:
                continue

            ticker = tds[0].get_text(strip=True).upper()
            div_text = tds[3].get_text(strip=True)

            match = re.search(r"[\d\.]+", div_text)
            if match:
                dividends[ticker] = float(match.group())

        return dividends

    except Exception as e:
        print("Dividend fetch error:", e)
        return {}

# =============================
# BACKGROUND FETCH
# =============================

def fetch_dividends_background():
    if model.is_fetching:
        return

    model.is_fetching = True

    progress.configure(mode="indeterminate")
    progress.start(12)
    status_var.set("Fetching dividends...")

    def worker():
        data = fetch_group2_dividends()

        def finish():
            model.dividends = data
            model.is_fetching = False
            progress.stop()

            if data:
                status_var.set("Dividends updated successfully.")
            else:
                status_var.set("Failed to retrieve dividend data.")

            refresh_ui()

        root.after(0, finish)

    Thread(target=worker, daemon=True).start()

# =============================
# UI LOGIC
# =============================

def calculate_totals():
    weekly_total = 0

    for ticker in YIELDMAX_TICKERS:
        try:
            shares = float(share_entries[ticker].get())
        except:
            shares = 0

        dividend = model.dividends.get(ticker, 0)
        weekly_total += shares * dividend
        model.shares[ticker] = share_entries[ticker].get()

    return weekly_total

def refresh_ui():
    weekly_total = calculate_totals()

    weekly_var.set(f"Weekly Total: ${weekly_total:,.2f}")
    monthly_var.set(f"Monthly Projection: ${weekly_total * 4:,.2f}")

    tree.delete(*tree.get_children())
    for ticker in YIELDMAX_TICKERS:
        div = model.dividends.get(ticker, 0)
        tree.insert("", "end", values=(ticker, f"${div:.4f}"))

    model.save()

def debounce_update(event=None):
    if hasattr(root, "debounce_job"):
        root.after_cancel(root.debounce_job)
    root.debounce_job = root.after(400, refresh_ui)

# =============================
# EXPORT (RESTORED FULL VERSION)
# =============================

def export_dividend_summary_single_sheet():
    def worker():
        rows = []
        portfolio_total = 0

        for ticker in YIELDMAX_TICKERS:
            try:
                shares = float(share_entries[ticker].get())
            except:
                shares = 0

            if shares <= 0:
                continue

            last_div = model.dividends.get(ticker, 0)
            weekly_total = shares * last_div
            portfolio_total += weekly_total

            rows.append({
                "Ticker": ticker,
                "Shares": shares,
                "Last Dividend": round(last_div, 4),
                "Weekly Total (Shares x Dividend)": round(weekly_total, 2)
            })

        if not rows:
            root.after(0, lambda: messagebox.showinfo(
                "Export Dividends",
                "No positions with shares to export."
            ))
            return

        df_export = pd.DataFrame(rows)

        total_row = {
            "Ticker": "TOTAL",
            "Shares": "",
            "Last Dividend": "",
            "Weekly Total (Shares x Dividend)": round(portfolio_total, 2)
        }

        df_export = pd.concat(
            [df_export, pd.DataFrame([total_row])],
            ignore_index=True
        )

        df_export.to_excel("dividend_summary_all_tickers.xlsx", index=False)

        root.after(0, lambda: messagebox.showinfo(
            "Export Complete",
            f"Exported successfully.\n\nPortfolio Weekly Total: ${portfolio_total:,.2f}"
        ))

    Thread(target=worker, daemon=True).start()

# =============================
# TIMER
# =============================

def get_next_friday_9pm():
    now = datetime.now(PACIFIC)
    days_until_friday = (4 - now.weekday()) % 7
    next_friday = now + timedelta(days=days_until_friday)
    payout = next_friday.replace(hour=21, minute=0, second=0, microsecond=0)
    if now >= payout:
        payout += timedelta(days=7)
    return payout

def update_timer():
    next_payout = get_next_friday_9pm()
    now = datetime.now(PACIFIC)
    delta = next_payout - now

    days = delta.days
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, _ = divmod(remainder, 60)

    countdown_var.set(
        f"Next Payout: {next_payout.strftime('%Y-%m-%d %I:%M %p PST')} "
        f"({days}d {hours}h {minutes}m)"
    )

    root.after(60000, update_timer)

def schedule_auto_refresh():
    fetch_dividends_background()
    root.after(900000, schedule_auto_refresh)

# =============================
# GUI
# =============================

root = tk.Tk()
root.title("YieldMax Dashboard")
root.geometry("800x600")

main_frame = tk.Frame(root)
main_frame.pack(fill="both", expand=True, padx=10, pady=10)

tk.Label(main_frame, text="YieldMax Dashboard",
         font=("Segoe UI", 18, "bold")).pack(pady=10)

weekly_var = tk.StringVar()
monthly_var = tk.StringVar()
countdown_var = tk.StringVar()
status_var = tk.StringVar(value="Idle")

tk.Label(main_frame, textvariable=weekly_var,
         font=("Segoe UI", 14)).pack()
tk.Label(main_frame, textvariable=monthly_var,
         font=("Segoe UI", 14)).pack()
tk.Label(main_frame, textvariable=countdown_var,
         font=("Segoe UI", 12)).pack(pady=5)

# Buttons
button_frame = tk.Frame(main_frame)
button_frame.pack(pady=5)

tk.Button(button_frame, text="🔄 Refresh Now",
          command=fetch_dividends_background).pack(side="left", padx=5)

tk.Button(button_frame, text="💾 Export All Tickers",
          command=export_dividend_summary_single_sheet).pack(side="left", padx=5)

# Notebook
notebook = ttk.Notebook(main_frame)
notebook.pack(fill="both", expand=True)

dashboard_tab = tk.Frame(notebook)
notebook.add(dashboard_tab, text="Dashboard")

input_frame = tk.Frame(dashboard_tab)
input_frame.pack(fill="both", expand=True)

share_entries = {}
columns = 4
row = 0
col = 0

for ticker in YIELDMAX_TICKERS:
    frame = tk.Frame(input_frame)
    frame.grid(row=row, column=col, padx=10, pady=5)

    tk.Label(frame, text=ticker).grid(row=0, column=0)
    entry = tk.Entry(frame)
    entry.insert(0, model.shares.get(ticker, "0"))
    entry.grid(row=0, column=1)
    entry.bind("<KeyRelease>", debounce_update)

    share_entries[ticker] = entry

    col += 1
    if col >= columns:
        col = 0
        row += 1

weekly_tab = tk.Frame(notebook)
notebook.add(weekly_tab, text="This Week")

columns = ("Ticker", "Last Dividend")
tree = ttk.Treeview(weekly_tab, columns=columns, show="headings")
for col in columns:
    tree.heading(col, text=col)
tree.pack(fill="both", expand=True, padx=10, pady=10)

# Status Bar
status_frame = tk.Frame(root)
status_frame.pack(fill="x", side="bottom")

progress = ttk.Progressbar(status_frame, mode="indeterminate")
progress.pack(side="right", padx=10, pady=3)

tk.Label(status_frame, textvariable=status_var,
         anchor="w").pack(side="left", padx=10)

# =============================
# STARTUP
# =============================

fetch_dividends_background()
schedule_auto_refresh()
update_timer()

root.mainloop()
