"""
CBOE weekly-options universe download and enrichment.

Downloads the list of tickers that have weekly options from CBOE, then
enriches each one with price, sector, beta, next-earnings date, and
at-the-money implied volatility via yfinance.

Run as a script to produce a CSV report::

    python -m finmath.weeklys
"""

import csv
import os
import re
from datetime import datetime

import requests
import yfinance as yf

# ================= CONFIGURATION =================
CSV_URL = "https://www.cboe.com/available_weeklys/get_csv_download/"
ARCHIVE_DIR = "weeklys_archive"
# Set to True to wait for real IV (slower), or False to skip it (instant).
FETCH_REAL_IV = True
# =================================================


def ensure_archive_dir(archive_dir=ARCHIVE_DIR):
    """Create the archive directory if it does not already exist."""
    if not os.path.exists(archive_dir):
        os.makedirs(archive_dir)


def download_weeklys(archive_dir=ARCHIVE_DIR):
    """Download the raw CBOE weeklys CSV and return the saved file path."""
    headers = {'User-Agent': 'Mozilla/5.0'}
    print(f"Downloading CBOE Data from: {CSV_URL}...")
    try:
        response = requests.get(CSV_URL, headers=headers)
        response.raise_for_status()
        today_str = datetime.now().strftime("%Y-%m-%d")
        filepath = os.path.join(archive_dir, f"raw_weeklys_{today_str}.csv")
        with open(filepath, 'wb') as f:
            f.write(response.content)
        return filepath
    except Exception as e:
        print(f"Error downloading: {e}")
        return None


def parse_csv_to_data(filepath):
    """Parse the raw CBOE CSV into a ``{TICKER: NAME}`` dictionary."""
    data_map = {}
    try:
        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) < 2:
                    continue
                col0, col1 = row[0].strip(), row[1].strip()
                if not col0 or not col1:
                    continue
                if "Available Weeklys" in col0 or "Ticker" in col0:
                    continue
                # Skip rows where the second column is a date
                if re.search(r'\d{1,2}/\d{1,2}/\d{2,4}', col1):
                    continue

                data_map[col0] = col1
    except Exception as e:
        print(f"Error parsing: {e}")
    return data_map


def get_iv_and_earnings(ticker_symbol):
    """
    Fetch enrichment data for a single ticker via yfinance.

    Returns:
        dict: ``{"Price", "Sector", "Beta", "Earnings", "IV"}``.
    """
    try:
        tick = yf.Ticker(ticker_symbol)

        info = tick.info
        price = info.get('currentPrice', 0)
        sector = info.get('sector', 'N/A')
        beta = info.get('beta', 'N/A')

        # Next earnings date
        earnings = "N/A"
        try:
            cal = tick.calendar
            if cal is not None and not cal.empty:
                dates = cal.get('Earnings Date', [])
                if dates:
                    earnings = dates[0].strftime('%Y-%m-%d')
        except Exception:
            pass

        # At-the-money implied volatility (optional, slow)
        iv_display = "N/A"
        if FETCH_REAL_IV:
            try:
                opts = tick.options
                if opts:
                    chain = tick.option_chain(opts[0])
                    calls = chain.calls
                    # Strike closest to the current price
                    idx = (calls['strike'] - price).abs().idxmin()
                    iv_raw = calls.loc[idx, 'impliedVolatility']
                    iv_display = f"{iv_raw:.2%}"
            except Exception:
                pass

        return {
            "Price": price,
            "Sector": sector,
            "Beta": beta,
            "Earnings": earnings,
            "IV": iv_display,
        }
    except Exception:
        return {"Price": 0, "Sector": "Error", "Beta": 0, "Earnings": "N/A", "IV": "N/A"}


def save_enriched_report(data_map, date_str, archive_dir=ARCHIVE_DIR):
    """Enrich every ticker in ``data_map`` and write a CSV report."""
    filename = f"enriched_weeklys_{date_str}.csv"
    filepath = os.path.join(archive_dir, filename)

    print(f"\nEnriching data for {len(data_map)} tickers (this may take a moment)...")

    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ["Ticker", "Name", "Price", "Sector", "Earnings", "Beta", "IV"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        count = 0
        total = len(data_map)

        for ticker, name in sorted(data_map.items()):
            count += 1
            if count % 10 == 0:
                print(f"Processing {count}/{total}...", end='\r')

            extra = get_iv_and_earnings(ticker)

            writer.writerow({
                "Ticker": ticker,
                "Name": name,
                "Price": extra["Price"],
                "Sector": extra["Sector"],
                "Earnings": extra["Earnings"],
                "Beta": extra["Beta"],
                "IV": extra["IV"],
            })

    print(f"\nDone! Enriched file saved to: {filepath}")
    return filepath


def main():
    ensure_archive_dir()

    raw_file = download_weeklys()
    if raw_file:
        date_str = os.path.basename(raw_file).replace('raw_weeklys_', '').replace('.csv', '')
        data = parse_csv_to_data(raw_file)
        save_enriched_report(data, date_str)


if __name__ == "__main__":
    main()
