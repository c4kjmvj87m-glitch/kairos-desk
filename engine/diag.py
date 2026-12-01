"""Diagnose 4 (alleen lezen): rente-bronnen, futures-rollover, vertraging van Yahoo-minuutdata."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
NOW = time.time()


def get(url, timeout=25, ua=UA, extra=None):
    h = {"User-Agent": ua, "Accept": "*/*"}
    h.update(extra or {})
    t0 = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), dict(r.headers), time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300], dict(e.headers), time.time() - t0
    except Exception as e:
        return None, f"{type(e).__name__}: {e}", {}, time.time() - t0


def ts(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%a %d-%m %H:%M:%S")


print("NU", ts(NOW), flush=True)

print("\n== 1. Rente: US Treasury varianten", flush=True)
B = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates"
for name, url in [
    ("csv jaar 2026", f"{B}/daily-treasury-rates.csv/2026/all?type=daily_treasury_yield_curve&field_tdr_date_value=2026&page&_format=csv"),
    ("csv maand 202611", f"{B}/daily-treasury-rates.csv/all/202611?type=daily_treasury_yield_curve&field_tdr_date_value_month=202611&page&_format=csv"),
    ("csv maand 202612", f"{B}/daily-treasury-rates.csv/all/202612?type=daily_treasury_yield_curve&field_tdr_date_value_month=202612&page&_format=csv"),
    ("csv all/all 2026", f"{B}/daily-treasury-rates.csv/all/all?type=daily_treasury_yield_curve&field_tdr_date_value=2026&page&_format=csv"),
    ("xml jaar 2026", f"{B}/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value=2026"),
    ("xml maand 202611", f"{B}/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value_month=202611"),
    ("real csv 2026", f"{B}/daily-treasury-rates.csv/2026/all?type=daily_treasury_real_yield_curve&field_tdr_date_value=2026&page&_format=csv"),
    ("real xml 2026", f"{B}/pages/xml?data=daily_treasury_real_yield_curve&field_tdr_date_value=2026"),
    ("textview", f"{B}/TextView?type=daily_treasury_yield_curve&field_tdr_date_value=2026"),
    ("home", "https://home.treasury.gov/"),
]:
    st, body, hd, dt = get(url, timeout=30)
    print(f"[{st}] {name} ({dt:.1f}s) server={hd.get('Server')} type={hd.get('Content-Type')} len={len(body)}", flush=True)
    print("     ", body[:220].replace("\n", " | "), flush=True)
st, body, hd, dt = get(f"{B}/daily-treasury-rates.csv/2026/all?type=daily_treasury_yield_curve&field_tdr_date_value=2026&page&_format=csv",
                       ua="python-urllib/3")
print(f"[{st}] csv 2026 met andere UA: {body[:160]}", flush=True)

print("\n== 2. Rente: andere bronnen", flush=True)
st, body, hd, dt = get("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols="
                       + urllib.parse.quote("US2Y|US10Y|US10YTIP|US5YTIP|US30Y")
                       + "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1")
print(f"[{st}] CNBC ({dt:.1f}s)", flush=True)
try:
    for q in json.loads(body)["FormattedQuoteResult"]["FormattedQuote"]:
        print("   ", {k: q.get(k) for k in ("symbol", "last", "change", "change_pct", "previous_day_closing", "last_time", "name")}, flush=True)
except Exception as e:
    print("    fout", e, body[:300], flush=True)
for url in ("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFII10&cosd=2026-10-01",
            "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS2&cosd=2026-10-01"):
    st, body, hd, dt = get(url, timeout=20)
    print(f"[{st}] FRED ({dt:.1f}s): {body[-120:]}".replace("\n", " | "), flush=True)

print("\n== 3. Yahoo: contracten en rollover", flush=True)


def chart(sym, rng="10d", iv="1d"):
    st, body, hd, dt = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={rng}&interval={iv}")
    if st != 200:
        return None, f"[{st}] {body[:120]}"
    try:
        return json.loads(body)["chart"]["result"][0], None
    except Exception as e:
        return None, f"fout {e}"


for sym in ("BZ=F", "BZF27.NYM", "BZG27.NYM", "BZH27.NYM", "CL=F", "CLF27.NYM", "CLG27.NYM",
            "SI=F", "SIZ26.CMX", "SIF27.CMX", "SIH27.CMX", "HG=F", "HGZ26.CMX", "HGF27.CMX", "HGH27.CMX",
            "2YY=F", "10Y=F", "^FVX", "^TNX", "^IRX"):
    r, err = chart(sym)
    if not r:
        print(f"{sym}: {err}", flush=True)
        continue
    m = r["meta"]
    tss = r.get("timestamp") or []
    q = r["indicators"]["quote"][0]
    rows = [(datetime.fromtimestamp(t, timezone.utc).strftime("%d-%m"), q["close"][i], q["volume"][i]) for i, t in enumerate(tss)][-4:]
    print(f"{sym}: px={m.get('regularMarketPrice')} t={ts(m.get('regularMarketTime') or 0)} prevClose={m.get('previousClose')} "
          f"chartPrev={m.get('chartPreviousClose')} naam={m.get('shortName')} laatste dagen={rows}", flush=True)
    r1, err = chart(sym, "1d", "1d")
    if r1:
        m1 = r1["meta"]
        print(f"      1d-meta: prevClose={m1.get('previousClose')} chartPrev={m1.get('chartPreviousClose')} "
              f"regPrev={m1.get('regularMarketPreviousClose')}", flush=True)

print("\n== 4. Goud: vertraging minuutdata", flush=True)
for sym in ("GCG27.CMX", "GC=F", "ESZ26.CME", "^GSPC"):
    for rng in ("1d", "5d"):
        r, err = chart(sym, rng, "1m")
        if not r:
            print(f"{sym} {rng} 1m: {err}", flush=True)
            continue
        tss = r.get("timestamp") or []
        cl = r["indicators"]["quote"][0]["close"]
        last = max((t for i, t in enumerate(tss) if cl[i] is not None), default=0)
        print(f"{sym} {rng} 1m: n={len(tss)} laatste kaars {ts(last)} = {(NOW - last) / 60:.1f} min geleden; "
              f"meta t={ts(r['meta'].get('regularMarketTime') or 0)}", flush=True)
for i in range(3):
    st, body, hd, dt = get("https://forex-data-feed.swissquote.com/public-quotes/bboquotes/instrument/XAU/USD")
    try:
        feeds = json.loads(body)
        tt = max(f.get("ts") or 0 for f in feeds) / 1000
        p = feeds[0]["spreadProfilePrices"][0]
        print(f"swissquote: ts {ts(tt)} = {(time.time() - tt):.0f} s geleden; bid {p.get('bid')} ask {p.get('ask')}", flush=True)
    except Exception as e:
        print("swissquote fout", e, body[:200], flush=True)
    time.sleep(20)
print("KLAAR", flush=True)
