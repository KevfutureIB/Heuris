"""Builds market.json from Yahoo Finance prices and SEC EDGAR filings. Run, then run build.py."""
from concurrent.futures import ThreadPoolExecutor
import json, pathlib, time, subprocess, datetime as dt, urllib.parse
here = pathlib.Path(__file__).parent
def get(url):
    for i in range(4):
        r = subprocess.run(["curl", "-sS", "-f", "-m", "60", "-A", "Mozilla/5.0 generic-research-client", url], capture_output=True)
        if r.returncode == 0: return json.loads(r.stdout)
        time.sleep(2 ** i)
    raise SystemExit(f"failed {url} {r.stderr[-200:]}")
def chart(sym, rng="2y"):
    r = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={rng}&interval=1d")["chart"]["result"][0]
    m, off = r["meta"], r["meta"]["gmtoffset"]
    day = lambda t: dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date().isoformat()
    s = {day(t): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}
    s[day(m["regularMarketTime"])] = m["regularMarketPrice"]
    return m, sorted(s.items()), day(m["regularMarketTime"])
def ago(s, d):
    return [c for k, c in s if k <= d][-1]
def hist(s, start):
    x = [p for p in s if p[0] >= start]; x = x[:-1][::3] + x[-1:]
    return {"d": [a for a, _ in x], "v": [round(b, 2) for _, b in x]}

