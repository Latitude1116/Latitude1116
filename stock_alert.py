#!/usr/bin/env python3
"""
Stock Price Alert: Checks if top-10 market-cap stocks are below their 3-month low.
Sends an email notification for any that are.

Configuration via environment variables (or .env file):
  ALERT_EMAIL_TO   – recipient address  (required)
  ALERT_EMAIL_FROM – sender address     (required)
  SMTP_HOST        – SMTP server host   (default: smtp.gmail.com)
  SMTP_PORT        – SMTP server port   (default: 587)
  SMTP_USER        – SMTP login user    (default: ALERT_EMAIL_FROM)
  SMTP_PASS        – SMTP password / app-password (required)
"""

import os
import sys
import smtplib
import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import yfinance as yf

# ---------------------------------------------------------------------------
# Top-10 global companies by market capitalisation (as of early 2026)
# ---------------------------------------------------------------------------
TOP10 = [
    ("AAPL",  "Apple"),
    ("MSFT",  "Microsoft"),
    ("NVDA",  "NVIDIA"),
    ("GOOGL", "Alphabet (Google)"),
    ("AMZN",  "Amazon"),
    ("META",  "Meta Platforms"),
    ("TSM",   "TSMC"),
    ("AVGO",  "Broadcom"),
    ("TSLA",  "Tesla"),
    ("BRK-B", "Berkshire Hathaway"),
]


def load_env():
    """Load .env file if it exists (simple key=value parser)."""
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def get_price_info(ticker: str):
    """Return (current_price, three_month_low) for *ticker*."""
    tk = yf.Ticker(ticker)
    end   = datetime.date.today()
    start = end - datetime.timedelta(days=92)   # ~3 months

    hist = tk.history(start=start.isoformat(), end=end.isoformat(), interval="1d")
    if hist.empty:
        raise ValueError(f"No historical data for {ticker}")

    three_month_low  = float(hist["Low"].min())
    current_price    = float(hist["Close"].iloc[-1])
    latest_date      = hist.index[-1].date()
    return current_price, three_month_low, latest_date


def send_email(subject: str, body_html: str, body_text: str):
    to_addr   = os.environ["ALERT_EMAIL_TO"]
    from_addr = os.environ["ALERT_EMAIL_FROM"]
    host      = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port      = int(os.environ.get("SMTP_PORT", "587"))
    user      = os.environ.get("SMTP_USER", from_addr)
    password  = os.environ["SMTP_PASS"]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = from_addr
    msg["To"]      = to_addr
    msg.attach(MIMEText(body_text, "plain",  "utf-8"))
    msg.attach(MIMEText(body_html, "html",   "utf-8"))

    with smtplib.SMTP(host, port) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.login(user, password)
        smtp.sendmail(from_addr, to_addr, msg.as_string())

    print(f"Email sent to {to_addr}")


def main():
    load_env()

    email_configured = all(os.environ.get(v) for v in
                           ("ALERT_EMAIL_TO", "ALERT_EMAIL_FROM", "SMTP_PASS"))

    today = datetime.date.today()
    print(f"=== Stock Price Alert Check — {today} ===\n")

    alerts = []
    errors = []

    for ticker, name in TOP10:
        try:
            price, low3m, latest_date = get_price_info(ticker)
            below = price < low3m
            status = "*** BELOW 3-MONTH LOW ***" if below else "OK"
            print(f"{ticker:6s}  {name:<25s}  price={price:>10.2f}  3m_low={low3m:>10.2f}  {status}  (data: {latest_date})")
            if below:
                alerts.append({
                    "ticker":      ticker,
                    "name":        name,
                    "price":       price,
                    "low3m":       low3m,
                    "latest_date": latest_date,
                    "pct_below":   (low3m - price) / low3m * 100,
                })
        except Exception as exc:
            print(f"{ticker:6s}  ERROR: {exc}")
            errors.append((ticker, name, str(exc)))

    print()

    if not alerts:
        print("No stocks are currently below their 3-month low. No email sent.")
        return

    if not email_configured:
        print("NOTE: Email not configured. Fill in .env (see .env.example) to enable notifications.")
        return

    # Build email
    subject = f"[股價警報] {len(alerts)} 支股票低於三個月最低點 — {today}"

    rows_html = ""
    rows_text = ""
    for a in alerts:
        rows_html += (
            f"<tr>"
            f"<td><b>{a['ticker']}</b></td>"
            f"<td>{a['name']}</td>"
            f"<td style='text-align:right;color:red'>{a['price']:.2f}</td>"
            f"<td style='text-align:right'>{a['low3m']:.2f}</td>"
            f"<td style='text-align:right;color:red'>-{a['pct_below']:.2f}%</td>"
            f"<td>{a['latest_date']}</td>"
            f"</tr>\n"
        )
        rows_text += (
            f"  {a['ticker']} ({a['name']}): "
            f"現價 {a['price']:.2f}，三個月最低 {a['low3m']:.2f}，"
            f"低於最低點 {a['pct_below']:.2f}%\n"
        )

    body_html = f"""
<html><body>
<h2>股價警報 — {today}</h2>
<p>以下股票今日收盤價 <strong>低於近三個月最低點</strong>：</p>
<table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;font-family:monospace">
  <thead style="background:#f0f0f0">
    <tr>
      <th>代碼</th><th>公司</th><th>今日價</th><th>3月最低</th><th>差距</th><th>資料日期</th>
    </tr>
  </thead>
  <tbody>
{rows_html}  </tbody>
</table>
<p style="color:grey;font-size:0.85em">資料來源：Yahoo Finance（yfinance）</p>
</body></html>
"""

    body_text = f"股價警報 — {today}\n\n低於三個月最低點的股票：\n{rows_text}\n資料來源：Yahoo Finance\n"

    send_email(subject, body_html, body_text)


if __name__ == "__main__":
    main()
