import html
import io
import re
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from bs4 import BeautifulSoup

st.set_page_config(
    page_title="台股分點斷頭雷達 & 國安基金追蹤",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# -----------------------------------------------------------------------------
# Custom Dark Financial Terminal Styling
# -----------------------------------------------------------------------------
st.markdown(
    """
    <style>
      .block-container {
        padding-top: 3.4rem !important;
        padding-bottom: 2.5rem;
        max-width: 1200px;
      }
      .hero-box {
        background: linear-gradient(135deg, #111827 0%, #0f172a 100%);
        border: 1px solid #1e293b;
        border-radius: 16px;
        padding: 18px 22px;
        margin-bottom: 14px;
      }
      .hero-top {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 12px;
      }
      .stock-title {
        font-size: 1.45rem;
        font-weight: 700;
        color: #f8fafc;
        letter-spacing: -0.01em;
      }
      .stock-sub {
        font-size: 0.82rem;
        color: #94a3b8;
        margin-top: 3px;
      }
      .price-pill {
        text-align: right;
      }
      .price-val {
        font-size: 1.75rem;
        font-weight: 800;
        color: #38bdf8;
        font-variant-numeric: tabular-nums;
        line-height: 1.1;
      }
      .price-lbl {
        font-size: 0.75rem;
        color: #94a3b8;
      }
      .official-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 12px;
        margin-bottom: 18px;
      }
      .official-card {
        background: #111827;
        border: 1px solid #1f2937;
        border-radius: 14px;
        padding: 14px 16px;
      }
      .official-card.border-danger { border-color: #f43f5e; background: rgba(244, 63, 94, 0.08); }
      .official-card.border-warn   { border-color: #f59e0b; background: rgba(245, 158, 11, 0.08); }
      .official-card.border-safe   { border-color: #10b981; background: rgba(16, 185, 129, 0.07); }
      .o-label {
        font-size: 0.78rem;
        color: #94a3b8;
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 6px;
      }
      .o-val {
        font-size: 1.55rem;
        font-weight: 800;
        margin-top: 6px;
        font-variant-numeric: tabular-nums;
      }
      .o-sub {
        font-size: 0.78rem;
        color: #cbd5e1;
        margin-top: 4px;
        font-variant-numeric: tabular-nums;
      }
      .risk-card {
        background: #111827;
        border: 1px solid #1f2937;
        border-radius: 16px;
        padding: 16px 18px;
        height: 100%;
        box-sizing: border-box;
      }
      .risk-card-header {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        margin-bottom: 10px;
        border-bottom: 1px solid #1f2937;
        padding-bottom: 8px;
      }
      .risk-card-title {
        font-size: 1.02rem;
        font-weight: 700;
        color: #f1f5f9;
      }
      .risk-card-date {
        font-size: 0.74rem;
        color: #94a3b8;
      }
      .danger-count-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #0f172a;
        border: 1px solid #1e293b;
        border-radius: 10px;
        padding: 8px 12px;
        margin-bottom: 10px;
        font-size: 0.84rem;
      }
      .stage-box {
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 10px;
        border-left: 4px solid #334155;
      }
      .stage-danger { background: rgba(244, 63, 94, 0.12); border-left-color: #f43f5e; }
      .stage-warn   { background: rgba(245, 158, 11, 0.12); border-left-color: #f59e0b; }
      .stage-safe   { background: rgba(16, 185, 129, 0.10); border-left-color: #10b981; }
      .stage-label {
        font-size: 0.76rem;
        color: #cbd5e1;
        display: flex;
        justify-content: space-between;
        align-items: center;
      }
      .stage-main {
        font-size: 1.32rem;
        font-weight: 800;
        margin-top: 4px;
        font-variant-numeric: tabular-nums;
      }
      .broker-highlight {
        font-size: 1.02rem;
        font-weight: 700;
        color: #f8fafc;
        margin-top: 5px;
      }
      .stage-sub {
        font-size: 0.80rem;
        color: #94a3b8;
        margin-top: 4px;
        font-variant-numeric: tabular-nums;
      }
      .card-footer {
        font-size: 0.75rem;
        color: #94a3b8;
        padding-top: 4px;
        display: flex;
        justify-content: space-between;
        font-variant-numeric: tabular-nums;
      }
      .text-danger { color: #fb7185; }
      .text-warn   { color: #fbbf24; }
      .text-safe   { color: #34d399; }
      .text-sky    { color: #38bdf8; }
      .badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.7rem;
        font-weight: 600;
      }
      .badge-danger { background: rgba(244, 63, 94, 0.22); color: #fda4af; }
      .badge-warn   { background: rgba(245, 158, 11, 0.22); color: #fcd34d; }
      .badge-safe   { background: rgba(16, 185, 129, 0.20); color: #6ee7b7; }
    </style>
    """,
    unsafe_allow_html=True,
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}

PLOTLY_MOBILE_CONFIG = {
    "displayModeBar": False,
    "scrollZoom": False,
}


def _parse_float(val: object) -> Optional[float]:
    s = str(val or "").replace(",", "").replace("%", "").strip()
    if not s or s in ("--", "---", "----", "N/A"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _roc_to_date(roc_str: str) -> Optional[date]:
    parts = roc_str.strip().split("/")
    if len(parts) != 3:
        return None
    try:
        return date(int(parts[0]) + 1911, int(parts[1]), int(parts[2]))
    except ValueError:
        return None



def _decode_moneydj_bytes(raw: bytes) -> str:
    """Decode MoneyDJ/Fubon DJ HTML bytes cleanly (CP950/Big5 first, UTF-8 fallback, never Latin-1)."""
    for enc in ("cp950", "big5", "utf-8"):
        try:
            decoded = raw.decode(enc)
            if any(k in decoded for k in ("買超", "賣超", "券商", "買進", "賣出", "融資", "日期")):
                return decoded
        except UnicodeDecodeError:
            continue
    return raw.decode("cp950", errors="replace")


@st.cache_data(ttl=1800)
def load_all_tw_stocks() -> List[dict]:
    """Load real TWSE (上市) and TPEx (上櫃) stock codes and names."""
    catalog: List[dict] = []
    seen = set()

    try:
        resp = requests.get("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL", headers=HEADERS, timeout=10)
        resp.raise_for_status()
        for row in resp.json():
            code = str(row.get("Code", "")).strip()
            name = str(row.get("Name", "")).strip()
            price = _parse_float(row.get("ClosingPrice"))
            if code and name and code not in seen:
                seen.add(code)
                catalog.append({"code": code, "name": name, "market": "上市", "close": price})
    except Exception:
        pass

    try:
        resp = requests.get(
            "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes",
            headers=HEADERS,
            timeout=12,
        )
        resp.raise_for_status()
        for row in resp.json():
            code = str(row.get("SecuritiesCompanyCode", "")).strip()
            name = str(row.get("CompanyName", "")).strip()
            price = _parse_float(row.get("Close"))
            if code and name and code not in seen:
                seen.add(code)
                catalog.append({"code": code, "name": name, "market": "上櫃", "close": price})
    except Exception:
        pass

    return catalog


def resolve_stock_query(query: str, catalog: List[dict]) -> List[dict]:
    q = query.strip()
    if not q:
        return [c for c in catalog if c["code"] == "2330"] or catalog[:1]

    first_token = q.split()[0]
    exact_code = [c for c in catalog if c["code"].lower() == first_token.lower()]
    if exact_code:
        return exact_code

    exact_name = [c for c in catalog if c["name"].lower() == q.lower()]
    if exact_name:
        return exact_name

    partial = [c for c in catalog if q.lower() in c["code"].lower() or q.lower() in c["name"].lower()]
    if partial:
        return partial[:20]

    # If catalog failed to load but user typed a numeric stock code, allow direct lookup
    if re.match(r"^\d{4,6}[A-Za-z]?$", first_token):
        return [{"code": first_token, "name": "", "market": "上市", "close": None}]

    return []


@st.cache_data(ttl=120)
def fetch_yahoo_latest_price(stock_id: str, market: str) -> Tuple[Optional[float], Optional[str]]:
    """Fetch freshest real-time/latest closing price from Yahoo Finance Taiwan (.TW / .TWO)."""
    suffixes = [".TWO", ".TW"] if market == "上櫃" else [".TW", ".TWO"]
    for sfx in suffixes:
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{stock_id}{sfx}?interval=1d&range=5d"
            resp = requests.get(url, headers=HEADERS, timeout=8)
            if resp.status_code != 200:
                continue
            meta = resp.json()["chart"]["result"][0]["meta"]
            price = meta.get("regularMarketPrice") or meta.get("previousClose")
            ts = meta.get("regularMarketTime")
            if price and float(price) > 0:
                dt_str = (
                    (datetime.utcfromtimestamp(int(ts)) + timedelta(hours=8)).strftime("%Y/%m/%d")
                    if ts
                    else "最新"
                )
                return float(price), dt_str
        except Exception:
            continue
    return None, None


@st.cache_data(ttl=1800)
def fetch_official_daily_closes(stock_id: str, market: str, months: int = 9) -> pd.DataFrame:
    """Fetch recent ~9 months (~180+ trading days) of official daily closing prices and VWAP (成交均價)."""
    rows = []
    now = datetime.now()
    for m_offset in range(months):
        target = (now.replace(day=1) - timedelta(days=m_offset * 28)).replace(day=1)
        try:
            if market == "上市":
                url = (
                    f"https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY"
                    f"?date={target.strftime('%Y%m%d')}&stockNo={stock_id}&response=json"
                )
                resp = requests.get(url, headers=HEADERS, timeout=10).json()
                for r in resp.get("data", []):
                    dt = _roc_to_date(r[0])
                    vol = _parse_float(r[1])
                    val = _parse_float(r[2])
                    high_p = _parse_float(r[4])
                    low_p = _parse_float(r[5])
                    close_p = _parse_float(r[6])
                    if dt and close_p and close_p > 0:
                        vwap = (val / vol) if (vol and vol > 0 and val and val > 0) else close_p
                        lo = min(low_p or close_p, close_p) * 0.95
                        hi = max(high_p or close_p, close_p) * 1.05
                        if not (lo <= vwap <= hi):
                            vwap = close_p
                        rows.append({"日期": dt, "收盤價": close_p, "成交均價": round(vwap, 2)})
            else:
                url = (
                    f"https://www.tpex.org.tw/www/zh-tw/afterTrading/tradingStock"
                    f"?date={target.strftime('%Y/%m/%d')}&code={stock_id}&response=json"
                )
                resp = requests.get(url, headers=HEADERS, timeout=10).json()
                for table in resp.get("tables", []):
                    for r in table.get("data", []):
                        dt = _roc_to_date(r[0])
                        vol_k = _parse_float(r[1])
                        val_k = _parse_float(r[2])
                        high_p = _parse_float(r[4])
                        low_p = _parse_float(r[5])
                        close_p = _parse_float(r[6])
                        if dt and close_p and close_p > 0:
                            vwap = (val_k / vol_k) if (vol_k and vol_k > 0 and val_k and val_k > 0) else close_p
                            lo = min(low_p or close_p, close_p) * 0.95
                            hi = max(high_p or close_p, close_p) * 1.05
                            if not (lo <= vwap <= hi):
                                vwap = close_p
                            rows.append({"日期": dt, "收盤價": close_p, "成交均價": round(vwap, 2)})
        except Exception:
            continue

    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).drop_duplicates("日期").sort_values("日期").reset_index(drop=True)


@st.cache_data(ttl=120)
def fetch_taiex_latest() -> Tuple[Optional[float], Optional[float], Optional[str]]:
    """Fetch latest TAIEX (^TWII) index value, true 1-day change %, and date from Yahoo Finance."""
    try:
        url = "https://query1.finance.yahoo.com/v8/finance/chart/%5ETWII?interval=1d&range=5d"
        resp = requests.get(url, headers=HEADERS, timeout=8)
        if resp.status_code != 200:
            return None, None, None
        res0 = resp.json()["chart"]["result"][0]
        meta = res0.get("meta", {})
        closes_raw = res0.get("indicators", {}).get("quote", [{}])[0].get("close", [])
        closes = [float(c) for c in closes_raw if c is not None and float(c) > 0]

        price = meta.get("regularMarketPrice") or (closes[-1] if closes else None)
        if not price or float(price) <= 0:
            return None, None, None
        p_val = float(price)

        # True 1-day previous close: second-to-last daily close (not 5-day chartPreviousClose)
        if len(closes) >= 2:
            prev_val = closes[-2]
        else:
            prev_val = float(meta.get("previousClose") or p_val)

        chg_pct = ((p_val - prev_val) / prev_val * 100.0) if prev_val > 0 else 0.0
        ts = meta.get("regularMarketTime")
        dt_str = (
            (datetime.utcfromtimestamp(int(ts)) + timedelta(hours=8)).strftime("%Y/%m/%d")
            if ts
            else "最新"
        )
        return p_val, round(chg_pct, 2), dt_str
    except Exception:
        pass
    return None, None, None


@st.cache_data(ttl=1800)
def fetch_market_margin_maintenance() -> Optional[dict]:
    """Fetch latest Taiwan market-wide margin maintenance ratio (%) from KGI or PSCNet."""
    # Source 1: KGI public market overview
    kgi_url = (
        "https://www.kgi.com.tw/zh-tw/product-market/stock-market-overview/"
        "tw-stock-market/tw-stock-market-detail"
        "?a=B658010E71E243C4A1D6B5F7BE914BDC&b=5D48401A7CE148CD8ABAC965F9B5AFBF"
    )
    try:
        resp = requests.get(kgi_url, headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            text = soup.get_text(" ", strip=True)
            m_ratio = re.search(r"融資維持率\s*([\d.]+)\s*%", text)
            m_date = re.search(r"(\d{4}/\d{1,2}/\d{1,2})\s*融資維持率", text)
            m_chg = re.search(r"融資增減\s*([+\-]?[\d,]+\.\d+|[+\-]?[\d,]+)\s*億", text)
            if m_ratio:
                return {
                    "date": m_date.group(1) if m_date else "最新交易日",
                    "ratio_pct": float(m_ratio.group(1)),
                    "change_yi": m_chg.group(1) if m_chg else "--",
                    "source": "凱基證券",
                }
    except Exception:
        pass

    # Source 2: PSCNet (統一證券) credit trading table
    psc_url = "https://www.pscnet.com.tw/pscnetStock/menuMain.do?main_id=386032846c000000ccd145898ac293b6"
    try:
        resp = requests.get(psc_url, headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            for tr in soup.find_all("tr"):
                tds = [td.get_text(strip=True) for td in tr.find_all("td")]
                if len(tds) >= 6 and re.match(r"^\d{1,2}/\d{1,2}$", tds[0]):
                    r_val = _parse_float(tds[-1])
                    if r_val and 110 <= r_val <= 240:
                        return {
                            "date": tds[0],
                            "ratio_pct": r_val,
                            "change_yi": tds[2] if len(tds) > 2 else "--",
                            "source": "統一證券",
                        }
    except Exception:
        pass

    return None


def _parse_margin_table(html_text: str) -> List[dict]:
    soup = BeautifulSoup(html_text, "lxml")
    rows = []
    for tr in soup.find_all("tr"):
        tds = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(tds) >= 8:
            dt = _roc_to_date(tds[0])
            if dt is None:
                continue
            m_buy = _parse_float(tds[1])
            m_sell = _parse_float(tds[2])
            m_repay = _parse_float(tds[3])
            bal = _parse_float(tds[4])
            chg = _parse_float(tds[5])
            usage = _parse_float(tds[7])
            if bal is not None and chg is not None:
                rows.append(
                    {
                        "日期": dt,
                        "融資買進": int(m_buy or 0),
                        "融資賣出": int(m_sell or 0),
                        "現償": int(m_repay or 0),
                        "融資餘額": int(bal),
                        "融資增減": int(chg),
                        "使用率(%)": float(usage or 0.0),
                    }
                )
    return rows


@st.cache_data(ttl=900)
def fetch_margin_history(stock_id: str, trading_days: int = 120) -> pd.DataFrame:
    """Fetch up to ~120 trading days of real daily margin purchase/sell/balance from Fubon DJ."""
    end_dt = date.today()
    start_dt = end_dt - timedelta(days=int(trading_days * 1.55))
    c_str = f"{start_dt.year}-{start_dt.month}-{start_dt.day}"
    d_str = f"{end_dt.year}-{end_dt.month}-{end_dt.day}"

    candidate_urls = [
        f"https://fubon-ebrokerdj.fbs.com.tw/z/zc/zcn/zcn.djhtm?a={stock_id}&c={c_str}&d={d_str}",
        f"https://fubon-ebrokerdj.fbs.com.tw/z/zc/zcn/zcn.djhtm?a={stock_id}&e={c_str}&f={d_str}",
        f"https://fubon-ebrokerdj.fbs.com.tw/z/zc/zcn/zcn.djhtm?a={stock_id}&b=3",
    ]

    best_rows: List[dict] = []
    for url in candidate_urls:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                continue
            parsed = _parse_margin_table(_decode_moneydj_bytes(resp.content))
            if len(parsed) > len(best_rows):
                best_rows = parsed
            if len(best_rows) >= 60:
                break
        except Exception:
            continue

    if not best_rows:
        return pd.DataFrame()
    df = pd.DataFrame(best_rows).drop_duplicates("日期").sort_values("日期").reset_index(drop=True)
    return df.tail(trading_days).reset_index(drop=True)


def compute_stock_margin_maintenance(
    margin_df: pd.DataFrame,
    price_df: pd.DataFrame,
    current_price: float,
    margin_ratio_pct: float,
    maint_threshold_pct: float,
    exit_mode: str = "pro_rata",
) -> Optional[dict]:
    """
    High-accuracy stock margin maintenance & true margin-lot call wall model:
    - Uses official daily VWAP (成交金額 / 成交股數) instead of bare closing price.
    - Tracks remaining open margin lots via FIFO cohort accounting reconciled daily
      against the official margin balance (融資餘額), completely excluding cash/foreign/institutional flows.
    """
    if margin_df.empty or current_price <= 0:
        return None

    df = margin_df.copy()
    if not price_df.empty:
        merge_cols = [c for c in ("日期", "收盤價", "成交均價") if c in price_df.columns]
        df = pd.merge(df, price_df[merge_cols], on="日期", how="left")
        df["收盤價"] = df["收盤價"].ffill().bfill().fillna(current_price)
        if "成交均價" in df.columns:
            df["成交均價"] = df["成交均價"].ffill().bfill().fillna(df["收盤價"])
        else:
            df["成交均價"] = df["收盤價"]
    else:
        df["收盤價"] = current_price
        df["成交均價"] = current_price

    ratio = margin_ratio_pct / 100.0
    threshold = maint_threshold_pct / 100.0

    # FIFO cohort tracking: list of [remaining_lots, unit_cost, entry_date]
    init_bal = float(df["融資餘額"].iloc[0])
    init_cost = float(df["成交均價"].iloc[0])
    cohorts: List[List[object]] = [[init_bal, init_cost, df["日期"].iloc[0]]] if init_bal > 0 else []

    maint_series = []
    for _, row in df.iterrows():
        vwap = float(row["成交均價"])
        close_p = float(row["收盤價"])
        m_buy = float(row["融資買進"])
        m_out = float(row["融資賣出"] + row["現償"])
        end_bal = float(row["融資餘額"])
        dt = row["日期"]

        # Deduct margin sell + cash repayment according to selected exit assumption
        if m_out > 1e-6 and cohorts:
            if exit_mode == "pro_rata":
                cur_tot = sum(float(c[0]) for c in cohorts)
                if cur_tot <= m_out + 1e-6:
                    cohorts = []
                else:
                    keep_ratio = (cur_tot - m_out) / cur_tot
                    for c in cohorts:
                        c[0] = float(c[0]) * keep_ratio
            elif exit_mode == "high_cost_first":
                cohorts.sort(key=lambda c: float(c[1]), reverse=True)
                rem_out = m_out
                while rem_out > 1e-6 and cohorts:
                    if float(cohorts[0][0]) <= rem_out + 1e-6:
                        rem_out -= float(cohorts[0][0])
                        cohorts.pop(0)
                    else:
                        cohorts[0][0] = float(cohorts[0][0]) - rem_out
                        rem_out = 0.0
            else:  # fifo
                rem_out = m_out
                while rem_out > 1e-6 and cohorts:
                    if float(cohorts[0][0]) <= rem_out + 1e-6:
                        rem_out -= float(cohorts[0][0])
                        cohorts.pop(0)
                    else:
                        cohorts[0][0] = float(cohorts[0][0]) - rem_out
                        rem_out = 0.0

        # Append today's real margin buy cohort at official daily VWAP
        if m_buy > 0:
            cohorts.append([m_buy, vwap, dt])

        # Reconcile total cohort lots to exact official end-of-day margin balance
        cur_sum = sum(float(c[0]) for c in cohorts)
        if end_bal > 0 and cur_sum > 0:
            scale = end_bal / cur_sum
            for c in cohorts:
                c[0] = float(c[0]) * scale
        elif end_bal <= 0:
            cohorts = []

        # Compute weighted average cost across all remaining real margin cohorts
        tot_lots = sum(float(c[0]) for c in cohorts)
        if tot_lots > 0:
            avg_cost = sum(float(c[0]) * float(c[1]) for c in cohorts) / tot_lots
        else:
            avg_cost = vwap

        day_maint = (close_p / (avg_cost * ratio)) * 100.0 if (avg_cost > 0 and ratio > 0) else 0.0
        maint_series.append(round(day_maint, 1))

    df["推估融資維持率(%)"] = maint_series
    latest_row = df.iloc[-1]
    latest_bal = int(latest_row["融資餘額"])
    latest_usage = float(latest_row["使用率(%)"])

    tot_lots = sum(float(c[0]) for c in cohorts)
    avg_cost = (
        sum(float(c[0]) * float(c[1]) for c in cohorts) / tot_lots
        if tot_lots > 0
        else float(latest_row["成交均價"])
    )
    latest_maint = (current_price / (avg_cost * ratio)) * 100.0 if (avg_cost > 0 and ratio > 0) else 0.0
    call_price = avg_cost * ratio * threshold
    drop_to_call_pct = ((call_price - current_price) / current_price) * 100.0

    # Build true remaining margin-lot call price distribution (pure margin, zero cash/foreign noise)
    cohort_rows = []
    for c_lots, c_cost, c_dt in cohorts:
        lots_f = float(c_lots)
        cost_f = float(c_cost)
        if lots_f < 0.5:
            continue
        c_call = cost_f * ratio * threshold
        c_maint = (current_price / (cost_f * ratio)) * 100.0 if (cost_f > 0 and ratio > 0) else 0.0
        cohort_rows.append(
            {
                "進場日": c_dt,
                "剩餘融資(張)": lots_f,
                "買進均價(VWAP)": round(cost_f, 2),
                "斷頭價位(元)": round(c_call, 2),
                "推估維持率(%)": round(c_maint, 1),
            }
        )

    cohort_df = pd.DataFrame(cohort_rows)
    underwater_lots = 0
    underwater_pct = 0.0
    first_call_price = call_price
    first_drop_pct = drop_to_call_pct
    peak_label = f"{call_price:,.1f} 元"
    peak_drop_pct = drop_to_call_pct
    peak_lots = latest_bal
    true_wall_df = pd.DataFrame()

    if not cohort_df.empty:
        uw_mask = cohort_df["推估維持率(%)"] < maint_threshold_pct
        underwater_lots = int(round(cohort_df.loc[uw_mask, "剩餘融資(張)"].sum()))
        underwater_pct = round((underwater_lots / max(1.0, cohort_df["剩餘融資(張)"].sum())) * 100.0, 1)

        first_call_price = float(cohort_df["斷頭價位(元)"].max())
        first_drop_pct = ((first_call_price - current_price) / current_price) * 100.0

        min_c = float(cohort_df["斷頭價位(元)"].min())
        max_c = float(cohort_df["斷頭價位(元)"].max())
        if max_c - min_c < 0.5:
            peak_lots = int(round(cohort_df["剩餘融資(張)"].sum()))
            peak_label = f"{min_c:,.1f} 元"
            peak_drop_pct = ((min_c - current_price) / current_price) * 100.0
            lvl = "已破斷頭線" if peak_drop_pct >= 0 else ("高危警戒" if peak_drop_pct > -8 else "安全緩衝")
            true_wall_df = pd.DataFrame(
                [{"價位區間": peak_label, "中心價": min_c, "剩餘融資張數": peak_lots, "風險等級": lvl}]
            )
        else:
            bins = pd.cut(cohort_df["斷頭價位(元)"], bins=6)
            grouped = cohort_df.groupby(bins, observed=False)["剩餘融資(張)"].sum().reset_index()
            peak_idx = grouped["剩餘融資(張)"].idxmax()
            peak_iv = grouped.loc[peak_idx, "斷頭價位(元)"]
            peak_lots = int(round(grouped.loc[peak_idx, "剩餘融資(張)"]))
            peak_label = f"{peak_iv.left:,.0f}~{peak_iv.right:,.0f} 元"
            peak_drop_pct = ((float(peak_iv.right) - current_price) / current_price) * 100.0

            w_rows = []
            for _, gr in grouped.iterrows():
                iv = gr["斷頭價位(元)"]
                lots_i = int(round(gr["剩餘融資(張)"]))
                if lots_i <= 0:
                    continue
                mid = (iv.left + iv.right) / 2.0
                dp = ((float(iv.right) - current_price) / current_price) * 100.0
                if dp >= 0:
                    lvl = "已破斷頭線"
                    tag = f"{iv.left:,.0f}~{iv.right:,.0f} 元 (已破線)"
                elif dp > -8:
                    lvl = "高危警戒"
                    tag = f"{iv.left:,.0f}~{iv.right:,.0f} 元 (再跌 {abs(dp):.1f}%)"
                else:
                    lvl = "安全緩衝"
                    tag = f"{iv.left:,.0f}~{iv.right:,.0f} 元 (再跌 {abs(dp):.1f}%)"
                w_rows.append({"價位區間": tag, "中心價": mid, "剩餘融資張數": lots_i, "風險等級": lvl})
            if w_rows:
                true_wall_df = pd.DataFrame(w_rows).sort_values(by="中心價", ascending=True).reset_index(drop=True)

    return {
        "latest_date": latest_row["日期"],
        "margin_balance": latest_bal,
        "margin_usage_pct": latest_usage,
        "est_avg_cost": round(avg_cost, 2),
        "est_maint_pct": round(latest_maint, 1),
        "est_call_price": round(call_price, 2),
        "drop_to_call_pct": round(drop_to_call_pct, 1),
        "underwater_lots": underwater_lots,
        "underwater_pct": underwater_pct,
        "first_call_price": round(first_call_price, 2),
        "first_drop_pct": round(first_drop_pct, 1),
        "peak_label": peak_label,
        "peak_drop_pct": round(peak_drop_pct, 1),
        "peak_lots": peak_lots,
        "true_wall_df": true_wall_df,
        "history_df": df,
    }


def detect_turning_points(margin_df: pd.DataFrame) -> dict:
    today = date.today()
    info = {
        "min_bal_date": today - timedelta(days=30),
        "max_spike_date": today - timedelta(days=20),
        "latest_date": today,
    }
    if margin_df.empty:
        return info

    recent_df = margin_df.tail(40).reset_index(drop=True)
    latest_dt = recent_df["日期"].iloc[-1]
    info["latest_date"] = latest_dt

    min_idx = recent_df["融資餘額"].idxmin()
    min_bal_dt = recent_df.loc[min_idx, "日期"]
    if (latest_dt - min_bal_dt).days < 7:
        min_bal_dt = latest_dt - timedelta(days=14)
    info["min_bal_date"] = min_bal_dt

    earlier_df = recent_df.iloc[:-3] if len(recent_df) > 6 else recent_df
    pos_df = earlier_df[earlier_df["融資增減"] > 0]
    if not pos_df.empty:
        spike_idx = pos_df["融資增減"].idxmax()
        spike_dt = earlier_df.loc[spike_idx, "日期"]
    else:
        spike_dt = latest_dt - timedelta(days=28)

    if (latest_dt - spike_dt).days < 10:
        spike_dt = latest_dt - timedelta(days=20)
    info["max_spike_date"] = spike_dt

    return info


def _parse_fubon_dj_page(html_text: str) -> Tuple[List[dict], Optional[float]]:
    soup = BeautifulSoup(html_text, "lxml")
    page_text = soup.get_text(" ", strip=True)

    avg_cost: Optional[float] = None
    m = re.search(r"平均買超成本\s*([\d,]+\.\d+|[\d,]+)", page_text)
    if m:
        parsed = _parse_float(m.group(1))
        if parsed and parsed > 0:
            avg_cost = parsed

    rows: List[dict] = []
    for tr in soup.find_all("tr"):
        tds = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(tds) >= 5:
            broker = tds[0]
            if not broker or broker in ("買超券商", "合計", "總計"):
                continue
            try:
                buy_lots = int(tds[1].replace(",", ""))
                sell_lots = int(tds[2].replace(",", ""))
                net_lots = int(tds[3].replace(",", ""))
                if net_lots > 0:
                    rows.append(
                        {
                            "分點名稱": broker,
                            "買進張數": buy_lots,
                            "賣出張數": sell_lots,
                        }
                    )
            except ValueError:
                continue

    return rows, avg_cost


def _window_price_reference(
    price_df: pd.DataFrame, w_start: date, w_end: date, fallback_price: float
) -> Tuple[float, float, float]:
    if not price_df.empty:
        sub = price_df[(price_df["日期"] >= w_start) & (price_df["日期"] <= w_end)]
        if not sub.empty:
            return float(sub["收盤價"].mean()), float(sub["收盤價"].min()), float(sub["收盤價"].max())
    return fallback_price, fallback_price * 0.75, fallback_price * 1.25


@st.cache_data(ttl=600)
def fetch_fubon_dj_range_weighted(
    stock_id: str,
    start_dt: date,
    end_dt: date,
    fallback_price: float,
    price_df: pd.DataFrame,
    chunks: int = 4,
) -> Tuple[pd.DataFrame, str]:
    if start_dt > end_dt:
        start_dt = end_dt - timedelta(days=20)

    total_days = max(1, (end_dt - start_dt).days + 1)
    actual_chunks = min(chunks, total_days)
    step = total_days / actual_chunks

    agg: Dict[str, dict] = {}
    for i in range(actual_chunks):
        w_start = start_dt + timedelta(days=int(round(i * step)))
        w_end = end_dt if i == actual_chunks - 1 else start_dt + timedelta(days=int(round((i + 1) * step)) - 1)
        if w_start > w_end:
            w_end = w_start

        e_str = f"{w_start.year}-{w_start.month}-{w_start.day}"
        f_str = f"{w_end.year}-{w_end.month}-{w_end.day}"
        url = f"https://fubon-ebrokerdj.fbs.com.tw/z/zc/zco/zco.djhtm?a={stock_id}&e={e_str}&f={f_str}"

        avg_ref, min_ref, max_ref = _window_price_reference(price_df, w_start, w_end, fallback_price)

        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
            if resp.status_code == 200:
                win_rows, parsed_cost = _parse_fubon_dj_page(_decode_moneydj_bytes(resp.content))
                if parsed_cost is not None and (min_ref * 0.85 <= parsed_cost <= max_ref * 1.15):
                    win_cost = parsed_cost
                else:
                    win_cost = avg_ref

                for r in win_rows:
                    name = r["分點名稱"]
                    if name not in agg:
                        agg[name] = {"buy": 0, "sell": 0, "value": 0.0}
                    agg[name]["buy"] += r["買進張數"]
                    agg[name]["sell"] += r["賣出張數"]
                    agg[name]["value"] += r["買進張數"] * win_cost
        except Exception:
            pass

    if agg:
        result_rows = []
        for name, v in agg.items():
            if v["buy"] - v["sell"] > 0 and v["buy"] > 0:
                result_rows.append(
                    {
                        "分點名稱": name,
                        "買進張數": v["buy"],
                        "賣出張數": v["sell"],
                        "買進均價": round(v["value"] / v["buy"], 2),
                    }
                )
        if result_rows:
            df = pd.DataFrame(result_rows).sort_values(by="買進張數", ascending=False).head(30)
            return df.reset_index(drop=True), f"{start_dt.strftime('%m/%d')} ~ {end_dt.strftime('%m/%d')}"

    # Try static single-page URL format as last real-data attempt
    for fallback_url in (
        f"https://fubon-ebrokerdj.fbs.com.tw/z/zc/zco/zco_{stock_id}.djhtm",
        f"https://fubon-ebrokerdj.fbs.com.tw/z/zc/zco/zco.djhtm?a={stock_id}&e=",
    ):
        try:
            resp = requests.get(fallback_url, headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                continue
            day_rows, parsed_cost = _parse_fubon_dj_page(_decode_moneydj_bytes(resp.content))
            if day_rows:
                day_cost = (
                    parsed_cost
                    if (parsed_cost and fallback_price * 0.85 <= parsed_cost <= fallback_price * 1.15)
                    else fallback_price
                )
                df = pd.DataFrame(
                    [
                        {
                            "分點名稱": r["分點名稱"],
                            "買進張數": r["買進張數"],
                            "賣出張數": r["賣出張數"],
                            "買進均價": round(day_cost, 2),
                        }
                        for r in day_rows
                    ]
                )
                return df, "單日彙總"
        except Exception:
            continue

    raise RuntimeError("無法取得真實分點資料（富邦公開網頁目前無回應或受雲端機房 IP 限制）")


def calculate_margin_metrics(
    df: pd.DataFrame, current_price: float, margin_ratio_pct: float, maint_threshold_pct: float
) -> Tuple[pd.DataFrame, dict]:
    if df.empty or current_price <= 0:
        return pd.DataFrame(), {}

    out = df.copy()
    ratio = margin_ratio_pct / 100.0
    threshold = maint_threshold_pct / 100.0

    out["淨買超(張)"] = (out["買進張數"] - out["賣出張數"]).clip(lower=0)
    out = out[out["淨買超(張)"] > 0].copy()
    if out.empty:
        return out, {}

    out["斷頭價位(元)"] = (out["買進均價"] * ratio * threshold).round(2)
    denom = out["買進均價"] * ratio
    out["目前維持率(%)"] = ((current_price / denom.replace(0, pd.NA)) * 100).round(1)
    out["距斷頭跌幅(%)"] = (((out["斷頭價位(元)"] - current_price) / current_price) * 100).round(1)

    def classify(m: float) -> str:
        if pd.isna(m):
            return "未知"
        if m < maint_threshold_pct:
            return "🔴 已破斷頭線"
        if m < maint_threshold_pct + 15:
            return "🟠 高風險警戒"
        return "🟢 安全"

    out["風險狀態"] = out["目前維持率(%)"].apply(classify)
    out = out.sort_values(by="斷頭價位(元)", ascending=False).reset_index(drop=True)

    first_row = out.iloc[0]
    first_price = float(first_row["斷頭價位(元)"])
    first_drop_pct = ((first_price - current_price) / current_price) * 100.0

    min_call = float(out["斷頭價位(元)"].min())
    max_call = float(out["斷頭價位(元)"].max())
    if max_call - min_call < 0.5:
        peak_label = f"{min_call:,.1f} 元"
        peak_trigger_price = min_call
        peak_lots = int(out["淨買超(張)"].sum())
        wall_rows = [
            {
                "價位區間": peak_label,
                "中心價": min_call,
                "潛在斷頭張數": peak_lots,
                "風險等級": "已觸發斷頭" if current_price <= min_call else ("高危警戒" if first_drop_pct > -8 else "安全緩衝"),
            }
        ]
    else:
        bins = pd.cut(out["斷頭價位(元)"], bins=5)
        grouped_wall = out.groupby(bins, observed=False)["淨買超(張)"].sum().reset_index()
        peak_idx = grouped_wall["淨買超(張)"].idxmax()
        peak_iv = grouped_wall.loc[peak_idx, "斷頭價位(元)"]
        peak_lots = int(grouped_wall.loc[peak_idx, "淨買超(張)"])
        peak_trigger_price = float(peak_iv.right)
        peak_label = f"{peak_iv.left:,.0f}~{peak_iv.right:,.0f} 元"

        wall_rows = []
        for _, row in grouped_wall.iterrows():
            iv = row["斷頭價位(元)"]
            lots = int(row["淨買超(張)"])
            if lots <= 0:
                continue
            mid = (iv.left + iv.right) / 2.0
            drop_p = ((iv.right - current_price) / current_price) * 100.0
            if drop_p >= 0:
                lvl = "已觸發斷頭"
                tag = f"{iv.left:,.0f}~{iv.right:,.0f} 元 (已破線)"
            elif drop_p > -8:
                lvl = "高危警戒"
                tag = f"{iv.left:,.0f}~{iv.right:,.0f} 元 (再跌 {abs(drop_p):.1f}%)"
            else:
                lvl = "安全緩衝"
                tag = f"{iv.left:,.0f}~{iv.right:,.0f} 元 (再跌 {abs(drop_p):.1f}%)"
            wall_rows.append(
                {
                    "價位區間": tag,
                    "中心價": mid,
                    "潛在斷頭張數": lots,
                    "風險等級": lvl,
                }
            )

    wall_df = pd.DataFrame(wall_rows).sort_values(by="中心價", ascending=True) if wall_rows else pd.DataFrame()
    peak_drop_pct = ((peak_trigger_price - current_price) / current_price) * 100.0
    total_lots = int(out["淨買超(張)"].sum())
    danger_mask = out["目前維持率(%)"] < maint_threshold_pct
    danger_count = int(danger_mask.sum())
    danger_lots = int(out.loc[danger_mask, "淨買超(張)"].sum())
    total_brokers = int(len(out))
    weighted_call = float((out["斷頭價位(元)"] * out["淨買超(張)"]).sum() / total_lots) if total_lots else 0.0
    weighted_buy = float((out["買進均價"] * out["淨買超(張)"]).sum() / total_lots) if total_lots else 0.0

    summary = {
        "danger_count": danger_count,
        "danger_lots": danger_lots,
        "total_brokers": total_brokers,
        "first_broker": str(first_row["分點名稱"]),
        "first_price": first_price,
        "first_drop_pct": first_drop_pct,
        "peak_label": peak_label,
        "peak_trigger_price": peak_trigger_price,
        "peak_drop_pct": peak_drop_pct,
        "peak_lots": peak_lots,
        "weighted_call": weighted_call,
        "weighted_buy": weighted_buy,
        "wall_df": wall_df,
    }
    return out, summary


def _stage_theme(drop_pct: float) -> Tuple[str, str, str, str]:
    if drop_pct >= 0:
        return "stage-danger", "text-danger", "badge-danger", "🔴 已破斷頭線"
    if drop_pct > -8.0:
        return "stage-warn", "text-warn", "badge-warn", "🟠 高危警戒"
    return "stage-safe", "text-safe", "badge-safe", "🟢 緩衝充足"


def render_risk_card(label: str, rng_str: str, summary: dict) -> str:
    safe_label = html.escape(label)
    safe_rng = html.escape(rng_str)
    if not summary:
        return f"""
        <div class="risk-card">
          <div class="risk-card-header">
            <span class="risk-card-title">{safe_label}</span>
            <span class="risk-card-date">{safe_rng}</span>
          </div>
          <div style="color:#94a3b8;font-size:0.85rem;padding:18px 0;">查無淨買超分點資料</div>
        </div>
        """

    d_cnt = summary["danger_count"]
    t_cnt = summary["total_brokers"]
    d_lots = summary["danger_lots"]
    d_color = "#fb7185" if d_cnt > 0 else "#34d399"
    d_status_txt = f"{d_cnt} / {t_cnt} 家（{d_lots:,} 張）" if d_cnt > 0 else f"0 / {t_cnt} 家（尚未斷頭）"

    f_drop = summary["first_drop_pct"]
    f_box, f_txt, f_bcls, f_btxt = _stage_theme(f_drop)
    f_headline = f"已跌破 {f_drop:.1f}%" if f_drop >= 0 else f"再跌 {abs(f_drop):.1f}% 開始斷頭"
    f_broker = html.escape(summary["first_broker"])

    p_drop = summary["peak_drop_pct"]
    p_box, p_txt, p_bcls, p_btxt = _stage_theme(p_drop)
    p_headline = f"已引爆（破線 {p_drop:.1f}%）" if p_drop >= 0 else f"再跌 {abs(p_drop):.1f}% 爆發斷頭潮"
    p_label = html.escape(summary["peak_label"])

    return f"""
    <div class="risk-card">
      <div class="risk-card-header">
        <span class="risk-card-title">{safe_label}</span>
        <span class="risk-card-date">{safe_rng}</span>
      </div>

      <div class="danger-count-bar">
        <span style="color:#94a3b8;">目前斷頭家數</span>
        <span style="font-weight:700;color:{d_color};font-variant-numeric:tabular-nums;">{d_status_txt}</span>
      </div>

      <div class="stage-box {f_box}">
        <div class="stage-label">
          <span>① 第一道防線（首波斷頭）</span>
          <span class="badge {f_bcls}">{f_btxt}</span>
        </div>
        <div class="stage-main {f_txt}">{f_headline}</div>
        <div class="broker-highlight">首波分點：{f_broker}</div>
        <div class="stage-sub">觸發斷頭價：<strong>{summary['first_price']:,.1f} 元</strong></div>
      </div>

      <div class="stage-box {p_box}">
        <div class="stage-label">
          <span>② 最大斷頭潮（主力重災區）</span>
          <span class="badge {p_bcls}">{p_btxt}</span>
        </div>
        <div class="stage-main {p_txt}">{p_headline}</div>
        <div class="stage-sub">壓力帶 <strong>{p_label}</strong> · 約 <strong>{summary['peak_lots']:,} 張</strong></div>
      </div>

      <div class="card-footer">
        <span>加權成本：{summary['weighted_buy']:,.1f} 元</span>
        <span>均斷頭價：{summary['weighted_call']:,.1f} 元</span>
      </div>
    </div>
    """



def _fetch_twse_rwd_latest_margin_and_price() -> Optional[dict]:
    """
    Fetch freshest trading day TWSE listed margin balances + closing prices from
    www.twse.com.tw/rwd, AND compute exact market-wide margin maintenance ratio directly
    from official TWSE total margin loan amount vs. total margin collateral market value.
    """
    today = date.today()
    for offset in range(7):
        d = today - timedelta(days=offset)
        if d.weekday() >= 5:
            continue
        ymd = d.strftime("%Y%m%d")
        try:
            m_url = f"https://www.twse.com.tw/rwd/zh/marginTrading/MI_MARGN?date={ymd}&selectType=ALL&response=json"
            m_json = requests.get(m_url, headers=HEADERS, timeout=12).json()
            if m_json.get("stat") != "OK":
                continue

            # Extract official total margin loan amount (in NTD thousands) from summary table
            total_margin_loan_k: Optional[float] = None
            stock_table = None
            for tb in m_json.get("tables", []):
                data_rows = tb.get("data", [])
                if len(data_rows) > 100:
                    stock_table = tb
                else:
                    for srow in data_rows:
                        if srow and "融資金額" in str(srow[0]):
                            # Columns: 項目, 買進, 賣出, 現金(券)償還, 前日餘額, 今日餘額
                            val = _parse_float(srow[5]) if len(srow) > 5 else None
                            if val and val > 0:
                                total_margin_loan_k = val
            if not stock_table:
                continue

            p_url = f"https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date={ymd}&type=ALLBUT0999&response=json"
            p_json = requests.get(p_url, headers=HEADERS, timeout=12).json()
            price_map: Dict[str, dict] = {}
            taiex_official: Optional[dict] = None
            for tb in p_json.get("tables", []):
                fields = tb.get("fields", [])
                data_r = tb.get("data", [])
                # Extract official TAIEX closing index & exact 1-day change %
                if taiex_official is None and any("指數" in f for f in fields):
                    for idx_row in data_r:
                        if idx_row and "發行量加權股價指數" in str(idx_row[0]):
                            idx_close = _parse_float(idx_row[1]) if len(idx_row) > 1 else None
                            idx_sign = str(idx_row[2]) if len(idx_row) > 2 else ""
                            idx_pct = _parse_float(idx_row[4]) if len(idx_row) > 4 else None
                            if idx_close and idx_close > 0:
                                pct_val = abs(idx_pct or 0.0)
                                if "-" in idx_sign:
                                    pct_val = -pct_val
                                taiex_official = {
                                    "close": idx_close,
                                    "chg_pct": round(pct_val, 2),
                                    "date_str": d.strftime("%Y/%m/%d"),
                                }
                            break
                if len(data_r) > 100 and any("證券代號" in f for f in fields):
                    for row in tb["data"]:
                        code = str(row[0]).strip()
                        close_p = _parse_float(row[8])
                        sign_html = str(row[9])
                        diff_v = _parse_float(row[10]) or 0.0
                        if "-" in sign_html:
                            diff_v = -abs(diff_v)
                        if code and close_p and close_p > 0:
                            prev_p = close_p - diff_v
                            chg_pct = (diff_v / prev_p * 100.0) if prev_p > 0 else 0.0
                            price_map[code] = {"close": close_p, "chg_pct": round(chg_pct, 2)}
                    break

            total_cnt = 0
            total_net_chg = 0
            total_collateral_value_ntd = 0.0
            rows = []
            for row in stock_table["data"]:
                if len(row) < 7:
                    continue
                code = str(row[0]).strip()
                name = str(row[1]).strip()
                m_sell = _parse_float(row[3]) or 0.0
                prev_bal = _parse_float(row[5]) or 0.0
                today_bal = _parse_float(row[6]) or 0.0
                if prev_bal <= 0 and today_bal <= 0:
                    continue
                total_cnt += 1
                net_chg = int(round(today_bal - prev_bal))
                total_net_chg += net_chg
                p_info = price_map.get(code)
                if not p_info:
                    continue

                if today_bal > 0:
                    total_collateral_value_ntd += today_bal * 1000.0 * p_info["close"]

                drop_ratio = (net_chg / prev_bal * 100.0) if prev_bal > 0 else 0.0
                if p_info["chg_pct"] <= -2.0 and (drop_ratio <= -5.0 or net_chg <= -500) and prev_bal >= 100:
                    rows.append(
                        {
                            "市場": "上市",
                            "股號": code,
                            "名稱": name,
                            "收盤價": p_info["close"],
                            "漲跌幅(%)": p_info["chg_pct"],
                            "融資淨減(張)": net_chg,
                            "融資減幅(%)": round(drop_ratio, 2),
                            "融資賣出(張)": int(m_sell),
                            "融資餘額(張)": int(today_bal),
                        }
                    )

            calc_maint_pct: Optional[float] = None
            if total_margin_loan_k and total_margin_loan_k > 0 and total_collateral_value_ntd > 0:
                calc_maint_pct = round((total_collateral_value_ntd / (total_margin_loan_k * 1000.0)) * 100.0, 2)

            return {
                "date_str": d.strftime("%Y/%m/%d"),
                "total": total_cnt,
                "net_chg": total_net_chg,
                "calc_maint_pct": calc_maint_pct,
                "loan_yi": round(total_margin_loan_k / 100000.0, 2) if total_margin_loan_k else None,
                "taiex_official": taiex_official,
                "rows": rows,
            }
        except Exception:
            continue
    return None


def _extract_tpex_margin_fields(r: dict) -> Tuple[str, str, float, float, float]:
    """Robustly extract (code, name, prev_bal, today_bal, m_sell) from TPEx margin JSON row."""
    keys = list(r.keys())
    vals = list(r.values())

    def find_by_keywords(include_any: Tuple[str, ...], exclude_any: Tuple[str, ...] = ()) -> Optional[str]:
        for k in keys:
            kl = k.lower().strip()
            if any(ex in kl for ex in exclude_any):
                continue
            if any(inc in kl for inc in include_any):
                return k
        return None

    k_code = find_by_keywords(("securitiescompanycode", "code", "代號"))
    k_name = find_by_keywords(("companyname", "name", "名稱"))
    k_prev = find_by_keywords(("prev", "yesterday", "前資"), ("short", "券"))
    k_sell = find_by_keywords(("marginsell", "purchasesell", "資賣"), ("short", "券"))
    k_today = find_by_keywords(("marginbalance", "todaybalance", "資餘額", "融資餘額"), ("prev", "yesterday", "short", "券", "limit", "限額", "ratio", "率"))

    code = str(r.get(k_code, "")).strip() if k_code else (str(vals[1]).strip() if len(vals) > 1 else "")
    name = str(r.get(k_name, "")).strip() if k_name else (str(vals[2]).strip() if len(vals) > 2 else "")

    prev_bal = _parse_float(r.get(k_prev)) if k_prev else (_parse_float(vals[3]) if len(vals) > 3 else None)
    m_sell = _parse_float(r.get(k_sell)) if k_sell else (_parse_float(vals[5]) if len(vals) > 5 else None)
    today_bal = _parse_float(r.get(k_today)) if k_today else (_parse_float(vals[7]) if len(vals) > 7 else None)

    return code, name, (prev_bal or 0.0), (today_bal or 0.0), (m_sell or 0.0)


def _fetch_tpex_latest_margin_and_price() -> Optional[dict]:
    """Fetch latest TPEx OTC margin balances + daily closing quotes."""
    try:
        m_resp = requests.get(
            "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_margin_balance", headers=HEADERS, timeout=12
        )
        p_resp = requests.get(
            "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes", headers=HEADERS, timeout=12
        )
        m_resp.raise_for_status()
        p_resp.raise_for_status()

        price_map: Dict[str, dict] = {}
        date_str = "最新"
        for r in p_resp.json():
            c = str(r.get("SecuritiesCompanyCode", "")).strip()
            close_p = _parse_float(r.get("Close"))
            chg = _parse_float(r.get("Change"))
            raw_d = str(r.get("Date", "")).strip()
            if len(raw_d) == 7 and raw_d.isdigit() and date_str == "最新":
                date_str = f"{int(raw_d[:3]) + 1911}/{raw_d[3:5]}/{raw_d[5:7]}"
            if c and close_p and close_p > 0:
                prev_p = close_p - (chg or 0.0)
                chg_pct = ((chg or 0.0) / prev_p * 100.0) if prev_p > 0 else 0.0
                price_map[c] = {"close": close_p, "chg_pct": round(chg_pct, 2)}

        total_cnt = 0
        total_net_chg = 0
        rows = []
        for r in m_resp.json():
            code, name, prev_bal, today_bal, m_sell = _extract_tpex_margin_fields(r)
            if not code or (prev_bal <= 0 and today_bal <= 0):
                continue
            total_cnt += 1
            net_chg = int(round(today_bal - prev_bal))
            total_net_chg += net_chg
            p_info = price_map.get(code)
            if not p_info:
                continue
            drop_ratio = (net_chg / prev_bal * 100.0) if prev_bal > 0 else 0.0
            if p_info["chg_pct"] <= -2.0 and (drop_ratio <= -5.0 or net_chg <= -300) and prev_bal >= 100:
                rows.append(
                    {
                        "市場": "上櫃",
                        "股號": code,
                        "名稱": name,
                        "收盤價": p_info["close"],
                        "漲跌幅(%)": p_info["chg_pct"],
                        "融資淨減(張)": net_chg,
                        "融資減幅(%)": round(drop_ratio, 2),
                        "融資賣出(張)": int(m_sell),
                        "融資餘額(張)": int(today_bal),
                    }
                )

        return {
            "date_str": date_str,
            "total": total_cnt,
            "net_chg": total_net_chg,
            "rows": rows,
        }
    except Exception:
        return None


@st.cache_data(ttl=900)
def fetch_market_daily_liquidation_scan() -> Optional[dict]:
    """Combine fresh TWSE (上市) + TPEx (上櫃) daily suspected margin washout scans."""
    twse = _fetch_twse_rwd_latest_margin_and_price()
    tpex = _fetch_tpex_latest_margin_and_price()
    if not twse and not tpex:
        return None

    all_rows = (twse["rows"] if twse else []) + (tpex["rows"] if tpex else [])
    washout_df = pd.DataFrame(all_rows)
    if not washout_df.empty:
        washout_df = washout_df.sort_values(by=["融資淨減(張)", "融資減幅(%)"], ascending=[True, True]).reset_index(drop=True)

    twse_total = twse["total"] if twse else 0
    twse_hit = len(twse["rows"]) if twse else 0
    tpex_total = tpex["total"] if tpex else 0
    tpex_hit = len(tpex["rows"]) if tpex else 0
    grand_total = twse_total + tpex_total
    grand_hit = twse_hit + tpex_hit

    return {
        "twse_date": twse["date_str"] if twse else "暫無",
        "tpex_date": tpex["date_str"] if tpex else "暫無",
        "twse_hit": twse_hit,
        "twse_total": twse_total,
        "twse_pct": round(twse_hit / twse_total * 100.0, 2) if twse_total else 0.0,
        "tpex_hit": tpex_hit,
        "tpex_total": tpex_total,
        "tpex_pct": round(tpex_hit / tpex_total * 100.0, 2) if tpex_total else 0.0,
        "grand_hit": grand_hit,
        "grand_total": grand_total,
        "grand_pct": round(grand_hit / grand_total * 100.0, 2) if grand_total else 0.0,
        "grand_net_chg": (twse["net_chg"] if twse else 0) + (tpex["net_chg"] if tpex else 0),
        "twse_calc_maint_pct": twse.get("calc_maint_pct") if twse else None,
        "twse_loan_yi": twse.get("loan_yi") if twse else None,
        "taiex_official": twse.get("taiex_official") if twse else None,
        "washout_df": washout_df,
    }


@st.cache_data(ttl=900)
def scan_top_sell_brokers_for_stocks(stock_codes: Tuple[str, ...]) -> pd.DataFrame:
    """Fetch latest sell-side broker branches for top washout stocks and rank heaviest sellers."""
    agg: Dict[str, dict] = {}
    for code in stock_codes:
        url = f"https://fubon-ebrokerdj.fbs.com.tw/z/zc/zco/zco_{code}.djhtm"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
            if resp.status_code != 200:
                continue
            soup = BeautifulSoup(_decode_moneydj_bytes(resp.content), "lxml")
            for tr in soup.find_all("tr"):
                tds = [td.get_text(strip=True) for td in tr.find_all("td")]
                # Right half of table (columns 5..9) holds 賣超券商, 買進, 賣出, 賣超, 佔比
                if len(tds) >= 9:
                    broker = tds[5]
                    if not broker or broker in ("賣超券商", "合計", "總計"):
                        continue
                    try:
                        sell_net = int(tds[8].replace(",", ""))
                        if sell_net > 0:
                            if broker not in agg:
                                agg[broker] = {"賣超張數": 0, "涉及檔數": 0}
                            agg[broker]["賣超張數"] += sell_net
                            agg[broker]["涉及檔數"] += 1
                    except ValueError:
                        continue
        except Exception:
            continue

    if not agg:
        return pd.DataFrame()
    rows = [{"券商分點": k, "合計賣超(張)": v["賣超張數"], "砍倉檔數": v["涉及檔數"]} for k, v in agg.items()]
    return pd.DataFrame(rows).sort_values(by="合計賣超(張)", ascending=False).head(15).reset_index(drop=True)


# =============================================================================
# National Stabilization Fund (國安基金) & 8 Public-Bank Brokers Tracker
# =============================================================================
PUBLIC_BANK_BROKERS: List[dict] = [
    {"code": "1040", "name": "臺銀", "full_name": "臺銀證券（總公司）", "tier": "核心", "pure": True},
    {"code": "1030", "name": "土銀", "full_name": "土地銀行（總公司）", "tier": "純官股", "pure": True},
    {"code": "1020", "name": "合庫", "full_name": "合庫證券（總公司）", "tier": "純官股", "pure": True},
    {"code": "1230", "name": "彰銀", "full_name": "彰化銀行（總公司）", "tier": "純官股", "pure": True},
    {"code": "1110", "name": "台灣企銀", "full_name": "臺灣企銀（總公司）", "tier": "純官股", "pure": True},
    {"code": "5380", "name": "第一金", "full_name": "第一金證券（總公司）", "tier": "綜合官股", "pure": False},
    {"code": "7000", "name": "兆豐", "full_name": "兆豐證券（總公司）", "tier": "綜合官股", "pure": False},
    {"code": "9300", "name": "華南永昌", "full_name": "華南永昌（總公司）", "tier": "綜合官股", "pure": False},
]

DJ_ZGB_HOSTS = (
    "https://fubon-ebrokerdj.fbs.com.tw",
    "https://5850web.moneydj.com",
    "https://just2.entrust.com.tw",
)


def _split_stock_code_name(raw: str) -> Tuple[str, str]:
    """Parse MoneyDJ stock cell text such as '2330台積電' or '0050 元大台灣50'."""
    s = re.sub(r"\s+", "", str(raw or "")).strip()
    m = re.match(r"^([0-9A-Za-z]{4,6})(.+)$", s)
    if m:
        return m.group(1), m.group(2)
    return "", s


def _extract_zgb_stock_cell(td) -> Tuple[str, str]:
    """
    Extract (stock_code, stock_name) from a MoneyDJ zgb0.djhtm first <td> cell.
    Handles BOTH:
      1. Classic JS cells wrapped in <script><!-- GenLink2stk('AS2330','台積電'); //--></script>
      2. Plain <a> or text cells such as '00406A主動中信台灣收益'
    """
    raw_html = str(td)
    m_js = re.search(
        r"GenLink2stk\s*\(\s*['\"](?:AS)?([0-9A-Za-z]{4,6})['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*\)",
        raw_html,
    )
    if m_js:
        return m_js.group(1).strip(), m_js.group(2).strip()

    txt = td.get_text(" ", strip=True)
    if txt:
        return _split_stock_code_name(txt)
    return "", ""


def _parse_zgb0_html(html_text: str) -> Tuple[List[dict], List[dict], Optional[str], str]:
    """
    Parse MoneyDJ / Fubon zgb0.djhtm broker buy/sell ranking page.
    Returns (buy_rows, sell_rows, detected_date_str, detected_unit).
    detected_unit is 'amount_k' (買進金額, 千元) or 'lots' (買進張數, 張).
    """
    soup = BeautifulSoup(html_text, "lxml")
    page_text = soup.get_text(" ", strip=True)

    # Detect actual unit directly from table header text (never guess blindly)
    detected_unit = "amount_k"
    if "買進張數" in page_text or "賣出張數" in page_text:
        detected_unit = "lots"
    elif "買進金額" in page_text or "賣出金額" in page_text:
        detected_unit = "amount_k"

    date_str: Optional[str] = None
    m_dt = re.search(r"(\d{4}[/-]\d{1,2}[/-]\d{1,2})\s*[~～-]\s*(\d{4}[/-]\d{1,2}[/-]\d{1,2})", page_text)
    if m_dt:
        date_str = f"{m_dt.group(1)} ~ {m_dt.group(2)}"
    else:
        m_single = re.search(r"(\d{4}[/-]\d{1,2}[/-]\d{1,2})", page_text)
        if m_single:
            date_str = m_single.group(1)
        else:
            m_roc = re.search(r"(\d{3}/\d{1,2}/\d{1,2})", page_text)
            if m_roc:
                rd = _roc_to_date(m_roc.group(1))
                if rd:
                    date_str = rd.strftime("%Y/%m/%d")

    buy_rows: List[dict] = []
    sell_rows: List[dict] = []

    def _try_parse_4tds(td_list: list) -> Optional[dict]:
        if len(td_list) < 4:
            return None
        code, name = _extract_zgb_stock_cell(td_list[0])
        if not name or any(h in name for h in ("券商名稱", "股票名稱", "買超", "賣超", "合計", "總計")):
            return None
        b_val = _parse_float(td_list[1].get_text(strip=True))
        s_val = _parse_float(td_list[2].get_text(strip=True))
        n_val = _parse_float(td_list[3].get_text(strip=True))
        if b_val is None or s_val is None or n_val is None:
            return None
        return {
            "股號": code,
            "名稱": name,
            "買進": b_val,
            "賣出": s_val,
            "差額": n_val,
        }

    for tr in soup.find_all("tr"):
        if tr.find("table") is not None:
            continue
        td_tags = tr.find_all("td")
        if len(td_tags) == 8:
            left = _try_parse_4tds(td_tags[:4])
            right = _try_parse_4tds(td_tags[4:8])
            if left and left["差額"] > 0:
                buy_rows.append(left)
            if right and right["差額"] < 0:
                sell_rows.append(right)
        elif len(td_tags) == 4:
            rec = _try_parse_4tds(td_tags)
            if rec:
                if rec["差額"] > 0:
                    buy_rows.append(rec)
                elif rec["差額"] < 0:
                    sell_rows.append(rec)

    def _dedup(items: List[dict]) -> List[dict]:
        seen = set()
        out = []
        for it in items:
            key = (it["股號"], it["名稱"])
            if key not in seen:
                seen.add(key)
                out.append(it)
        return out

    return _dedup(buy_rows), _dedup(sell_rows), date_str, detected_unit


@st.cache_data(ttl=600)
def fetch_broker_zgb_ranking(
    broker_code: str,
    mode: str = "B",
    start_dt: Optional[date] = None,
    end_dt: Optional[date] = None,
) -> dict:
    """
    Fetch buy/sell ranking for a specific broker branch (e.g., 1040 臺銀總公司).
    On MoneyDJ zgb0.djhtm:
      c=B -> 金額排行 (買進金額, 千元)
      c=E -> 張數排行 (買進張數, 張)
    Tries multiple public MoneyDJ/Fubon mirrors automatically.
    """
    params = f"a={broker_code}&b={broker_code}&c={mode}"
    if start_dt and end_dt:
        e_str = f"{start_dt.year}-{start_dt.month}-{start_dt.day}"
        f_str = f"{end_dt.year}-{end_dt.month}-{end_dt.day}"
        params += f"&e={e_str}&f={f_str}"
    else:
        params += "&d=1"

    last_err = "連線失敗"
    for host in DJ_ZGB_HOSTS:
        url = f"{host}/z/zg/zgb/zgb0.djhtm?{params}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                last_err = f"HTTP {resp.status_code}"
                continue
            html_text = _decode_moneydj_bytes(resp.content)
            buy_rows, sell_rows, dt_str, detected_unit = _parse_zgb0_html(html_text)
            if buy_rows or sell_rows:
                return {
                    "ok": True,
                    "host": host,
                    "unit": detected_unit,
                    "date_str": dt_str or (f"{start_dt} ~ {end_dt}" if start_dt and end_dt else "最新交易日"),
                    "buy_df": pd.DataFrame(buy_rows),
                    "sell_df": pd.DataFrame(sell_rows),
                }
            last_err = "頁面無有效排行資料"
        except Exception as exc:
            last_err = str(exc)
            continue

    return {
        "ok": False,
        "unit": "amount_k" if mode == "B" else "lots",
        "error": f"無法取得分點 {broker_code} 資料（{last_err}）",
        "buy_df": pd.DataFrame(),
        "sell_df": pd.DataFrame(),
        "date_str": "--",
    }


@st.cache_data(ttl=900)
def fetch_twse_latest_foreign_net() -> Tuple[Dict[str, int], Optional[str]]:
    """
    Fetch latest trading day TWSE T86 (三大法人買賣超日報) foreign investor net buy/sell (in lots/張).
    Returns ({stock_code: foreign_net_lots}, date_str).
    """
    today = date.today()
    for offset in range(7):
        d = today - timedelta(days=offset)
        if d.weekday() >= 5:
            continue
        ymd = d.strftime("%Y%m%d")
        url = f"https://www.twse.com.tw/rwd/zh/fund/T86?date={ymd}&selectType=ALLBUT0999&response=json"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=12).json()
            if resp.get("stat") != "OK" or not resp.get("data"):
                continue
            fields = resp.get("fields", [])
            f_idx = 4
            for i, f in enumerate(fields):
                if "外陸資買賣超股數" in f:
                    f_idx = i
                    break
            net_map: Dict[str, int] = {}
            for row in resp["data"]:
                if len(row) <= f_idx:
                    continue
                code = str(row[0]).strip()
                shares = _parse_float(row[f_idx])
                if code and shares is not None:
                    net_map[code] = int(round(shares / 1000.0))
            if net_map:
                return net_map, d.strftime("%Y/%m/%d")
        except Exception:
            continue
    return {}, None


@st.cache_data(ttl=600)
def fetch_finmind_gov_bank(token: str, start_date: str) -> pd.DataFrame:
    """Optional FinMind API fetcher for TaiwanstockGovernmentBankBuySell when user supplies token."""
    if not token.strip():
        return pd.DataFrame()
    try:
        url = "https://api.finmindtrade.com/api/v4/data"
        params = {
            "dataset": "TaiwanstockGovernmentBankBuySell",
            "start_date": start_date,
            "token": token.strip(),
        }
        resp = requests.get(url, params=params, headers=HEADERS, timeout=15).json()
        if resp.get("status") == 200 and resp.get("data"):
            return pd.DataFrame(resp["data"])
    except Exception:
        pass
    return pd.DataFrame()


def enrich_nsf_buy_df(
    df: pd.DataFrame,
    is_amount_mode: bool,
    foreign_net_map: Dict[str, int],
) -> pd.DataFrame:
    """Compute one-sided buying purity (%), NTD billion/lots formatting, and foreign-selling counter-trade signal."""
    if df.empty:
        return pd.DataFrame()

    out = df.copy()
    total_vol = (out["買進"] + out["賣出"]).replace(0, pd.NA)
    out["單邊純度(%)"] = ((out["買進"] / total_vol) * 100.0).fillna(0.0).round(1)

    if is_amount_mode:
        # MoneyDJ amount unit is 千元 (NTD thousands) -> / 100,000 = 億元
        out["買進(億)"] = (out["買進"] / 100000.0).round(2)
        out["賣出(億)"] = (out["賣出"] / 100000.0).round(2)
        out["淨買超(億)"] = (out["差額"] / 100000.0).round(2)
    else:
        out["買進(張)"] = out["買進"].round(0).astype(int)
        out["賣出(張)"] = out["賣出"].round(0).astype(int)
        out["淨買超(張)"] = out["差額"].round(0).astype(int)

    out["最新外資(張)"] = out["股號"].map(foreign_net_map)

    def _classify_signal(row: pd.Series) -> str:
        purity = float(row["單邊純度(%)"])
        f_net = row["最新外資(張)"]
        is_foreign_sell = pd.notna(f_net) and float(f_net) < 0
        if purity >= 90.0 and is_foreign_sell:
            return "🛡️ 極高疑似護盤（外資對作）"
        if purity >= 90.0:
            return "🔴 極高單邊買盤"
        if purity >= 75.0:
            return "🟠 偏多承接"
        return "🔵 一般進出"

    out["護盤訊號"] = out.apply(_classify_signal, axis=1)
    sort_col = "淨買超(億)" if is_amount_mode else "淨買超(張)"
    out = out.sort_values(by=sort_col, ascending=False).reset_index(drop=True)
    return out


def render_nsf_tracker_tab(catalog: List[dict], finmind_token: str) -> None:
    """Render the integrated National Stabilization Fund (國安基金) tracking dashboard."""
    st.subheader("🛡️ 國安基金動向追蹤（臺銀 1040 核心分點 & 八大官股）")
    st.caption(
        "說明：國安基金護盤期間不會公布官方即時明細，市場以「臺銀證券總公司（1040）」為核心代理分點，"
        "搭配「單邊買進純度（買進 ÷ 總進出）」與「外資賣超對作」過濾高純度護盤訊號。"
    )

    c1, c2, c3 = st.columns([2, 2, 2])
    with c1:
        query_scope = st.radio(
            "查詢區間",
            ["最新單日", "護盤波段累計"],
            horizontal=True,
            key="nsf_query_scope",
        )
    with c2:
        rank_mode_label = st.radio(
            "排行口徑",
            ["金額（億元）", "張數（張）"],
            horizontal=True,
            key="nsf_rank_mode",
        )
    with c3:
        broker_scope = st.selectbox(
            "追蹤分點範圍",
            [
                "臺銀總公司 (1040) 核心專區",
                "五大純官股合計 (臺銀/土銀/合庫/彰銀/臺企銀)",
                "八大官股總公司合計",
            ],
            index=0,
            key="nsf_broker_scope",
        )

    is_amount_mode = rank_mode_label.startswith("金額")
    mode = "B" if is_amount_mode else "E"
    start_dt: Optional[date] = None
    end_dt: Optional[date] = None
    if query_scope == "護盤波段累計":
        dc1, dc2 = st.columns(2)
        with dc1:
            start_dt = st.date_input(
                "護盤起算日（預設本次第 10 度護盤 2026-11-09）",
                value=date(2026, 11, 9),
                key="nsf_start_dt",
            )
        with dc2:
            end_dt = st.date_input(
                "截止日",
                value=date.today(),
                key="nsf_end_dt",
            )

    # Determine which broker codes to query
    if broker_scope.startswith("臺銀"):
        target_brokers = [PUBLIC_BANK_BROKERS[0]]
    elif broker_scope.startswith("五大"):
        target_brokers = [b for b in PUBLIC_BANK_BROKERS if b["pure"]]
    else:
        target_brokers = PUBLIC_BANK_BROKERS

    with st.spinner("正在即時抓取官股分點進出與外資對作數據..."):
        foreign_net_map, foreign_date = fetch_twse_latest_foreign_net()
        code_to_name = {c["code"]: c["name"] for c in catalog if c.get("code") and c.get("name")}
        agg_buy: Dict[Tuple[str, str], dict] = {}
        agg_sell: Dict[Tuple[str, str], dict] = {}
        ok_brokers: List[str] = []
        failed_brokers: List[str] = []
        detected_date = "--"

        for b in target_brokers:
            res = fetch_broker_zgb_ranking(b["code"], mode=mode, start_dt=start_dt, end_dt=end_dt)
            if res["ok"]:
                ok_brokers.append(f"{b['name']}({b['code']})")
                if detected_date == "--" and res["date_str"]:
                    detected_date = res["date_str"]
                for _, r in res["buy_df"].iterrows():
                    s_code = str(r["股號"]).strip()
                    s_name = code_to_name.get(s_code, str(r["名稱"]).strip())
                    key = (s_code, s_name)
                    if key not in agg_buy:
                        agg_buy[key] = {"股號": key[0], "名稱": key[1], "買進": 0.0, "賣出": 0.0, "差額": 0.0}
                    agg_buy[key]["買進"] += float(r["買進"])
                    agg_buy[key]["賣出"] += float(r["賣出"])
                    agg_buy[key]["差額"] += float(r["差額"])
                for _, r in res["sell_df"].iterrows():
                    s_code = str(r["股號"]).strip()
                    s_name = code_to_name.get(s_code, str(r["名稱"]).strip())
                    key = (s_code, s_name)
                    if key not in agg_sell:
                        agg_sell[key] = {"股號": key[0], "名稱": key[1], "買進": 0.0, "賣出": 0.0, "差額": 0.0}
                    agg_sell[key]["買進"] += float(r["買進"])
                    agg_sell[key]["賣出"] += float(r["賣出"])
                    agg_sell[key]["差額"] += float(r["差額"])
            else:
                failed_brokers.append(f"{b['name']}({b['code']})")

    if not ok_brokers:
        st.error(
            "目前無法從公開券商分點網站取得官股進出資料（可能受雲端機房 IP 限制或網站暫時無回應）。"
            "建議於本機執行 `streamlit run app.py`，或在左側側邊欄填入 FinMind API Token 啟用備援。"
        )
    else:
        buy_df = enrich_nsf_buy_df(pd.DataFrame(list(agg_buy.values())), is_amount_mode=is_amount_mode, foreign_net_map=foreign_net_map)
        sell_df = pd.DataFrame(list(agg_sell.values()))

        # Top KPI Summary Cards
        unit_lbl = "億元" if is_amount_mode else "張"
        val_col = "淨買超(億)" if is_amount_mode else "淨買超(張)"
        total_top_buy = float(buy_df[val_col].sum()) if not buy_df.empty else 0.0
        high_pure_df = buy_df[buy_df["單邊純度(%)"] >= 85.0] if not buy_df.empty else pd.DataFrame()
        high_pure_cnt = len(high_pure_df)

        # Highlight 2330 TSMC
        tsmc_row = buy_df[buy_df["股號"] == "2330"] if not buy_df.empty else pd.DataFrame()
        if not tsmc_row.empty:
            t0 = tsmc_row.iloc[0]
            tsmc_val_str = f"{t0[val_col]:,.2f} 億" if is_amount_mode else f"{int(t0[val_col]):,} 張"
            tsmc_sub_str = f"單邊買進純度 <strong>{t0['單邊純度(%)']:.1f}%</strong>"
            tsmc_border = "border-danger" if t0["單邊純度(%)"] >= 90 else "border-warn"
            tsmc_tcls = "text-danger" if t0["單邊純度(%)"] >= 90 else "text-warn"
        else:
            tsmc_val_str = "未入前榜"
            tsmc_sub_str = "此區間買超前榜未見 2330"
            tsmc_border = ""
            tsmc_tcls = "text-sky"

        top1_str = (
            f"{buy_df.iloc[0]['股號']} {buy_df.iloc[0]['名稱']}"
            if not buy_df.empty
            else "--"
        )
        counter_cnt = (
            int((buy_df.head(10)["最新外資(張)"].fillna(0) < 0).sum())
            if not buy_df.empty
            else 0
        )
        total_top_str = f"{total_top_buy:,.2f}" if is_amount_mode else f"{total_top_buy:,.0f}"

        st.markdown(
            f"""
            <div class="official-grid">
              <div class="official-card border-warn">
                <div class="o-label"><span>前榜買超合計（{html.escape(', '.join(ok_brokers[:2]))}{' 等' if len(ok_brokers)>2 else ''}）</span><span>{html.escape(detected_date)}</span></div>
                <div class="o-val text-warn">{total_top_str} <span style="font-size:0.9rem;color:#94a3b8;">{unit_lbl}</span></div>
                <div class="o-sub">買超第 1 名：<strong>{html.escape(top1_str)}</strong></div>
              </div>
              <div class="official-card {tsmc_border}">
                <div class="o-label"><span>台積電 (2330) 官股動向</span><span>核心權值指標</span></div>
                <div class="o-val {tsmc_tcls}">{html.escape(tsmc_val_str)}</div>
                <div class="o-sub">{tsmc_sub_str}</div>
              </div>
              <div class="official-card border-danger">
                <div class="o-label"><span>高純度單邊護盤股</span><span>純度 ≥ 85%</span></div>
                <div class="o-val text-danger">{high_pure_cnt} <span style="font-size:0.9rem;color:#94a3b8;">檔</span></div>
                <div class="o-sub">前 10 大買超中 <strong>{counter_cnt} 檔</strong>與外資對作（外資日：{html.escape(foreign_date or '暫無')}）</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if failed_brokers:
            st.caption(f"部分分點暫無回應（已略過）：{', '.join(failed_brokers)}")

        # Chart: Top 15 Buy Ranking by Selected Public Broker(s)
        if not buy_df.empty:
            top15 = buy_df.head(15).copy()
            top15["標的"] = top15["股號"] + " " + top15["名稱"]
            top15["純度分級"] = top15["單邊純度(%)"].apply(
                lambda p: "90%+ 極高純度" if p >= 90 else ("75~90% 偏多承接" if p >= 75 else "<75% 一般進出")
            )
            top15 = top15.iloc[::-1]

            st.caption(f"官股買超前 15 大標的（{detected_date} · 依單邊買進純度上色，越紅越接近單邊護盤）")
            fig_nsf = px.bar(
                top15,
                x=val_col,
                y="標的",
                orientation="h",
                color="純度分級",
                text=val_col,
                color_discrete_map={
                    "90%+ 極高純度": "#f43f5e",
                    "75~90% 偏多承接": "#f59e0b",
                    "<75% 一般進出": "#38bdf8",
                },
            )
            txt_fmt = "%{text:,.2f} 億" if is_amount_mode else "%{text:,} 張"
            fig_nsf.update_traces(texttemplate=txt_fmt, textposition="outside", cliponaxis=False)
            fig_nsf.update_layout(
                height=420,
                margin=dict(l=6, r=68, t=38, b=10),
                dragmode=False,
                legend=dict(orientation="h", yanchor="bottom", y=1.03, xanchor="left", x=0, title=""),
                xaxis=dict(fixedrange=True, title=f"淨買超 ({unit_lbl})"),
                yaxis=dict(fixedrange=True, title="", categoryorder="array", categoryarray=top15["標的"].tolist()),
            )
            st.plotly_chart(fig_nsf, use_container_width=True, config=PLOTLY_MOBILE_CONFIG)

            display_cols = (
                ["股號", "名稱", "買進(億)", "賣出(億)", "淨買超(億)", "單邊純度(%)", "最新外資(張)", "護盤訊號"]
                if is_amount_mode
                else ["股號", "名稱", "買進(張)", "賣出(張)", "淨買超(張)", "單邊純度(%)", "最新外資(張)", "護盤訊號"]
            )
            st.dataframe(buy_df[display_cols], use_container_width=True, hide_index=True)

        if not sell_df.empty:
            with st.expander(f"📤 展開：同期官股賣超排行（共 {len(sell_df)} 檔，觀察是否逢高調節）", expanded=False):
                s_show = sell_df.copy()
                if is_amount_mode:
                    s_show["淨賣超(億)"] = (s_show["差額"] / 100000.0).round(2)
                    s_show = s_show.sort_values(by="淨賣超(億)", ascending=True)
                    st.dataframe(s_show[["股號", "名稱", "淨賣超(億)"]], use_container_width=True, hide_index=True)
                else:
                    s_show["淨賣超(張)"] = s_show["差額"].round(0).astype(int)
                    s_show = s_show.sort_values(by="淨賣超(張)", ascending=True)
                    st.dataframe(s_show[["股號", "名稱", "淨賣超(張)"]], use_container_width=True, hide_index=True)

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # Section B: On-Demand 8 Public Banks Divergence Scanner
    st.subheader("🏦 八大官股總公司火力對比（抓出臺銀獨撐 vs 他行調節）")
    if st.button("🔍 一鍵掃描八大官股總公司買賣超對比", key="btn_scan_8banks"):
        bank_rows = []
        with st.spinner("正在逐家掃描八大官股總公司分點（金額口徑）..."):
            for b in PUBLIC_BANK_BROKERS:
                res = fetch_broker_zgb_ranking(b["code"], mode="B", start_dt=start_dt, end_dt=end_dt)
                if not res["ok"]:
                    continue
                b_sum = float(res["buy_df"]["差額"].sum()) / 100000.0 if not res["buy_df"].empty else 0.0
                s_sum = float(res["sell_df"]["差額"].sum()) / 100000.0 if not res["sell_df"].empty else 0.0
                net_yi = round(b_sum + s_sum, 2)
                bank_rows.append(
                    {
                        "券商分點": f"{b['name']} ({b['code']})",
                        "分層": b["tier"],
                        "前榜買超合計(億)": round(b_sum, 2),
                        "前榜賣超合計(億)": round(s_sum, 2),
                        "前榜淨額(億)": net_yi,
                    }
                )
        if bank_rows:
            bdf = pd.DataFrame(bank_rows).sort_values(by="前榜淨額(億)", ascending=True)
            bdf["方向"] = bdf["前榜淨額(億)"].apply(lambda x: "淨買超" if x >= 0 else "淨賣超")
            fig_8b = px.bar(
                bdf,
                x="前榜淨額(億)",
                y="券商分點",
                orientation="h",
                color="方向",
                text="前榜淨額(億)",
                color_discrete_map={"淨買超": "#f43f5e", "淨賣超": "#10b981"},
            )
            fig_8b.update_traces(texttemplate="%{text:+,.2f} 億", textposition="outside", cliponaxis=False)
            fig_8b.update_layout(
                height=320,
                margin=dict(l=6, r=68, t=32, b=10),
                dragmode=False,
                legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0, title=""),
                xaxis=dict(fixedrange=True, title="前榜淨買賣超 (億元)"),
                yaxis=dict(fixedrange=True, title=""),
            )
            st.plotly_chart(fig_8b, use_container_width=True, config=PLOTLY_MOBILE_CONFIG)
            st.dataframe(bdf.sort_values(by="前榜淨額(億)", ascending=False), use_container_width=True, hide_index=True)
        else:
            st.warning("目前無法連線至公開券商分點頁面，請稍後重試或改用本機執行。")

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # Section C: Single-Stock NSF Cost & P&L Estimator
    st.subheader("🎯 單檔個股「國安基金護盤成本」推估")
    sc1, sc2 = st.columns([2, 2])
    with sc1:
        nsf_stock_q = st.text_input("輸入欲查個股（股號或名稱）", value="2330", key="nsf_single_stock")
    with sc2:
        nsf_cost_start = st.date_input("護盤波段起算日", value=date(2026, 11, 9), key="nsf_cost_start")

    if st.button("📈 計算該股官股分點波段成本與帳面損益", key="btn_calc_nsf_cost"):
        c_matches = resolve_stock_query(nsf_stock_q, catalog)
        if not c_matches:
            st.error(f"找不到符合「{nsf_stock_q}」的上市櫃個股。")
        else:
            st_obj = c_matches[0]
            sid, sname, smkt = st_obj["code"], st_obj["name"], st_obj["market"]
            with st.spinner(f"正在計算 {sid} {sname} 官股分點波段成本..."):
                p_df = fetch_official_daily_closes(sid, smkt)
                yf_p, _ = fetch_yahoo_latest_price(sid, smkt)
                cur_p = yf_p or (float(p_df["收盤價"].iloc[-1]) if not p_df.empty else st_obj["close"])
                try:
                    raw_b_df, rng_txt = fetch_fubon_dj_range_weighted(
                        sid, nsf_cost_start, date.today(), cur_p or 0.0, p_df, chunks=4
                    )
                    pub_keywords = tuple(b["name"] for b in PUBLIC_BANK_BROKERS)
                    pub_only = raw_b_df[raw_b_df["分點名稱"].apply(lambda x: any(k in str(x) for k in pub_keywords))].copy()
                    if pub_only.empty:
                        st.info(f"{sid} {sname} 在 {rng_txt} 期間，前 30 大買超分點中未見八大官股進場。")
                    else:
                        pub_only["淨買超(張)"] = pub_only["買進張數"] - pub_only["賣出張數"]
                        pub_only["推估投入(億)"] = ((pub_only["淨買超(張)"] * pub_only["買進均價"] * 1000.0) / 1e8).round(2)
                        if cur_p and cur_p > 0:
                            pub_only["帳面損益(%)"] = (((cur_p - pub_only["買進均價"]) / pub_only["買進均價"]) * 100.0).round(2)
                        st.caption(f"{sid} {sname}（最新參考價：{cur_p:,.1f} 元 · 區間：{rng_txt}）")
                        st.dataframe(pub_only.sort_values(by="淨買超(張)", ascending=False), use_container_width=True, hide_index=True)
                except Exception as exc:
                    st.error(f"計算失敗：{exc}")

    # Section D: Optional FinMind Backup Section
    if finmind_token.strip():
        with st.expander("🔌 FinMind 八大行庫官方 API 備援資料（近 14 日）", expanded=False):
            fm_start = (date.today() - timedelta(days=14)).strftime("%Y-%m-%d")
            fm_df = fetch_finmind_gov_bank(finmind_token, fm_start)
            if not fm_df.empty:
                st.dataframe(fm_df.tail(50), use_container_width=True, hide_index=True)
            else:
                st.warning("FinMind 回傳空資料，請確認 Token 是否有效或具該資料集權限。")


def render_margin_radar_tab(catalog: List[dict]) -> None:

    # -----------------------------------------------------------------------------
    # -----------------------------------------------------------------------------
    # Top Market-Wide Dashboard: TAIEX Liquidation Wave + Listed/OTC Daily Scan
    # -----------------------------------------------------------------------------
    mkt_scan = fetch_market_daily_liquidation_scan()
    official_tx = mkt_scan.get("taiex_official") if mkt_scan else None
    if official_tx:
        taiex_val = official_tx["close"]
        taiex_chg = official_tx["chg_pct"]
        taiex_date = official_tx["date_str"]
    else:
        taiex_val, taiex_chg, taiex_date = fetch_taiex_latest()
    mkt_maint_top = fetch_market_margin_maintenance()

    # If KGI/PSCNet is blocked by cloud IP, use exact official TWSE MI_MARGN computed maintenance ratio!
    if not mkt_maint_top and mkt_scan and mkt_scan.get("twse_calc_maint_pct"):
        mkt_maint_top = {
            "date": mkt_scan["twse_date"],
            "ratio_pct": mkt_scan["twse_calc_maint_pct"],
            "change_yi": f"餘額 {mkt_scan['twse_loan_yi']:,.0f}" if mkt_scan.get("twse_loan_yi") else "--",
            "source": "證交所官方實算",
        }

    st.subheader("🚨 台股大盤大宗斷頭潮評估 & 當日疑似斷頭掃描（上市＋上櫃）")

    if taiex_val and mkt_maint_top:
        cur_r = mkt_maint_top["ratio_pct"]
        # 140% = 恐慌斷頭開始, 130% = 全面大宗斷頭潮
        drop_140 = (140.0 / cur_r - 1.0) * 100.0
        pts_140 = taiex_val * (140.0 / cur_r)
        drop_130 = (130.0 / cur_r - 1.0) * 100.0
        pts_130 = taiex_val * (130.0 / cur_r)

        b140 = "border-danger" if drop_140 >= 0 else ("border-warn" if drop_140 > -7 else "border-safe")
        t140 = "text-danger" if drop_140 >= 0 else ("text-warn" if drop_140 > -7 else "text-safe")
        h140 = f"已觸及（{cur_r:.1f}%）" if drop_140 >= 0 else f"再跌 {abs(drop_140):.1f}%"

        b130 = "border-danger" if drop_130 >= 0 else ("border-warn" if drop_130 > -12 else "border-safe")
        t130 = "text-danger" if drop_130 >= 0 else ("text-warn" if drop_130 > -12 else "text-safe")
        h130 = f"已引爆（{cur_r:.1f}%）" if drop_130 >= 0 else f"再跌 {abs(drop_130):.1f}%"

        st.markdown(
            f"""
            <div class="official-grid">
              <div class="official-card">
                <div class="o-label"><span>加權指數（{taiex_chg:+.2f}%）</span><span>{taiex_date}</span></div>
                <div class="o-val text-sky">{taiex_val:,.0f} <span style="font-size:0.9rem;color:#94a3b8;">點</span></div>
                <div class="o-sub">大盤維持率 <strong>{cur_r:.2f}%</strong>（{mkt_maint_top['source']} {mkt_maint_top['date']}）</div>
              </div>
              <div class="official-card {b140}">
                <div class="o-label"><span>① 恐慌斷頭警戒（大盤 140%）</span><span>中小型股開始連環追繳</span></div>
                <div class="o-val {t140}">{h140}</div>
                <div class="o-sub">約落在加權 <strong>{pts_140:,.0f} 點</strong> 附近</div>
              </div>
              <div class="official-card {b130}">
                <div class="o-label"><span>② 全面大宗斷頭潮（大盤 130%）</span><span>全市場多殺多極端區</span></div>
                <div class="o-val {t130}">{h130}</div>
                <div class="o-sub">約落在加權 <strong>{pts_130:,.0f} 點</strong> 附近</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    elif taiex_val:
        st.caption(f"加權指數最新：**{taiex_val:,.0f} 點**（{taiex_date}，{taiex_chg:+.2f}%）；大盤融資維持率來源暫時受限。")

    if mkt_scan:
        sc_border = "border-danger" if mkt_scan["grand_pct"] >= 15 else ("border-warn" if mkt_scan["grand_pct"] >= 5 else "border-safe")
        sc_tcls = "text-danger" if mkt_scan["grand_pct"] >= 15 else ("text-warn" if mkt_scan["grand_pct"] >= 5 else "text-safe")

        st.markdown(
            f"""
            <div class="official-grid">
              <div class="official-card {sc_border}">
                <div class="o-label"><span>上市＋上櫃當日疑似斷頭</span><span>跌≥2%且融資減≥5%</span></div>
                <div class="o-val {sc_tcls}">{mkt_scan['grand_hit']} <span style="font-size:0.95rem;color:#94a3b8;">/ {mkt_scan['grand_total']} 檔</span></div>
                <div class="o-sub">佔全台融資股 <strong>{mkt_scan['grand_pct']:.2f}%</strong></div>
              </div>
              <div class="official-card">
                <div class="o-label"><span>上市（TWSE）</span><span>資料日 {mkt_scan['twse_date']}</span></div>
                <div class="o-val text-warn">{mkt_scan['twse_hit']} <span style="font-size:0.9rem;color:#94a3b8;">/ {mkt_scan['twse_total']} 檔</span></div>
                <div class="o-sub">佔上市融資股 <strong>{mkt_scan['twse_pct']:.2f}%</strong></div>
              </div>
              <div class="official-card">
                <div class="o-label"><span>上櫃（TPEx）</span><span>資料日 {mkt_scan['tpex_date']}</span></div>
                <div class="o-val text-warn">{mkt_scan['tpex_hit']} <span style="font-size:0.9rem;color:#94a3b8;">/ {mkt_scan['tpex_total']} 檔</span></div>
                <div class="o-sub">佔上櫃融資股 <strong>{mkt_scan['tpex_pct']:.2f}%</strong></div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        washout_df = mkt_scan["washout_df"]
        if not washout_df.empty:
            with st.expander(f"📋 展開：當日疑似斷頭重災股排行（上市＋上櫃，共 {len(washout_df)} 檔）與分點掃描", expanded=False):
                m_filter = st.radio("篩選市場", ["全部", "上市", "上櫃"], horizontal=True)
                show_w = washout_df if m_filter == "全部" else washout_df[washout_df["市場"] == m_filter]
                st.dataframe(show_w.head(20), use_container_width=True, hide_index=True)
                top5_codes = tuple(show_w["股號"].head(5).tolist())
                if top5_codes and st.button("🔍 一鍵掃描前 5 大重災股：哪家分點砍最多"):
                    with st.spinner("正在掃描前 5 大重災股賣超分點..."):
                        top_sellers = scan_top_sell_brokers_for_stocks(top5_codes)
                    if not top_sellers.empty:
                        st.caption(f"統計標的：{', '.join(top5_codes)}（依最新一日賣超張數加總排行）")
                        st.dataframe(top_sellers, use_container_width=True, hide_index=True)
                    else:
                        st.warning("目前無法從公開分點網頁取得賣超排行（可能受雲端機房 IP 限制）。")
        else:
            st.caption(f"資料日（上市 {mkt_scan['twse_date']}／上櫃 {mkt_scan['tpex_date']}）無符合「股價下跌且融資急殺」的重災股。")
    else:
        st.caption("全市場融資掃描暫時無法連線至證交所／櫃買中心。")


    search_col1, search_col2 = st.columns([3, 2])
    with search_col1:
        user_query = st.text_input(
            "🔍 搜尋個股（股號或公司名稱）",
            value="2330",
            placeholder="例如：2330、台積電、群聯",
        )

    matches = resolve_stock_query(user_query, catalog)
    if not matches:
        st.error(f"找不到符合「{user_query}」的上市櫃個股，請確認股號或公司名稱是否正確。")
        return
    elif len(matches) == 1:
        selected_stock = matches[0]
    else:
        options_map = {f"{m['code']} {m['name']} ({m['market']})": m for m in matches}
        with search_col2:
            chosen_label = st.selectbox("請選擇標的：", list(options_map.keys()))
            selected_stock = options_map[chosen_label]

    stock_id = selected_stock["code"]
    detected_name = selected_stock["name"]
    detected_market = selected_stock["market"]
    detected_close = selected_stock["close"]

    # -----------------------------------------------------------------------------
    # Sidebar Advanced Settings (Zero Demo/Fake Data)
    # -----------------------------------------------------------------------------
    st.sidebar.title("⚙️ 進階參數設定")

    data_source = st.sidebar.radio(
        "資料來源",
        ["即時抓取真實資料 (Yahoo + 證交所/櫃買 + 富邦)", "上傳 CSV 分點檔案"],
        index=0,
    )

    market_type = st.sidebar.selectbox("市場別 / 融資成數預設", ["自動偵測", "上市 (60%)", "上櫃 (50%)", "自訂"], index=0)
    if market_type == "自動偵測":
        default_ratio = 50 if detected_market == "上櫃" else 60
    elif market_type.startswith("上市"):
        default_ratio = 60
    elif market_type.startswith("上櫃"):
        default_ratio = 50
    else:
        default_ratio = 60

    margin_ratio_pct = st.sidebar.slider("融資成數 (%)", min_value=10, max_value=80, value=default_ratio, step=5)
    maint_threshold_pct = st.sidebar.number_input("斷頭/追繳維持率門檻 (%)", min_value=100, max_value=170, value=130, step=1)

    # -----------------------------------------------------------------------------
    # Fetch Real Price, Real Stock Margin History, and Real Broker Branches
    # -----------------------------------------------------------------------------
    current_price: Optional[float] = None
    price_meta_label = "最新報價"
    margin_hist_df = pd.DataFrame()
    official_price_df = pd.DataFrame()
    stock_margin_stats: Optional[dict] = None
    methods_raw: Dict[str, Tuple[pd.DataFrame, str]] = {}
    branch_error_msg: Optional[str] = None

    # Always resolve real stock price first (never fall back to fake demo prices)
    official_price_df = fetch_official_daily_closes(stock_id, detected_market)
    yf_price, yf_date = fetch_yahoo_latest_price(stock_id, detected_market)

    if yf_price and yf_price > 0:
        current_price = yf_price
        price_meta_label = f"最新報價（Yahoo · {yf_date}）"
    elif not official_price_df.empty:
        current_price = float(official_price_df["收盤價"].iloc[-1])
        latest_d = official_price_df["日期"].iloc[-1].strftime("%Y/%m/%d")
        price_meta_label = f"官方收盤價（{latest_d}）"
    elif detected_close and detected_close > 0:
        current_price = float(detected_close)
        price_meta_label = "交易所 OpenAPI 收盤價"

    if current_price is None or current_price <= 0:
        st.error(f"目前無法取得 {stock_id} {detected_name} 的真實報價，請稍後重試。")
        return

    if data_source.startswith("即時抓取"):
        margin_hist_df = fetch_margin_history(stock_id, trading_days=180)

        tp = detect_turning_points(margin_hist_df)
        end_dt = tp["latest_date"]
        targets = [
            ("融資起增日", tp["min_bal_date"], end_dt),
            ("波段爆量起算", tp["max_spike_date"], end_dt),
            ("近60日波段", end_dt - timedelta(days=84), end_dt),
        ]

        for label, s_dt, e_dt in targets:
            try:
                df_m, rng_str = fetch_fubon_dj_range_weighted(
                    stock_id, s_dt, e_dt, current_price, official_price_df, chunks=4
                )
                methods_raw[label] = (df_m, rng_str)
            except Exception as e:
                branch_error_msg = str(e)
                break
    else:
        uploaded = st.sidebar.file_uploader("上傳 CSV（欄位：分點名稱,買進張數,賣出張數,買進均價）", type=["csv"])
        if uploaded is not None:
            u_df = pd.read_csv(io.BytesIO(uploaded.read()))
            methods_raw = {"自訂匯入": (u_df, uploaded.name)}
        else:
            branch_error_msg = "請在左側側邊欄上傳分點 CSV 檔案（欄位：分點名稱,買進張數,賣出張數,買進均價）。"

    methods_calc: Dict[str, Tuple[pd.DataFrame, dict, str]] = {}
    for label, (raw_df, rng_str) in methods_raw.items():
        calc_df, summary = calculate_margin_metrics(raw_df, current_price, margin_ratio_pct, maint_threshold_pct)
        methods_calc[label] = (calc_df, summary, rng_str)

    # -----------------------------------------------------------------------------
    # Hero Header Card
    # -----------------------------------------------------------------------------
    st.markdown(
        f"""
        <div class="hero-box">
          <div class="hero-top">
            <div>
              <div class="stock-title">📡 {html.escape(stock_id)} {html.escape(detected_name)} <span style="font-size:0.85rem;color:#94a3b8;font-weight:500;">({html.escape(detected_market)})</span></div>
              <div class="stock-sub">融資成數 {margin_ratio_pct}% · 追繳門檻 {maint_threshold_pct}% · 紅＝已破斷頭線 ｜ 橘＝再跌 8% 內觸發 ｜ 綠＝緩衝充足</div>
            </div>
            <div class="price-pill">
              <div class="price-lbl">{html.escape(price_meta_label)}</div>
              <div class="price-val">{current_price:,.1f} <span style="font-size:0.95rem;font-weight:500;color:#94a3b8;">元</span></div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # -----------------------------------------------------------------------------
    # Section 1 (Primary): Stock-Level Actual Margin Maintenance & Call Trigger
    # -----------------------------------------------------------------------------
    st.subheader("🎯 個股真實融資維持率與全體斷頭線（排除外資與現股干擾）")
    exit_mode_label = st.radio(
        "已出場融資沖銷假設",
        ["比例沖銷（常態推薦）", "FIFO 先進先出（保守上限）", "高檔先出（樂觀下限）"],
        horizontal=True,
        key="margin_exit_mode",
    )
    exit_mode_key = (
        "pro_rata"
        if exit_mode_label.startswith("比例")
        else ("fifo" if exit_mode_label.startswith("FIFO") else "high_cost_first")
    )
    if not margin_hist_df.empty:
        stock_margin_stats = compute_stock_margin_maintenance(
            margin_hist_df, official_price_df, current_price, margin_ratio_pct, maint_threshold_pct, exit_mode=exit_mode_key
        )

    if stock_margin_stats:
        m_pct = stock_margin_stats["est_maint_pct"]
        m_drop = stock_margin_stats["drop_to_call_pct"]
        m_call = stock_margin_stats["est_call_price"]
        m_cost = stock_margin_stats["est_avg_cost"]
        m_bal = stock_margin_stats["margin_balance"]
        m_usage = stock_margin_stats["margin_usage_pct"]
        m_days = len(stock_margin_stats["history_df"])

        if m_pct < maint_threshold_pct:
            m_border, m_tcls, m_badge_cls, m_badge_txt = "border-danger", "text-danger", "badge-danger", "🔴 已破 130%"
        elif m_pct < maint_threshold_pct + 15:
            m_border, m_tcls, m_badge_cls, m_badge_txt = "border-warn", "text-warn", "badge-warn", "🟠 接近警戒"
        else:
            m_border, m_tcls, m_badge_cls, m_badge_txt = "border-safe", "text-safe", "badge-safe", "🟢 安全水位"

        d_border = "border-danger" if m_drop >= 0 else ("border-warn" if m_drop > -8 else "border-safe")
        d_tcls = "text-danger" if m_drop >= 0 else ("text-warn" if m_drop > -8 else "text-safe")
        d_headline = f"已跌破 {m_drop:.1f}%" if m_drop >= 0 else f"再跌 {abs(m_drop):.1f}%"

        mkt_maint = fetch_market_margin_maintenance()
        if mkt_maint:
            mk_r = mkt_maint["ratio_pct"]
            mk_border = "border-danger" if mk_r < 140 else ("border-warn" if mk_r < 155 else "border-safe")
            mk_tcls = "text-danger" if mk_r < 140 else ("text-warn" if mk_r < 155 else "text-safe")
            mk_badge_cls = "badge-danger" if mk_r < 140 else ("badge-warn" if mk_r < 155 else "badge-safe")
            mk_badge_txt = "🔴 大盤警戒" if mk_r < 140 else ("🟠 偏低震盪" if mk_r < 155 else "🟢 大盤健康")
            mkt_card_html = f"""
              <div class="official-card {mk_border}">
                <div class="o-label"><span>大盤整體融資維持率</span><span class="badge {mk_badge_cls}">{mk_badge_txt}</span></div>
                <div class="o-val {mk_tcls}">{mk_r:.2f}%</div>
                <div class="o-sub">{mkt_maint['date']} · 融資增減 {mkt_maint['change_yi']} 億</div>
              </div>
            """
        else:
            mkt_card_html = ""

        st.markdown(
            f"""
            <div class="official-grid">
              <div class="official-card {m_border}">
                <div class="o-label"><span>個股整體融資維持率</span><span class="badge {m_badge_cls}">{m_badge_txt}</span></div>
                <div class="o-val {m_tcls}">{m_pct:.1f}%</div>
                <div class="o-sub">融資平均成本約 {m_cost:,.1f} 元</div>
              </div>
              <div class="official-card {d_border}">
                <div class="o-label"><span>全體融資 {maint_threshold_pct}% 斷頭線</span><span>近 {m_days} 日滾動</span></div>
                <div class="o-val {d_tcls}">{d_headline}</div>
                <div class="o-sub">整體斷頭價約 <strong>{m_call:,.1f} 元</strong></div>
              </div>
              <div class="official-card">
                <div class="o-label"><span>個股最新融資餘額</span><span>{stock_margin_stats['latest_date'].strftime('%Y/%m/%d')}</span></div>
                <div class="o-val text-sky">{m_bal:,} <span style="font-size:0.95rem;color:#94a3b8;">張</span></div>
                <div class="o-sub">融資使用率：{m_usage:.2f}%</div>
              </div>
              {mkt_card_html}
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.warning("目前無法抓取該股的融資買賣歷史明細（可能無信用交易資格或雲端連線受限）。")

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # -----------------------------------------------------------------------------
    # Section 1B (High Accuracy): Pure-Margin FIFO Call Price Distribution Wall
    # -----------------------------------------------------------------------------
    if stock_margin_stats and not stock_margin_stats["true_wall_df"].empty:
        uw_lots = stock_margin_stats["underwater_lots"]
        uw_pct = stock_margin_stats["underwater_pct"]
        f_drop = stock_margin_stats["first_drop_pct"]
        p_drop = stock_margin_stats["peak_drop_pct"]

        uw_border = "border-danger" if uw_pct >= 20 else ("border-warn" if uw_pct > 0 else "border-safe")
        uw_tcls = "text-danger" if uw_pct >= 20 else ("text-warn" if uw_pct > 0 else "text-safe")
        f_border = "border-danger" if f_drop >= 0 else ("border-warn" if f_drop > -8 else "border-safe")
        f_tcls = "text-danger" if f_drop >= 0 else ("text-warn" if f_drop > -8 else "text-safe")
        p_border = "border-danger" if p_drop >= 0 else ("border-warn" if p_drop > -8 else "border-safe")
        p_tcls = "text-danger" if p_drop >= 0 else ("text-warn" if p_drop > -8 else "text-safe")

        f_head = f"已破線 {f_drop:.1f}%" if f_drop >= 0 else f"再跌 {abs(f_drop):.1f}%"
        p_head = f"已觸發（破線 {p_drop:.1f}%）" if p_drop >= 0 else f"再跌 {abs(p_drop):.1f}%"

        st.subheader(f"🧱 純融資分批斷頭水位牆（{exit_mode_label.split('（')[0]} × 官方 VWAP）")
        st.caption(
            f"完全排除現股、外資與投信雜訊：依近 {len(stock_margin_stats['history_df'])} 個交易日真實融資買賣與現償滾動推估剩餘融資分批成本，"
            "對齊每日官方融資餘額。"
        )
        st.markdown(
            f"""
            <div class="official-grid">
              <div class="official-card {uw_border}">
                <div class="o-label"><span>目前已破 {maint_threshold_pct}% 融資比例</span><span>純融資推估</span></div>
                <div class="o-val {uw_tcls}">{uw_pct:.1f}%</div>
                <div class="o-sub">約 <strong>{uw_lots:,} 張</strong> 處於追繳線下方</div>
              </div>
              <div class="official-card {f_border}">
                <div class="o-label"><span>① 首波高檔融資斷頭點</span><span>最高成本區</span></div>
                <div class="o-val {f_tcls}">{f_head}</div>
                <div class="o-sub">首波觸發價約 <strong>{stock_margin_stats['first_call_price']:,.1f} 元</strong></div>
              </div>
              <div class="official-card {p_border}">
                <div class="o-label"><span>② 最大融資斷頭賣壓帶</span><span>主力籌碼集中區</span></div>
                <div class="o-val {p_tcls}">{p_head}</div>
                <div class="o-sub">壓力帶 <strong>{html.escape(stock_margin_stats['peak_label'])}</strong> · 約 <strong>{stock_margin_stats['peak_lots']:,} 張</strong></div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        twall = stock_margin_stats["true_wall_df"]
        fig_tw = px.bar(
            twall,
            x="剩餘融資張數",
            y="價位區間",
            orientation="h",
            color="風險等級",
            text="剩餘融資張數",
            color_discrete_map={
                "已破斷頭線": "#f43f5e",
                "高危警戒": "#f59e0b",
                "安全緩衝": "#10b981",
            },
        )
        fig_tw.update_traces(texttemplate="%{text:,} 張", textposition="outside", cliponaxis=False)
        fig_tw.update_layout(
            height=320,
            margin=dict(l=6, r=62, t=38, b=10),
            dragmode=False,
            legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0, title=""),
            xaxis=dict(fixedrange=True, title="剩餘融資籌碼 (張)"),
            yaxis=dict(fixedrange=True, title="", categoryorder="array", categoryarray=twall["價位區間"].tolist()),
        )
        st.plotly_chart(fig_tw, use_container_width=True, config=PLOTLY_MOBILE_CONFIG)

    # -----------------------------------------------------------------------------
    # Section 2 (Optional Collapsed Reference): Broker Branch Cost Reference
    # -----------------------------------------------------------------------------
    with st.expander("🏦 展開輔助參考：主力分點成本壓力帶（含現股與法人，非純融資）", expanded=False):

        if branch_error_msg or not methods_calc:
            st.error(branch_error_msg or "目前查無真實分點資料，請稍後重試或改用本機網路執行 `streamlit run app.py`。")
        else:
            st.caption("提醒：分點買賣超包含現股與法人部位，僅供輔助觀察主力成本壓力帶；實際融資斷頭水位請以上方「個股真實融資維持率」為主。")
            cols = st.columns(len(methods_calc))
            for col, (label, (_, summary, rng_str)) in zip(cols, methods_calc.items()):
                with col:
                    st.markdown(render_risk_card(label, rng_str, summary), unsafe_allow_html=True)

            st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

            st.subheader("📉 下跌斷頭水位圖與分點明細")
            tabs = st.tabs(list(methods_calc.keys()))
            for tab, (label, (calc_df, summary, rng_str)) in zip(tabs, methods_calc.items()):
                with tab:
                    if calc_df.empty or not summary or summary["wall_df"].empty:
                        st.info("此區間查無淨買超分點資料。")
                        continue

                    wall_df = summary["wall_df"]
                    st.caption(f"{label}（{rng_str}）— 各價位斷頭賣壓張數（由高價往下排列）")
                    fig = px.bar(
                        wall_df,
                        x="潛在斷頭張數",
                        y="價位區間",
                        orientation="h",
                        color="風險等級",
                        text="潛在斷頭張數",
                        color_discrete_map={
                            "已觸發斷頭": "#f43f5e",
                            "高危警戒": "#f59e0b",
                            "安全緩衝": "#10b981",
                        },
                    )
                    fig.update_traces(texttemplate="%{text:,} 張", textposition="outside", cliponaxis=False)
                    fig.update_layout(
                        height=320,
                        margin=dict(l=6, r=58, t=38, b=10),
                        dragmode=False,
                        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0, title=""),
                        xaxis=dict(fixedrange=True, title="潛在斷頭賣壓 (張)"),
                        yaxis=dict(fixedrange=True, title=""),
                    )
                    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_MOBILE_CONFIG)

                    st.dataframe(calc_df, use_container_width=True, hide_index=True)

            if len(methods_calc) > 1:
                with st.expander("📋 展開：各分點三種基準斷頭價並排對照表", expanded=False):
                    merged_df: Optional[pd.DataFrame] = None
                    for label, (calc_df, _, _) in methods_calc.items():
                        if calc_df.empty:
                            continue
                        sub = calc_df[["分點名稱", "淨買超(張)", "斷頭價位(元)", "距斷頭跌幅(%)"]].rename(
                            columns={
                                "淨買超(張)": f"{label}_買超(張)",
                                "斷頭價位(元)": f"{label}_斷頭價",
                                "距斷頭跌幅(%)": f"{label}_距斷頭%",
                            }
                        )
                        merged_df = sub if merged_df is None else pd.merge(merged_df, sub, on="分點名稱", how="outer")

                    if merged_df is not None and not merged_df.empty:
                        first_price_col = [c for c in merged_df.columns if c.endswith("_斷頭價")][0]
                        merged_df = merged_df.sort_values(by=first_price_col, ascending=False).reset_index(drop=True)
                        st.dataframe(merged_df, use_container_width=True, hide_index=True)


    if stock_margin_stats is not None:
        with st.expander("📈 展開：個股近期融資維持率走勢（VWAP 180 日滾動）", expanded=False):
            hist_df = stock_margin_stats["history_df"]
            fig_m = px.line(
                hist_df,
                x="日期",
                y="推估融資維持率(%)",
                markers=True,
                labels={"日期": "交易日", "推估融資維持率(%)": "推估維持率 (%)"},
            )
            fig_m.add_hline(y=maint_threshold_pct, line_dash="dash", line_color="#f43f5e", annotation_text=f"{maint_threshold_pct}% 追繳線")
            fig_m.update_layout(
                height=260,
                margin=dict(l=10, r=10, t=25, b=10),
                dragmode=False,
                xaxis=dict(fixedrange=True),
                yaxis=dict(fixedrange=True),
            )
            st.plotly_chart(fig_m, use_container_width=True, config=PLOTLY_MOBILE_CONFIG)


# -----------------------------------------------------------------------------
# Top-Level App Navigation (Integrated Margin Call Radar + NSF Tracker)
# -----------------------------------------------------------------------------
catalog = load_all_tw_stocks()
finmind_token = st.sidebar.text_input(
    "🔑 FinMind API Token（選填，國安基金雲端備援）",
    type="password",
    value="",
)

main_tab_margin, main_tab_nsf = st.tabs(["📡 融資維持率與斷頭雷達", "🛡️ 國安基金追蹤"])

with main_tab_margin:
    render_margin_radar_tab(catalog)

with main_tab_nsf:
    render_nsf_tracker_tab(catalog, finmind_token)