today = dt.date.today(); yr = (today - dt.timedelta(365)).isoformat(); jan = f"{today.year-1}-12-31"
out = {"index": {}, "etf": {}, "stocks": {}}
IDX = ["^GSPC", "^IXIC", "^DJI", "^VIX", "^TNX", "^SOX"]
ETF = ["XLC", "XLY", "XLP", "XLE", "XLF", "XLV", "XLI", "XLK", "XLB", "XLRE", "XLU"]
T = {"NVDA": (1045810, "Semiconductors"), "AAPL": (320193, "Consumer electronics"), "MSFT": (789019, "Software"), "GOOGL": (1652044, "Internet"), "AMZN": (1018724, "Internet retail"), "OXY": (797468, "Oil and gas"), "LMT": (936468, "Defense"), "WMT": (104169, "Retail"), "JNJ": (200406, "Drugs"), "KO": (21344, "Drinks")}
SECT = {k: n for n, v in {"Information Technology": "NVDA AAPL MSFT AMD PLTR", "Communication Services": "GOOGL META NFLX", "Consumer Discretionary": "AMZN TSLA", "Energy": "SLB OXY VLO", "Industrials": "LMT RTX GE", "Consumer Staples": "WMT COST KO", "Health Care": "JNJ MRK"}.items() for k in v.split()}
pool = ThreadPoolExecutor(6)
CH = dict(zip(IDX + ETF + list(T), pool.map(chart, IDX + ETF + list(T))))
SECF = dict(zip(T, pool.map(lambda v: get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{v[0]:010d}.json"), T.values())))
for s in IDX:
    m, h, d = CH[s]; out["index"][s] = {"v": round(m["regularMarketPrice"], 2), "c": m.get("regularMarketChangePercent"), "d": d}
    if s == "^GSPC": spx = dict(h)
for e in ETF:
    m, h, d = CH[e]; p = m["regularMarketPrice"]; D = dt.date.fromisoformat(d)
    f = lambda k: round((p / ago(h, k) - 1) * 100, 2)
    out["etf"][e] = {"d": d, "w": f((D - dt.timedelta(7)).isoformat()), "m": f((D - dt.timedelta(30)).isoformat()), "ytd": f(jan), "hist": hist(h, yr)}

REV = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"]
OCF = ["NetCashProvidedByUsedInOperatingActivities"]
CAPEX = ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"]
def rows(F, tags, unit):
    best = []
    for t in tags:
        r = F.get(t, {}).get("units", {}).get(unit, [])
        if r and (not best or max(x["end"] for x in r) > max(x["end"] for x in best)): best = r
    return best
def ttm(r, shift=0):
    """Trailing twelve months: last full year plus this year to date minus last year to date."""
    P = {}
    for x in r:
        if "start" in x: P[(x["start"], x["end"])] = x["val"]
    n = lambda k: (dt.date.fromisoformat(k[1]) - dt.date.fromisoformat(k[0])).days
    if not P: return None, None
    ends = sorted({k[1] for k in P}); near = lambda a, b: abs((dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days) < 12
    back = lambda e, y=1: (dt.date.fromisoformat(e) - dt.timedelta(round(365.25 * y))).isoformat()
    end = ends[-1] if not shift else next((e for e in reversed(ends) if near(e, back(ends[-1]))), None)
    if not end: return None, None
    cur = max((k for k in P if k[1] == end), key=n)
    if n(cur) > 340: return P[cur], end
    fy = next((k for k in P if n(k) > 340 and near(k[1], cur[0])), None)
    pri = next((k for k in P if near(k[1], back(end)) and near(k[0], back(cur[0]))), None)
    return (P[fy] + P[cur] - P[pri], end) if fy and pri else (None, end)
def last(F, tags, end, unit="USD"):
    for t in tags:
        v = [x for x in F.get(t, {}).get("units", {}).get(unit, []) if x["end"] == end]
        if v: return v[-1]["val"]
def beta(h):
    d = [k for k, _ in h if k in spx][::5]; s = dict(h)
    a = [s[y] / s[x] - 1 for x, y in zip(d, d[1:])]; b = [spx[y] / spx[x] - 1 for x, y in zip(d, d[1:])]
    A, B = sum(a) / len(a), sum(b) / len(b)
    return round(sum((x - A) * (y - B) for x, y in zip(a, b)) / sum((y - B) ** 2 for y in b), 2)
for s, (cik, ind) in T.items():
    m, h, d = CH[s]; raw = SECF[s]; F = raw["facts"]["us-gaap"]
    rev, end = ttm(rows(F, REV, "USD")); prev, _ = ttm(rows(F, REV, "USD"), 1)
    ocf, oe = ttm(rows(F, OCF, "USD")); cap, ce = ttm(rows(F, CAPEX, "USD"))
    sh = max((x for x in F["WeightedAverageNumberOfDilutedSharesOutstanding"]["units"]["shares"]), key=lambda x: (x["end"], x["start"]))
    ni, _ = ttm(rows(F, ["NetIncomeLoss"], "USD"))
    c = [last(F, a, oe) for a in (["CashAndCashEquivalentsAtCarryingValue"], ["MarketableSecuritiesCurrent", "ShortTermInvestments", "DebtSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"], ["MarketableSecuritiesNoncurrent"])]
    db = [last(F, a, oe) for a in (["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations"], ["LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent", "DebtCurrent"], ["CommercialPaper", "ShortTermBorrowings"])]
    if db[0] is None: db[0] = last(F, ["DebtInstrumentCarryingAmount", "LongTermDebt"], oe); db[1] = None
    whole = last(F, ["DebtInstrumentCarryingAmount"], oe)
    if whole and db[0] is not None and whole > sum(x or 0 for x in db): db = [whole, None, None]
    tot = lambda a: sum(x or 0 for x in a) if any(x is not None for x in a) else None
    p = m["regularMarketPrice"]; tm = p * sh["val"]
    age = (dt.date.fromisoformat(d) - dt.date.fromisoformat(oe)).days
    miss = [k for k, bad in {"revenue": rev is None or end != oe, "prior revenue": not prev, "cash flow": ocf is None, "capex": cap is None or ce != oe, "cash": c[0] is None, "debt": db[0] is None, "shares": sh["end"] < oe, f"old filing {oe}": age > 130}.items() if bad]
    if miss: print("left out", s, miss); continue
    out["stocks"][s] = {"symbol": s, "name": m["longName"], "industry": ind, "currency": "USD", "asOf": d, "price": p, "change": m.get("regularMarketChangePercent"), "shares": sh["val"], "marketCap": tm, "revenue": rev, "growth": (rev / prev - 1) * 100 if rev and prev else None, "ocf": ocf, "fcf": ocf - cap if ocf is not None and cap is not None and oe == ce else None, "cash": tot(c), "debt": tot(db), "beta": beta(h), "pe": tm / ni if ni and ni > 0 else None, "hi52": m["fiftyTwoWeekHigh"], "lo52": m["fiftyTwoWeekLow"], "period": oe, "sector": SECT[s], "via": "Yahoo Finance close, SEC filings", "growthBasis": "revenue growth over the past twelve months", "basis": f"Revenue and cash flow cover the twelve months to {dt.date.fromisoformat(oe):%b %-d, %Y}, from SEC filings. Cash and debt are from the same report. Shares are the diluted average, and market value is price times those shares. Beta is measured against the S&P 500 over two years.", "sources": [{"what": "Price, 52 week range, beta inputs", "title": "Yahoo Finance, " + s, "url": f"https://finance.yahoo.com/quote/{s}"}, {"what": "Revenue, cash flow, cash, debt, shares", "title": "SEC EDGAR filings", "url": f"https://www.sec.gov/edgar/browse/?CIK={cik}"}], "hist": hist(h, yr), "cik": cik, "_": {"entity": raw["entityName"], "revEnd": end, "capEnd": ce, "shEnd": sh["end"], "cash": c, "debt": db, "ocf": ocf, "capex": cap}}
(here / "market.json").write_text(json.dumps(out))
