"""Diagnose 6 (alleen lezen): de nieuwe rente-API van de Treasury, en rentegeschiedenis bij CNBC."""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def get(url, timeout=25):
    t0 = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"}), timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), dict(r.headers), time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300], dict(e.headers), time.time() - t0
    except Exception as e:
        return None, f"{type(e).__name__}: {e}", {}, time.time() - t0


print("NU", datetime.now(timezone.utc).isoformat(), flush=True)
H = "https://home.treasury.gov"
st, page, hd, dt = get(f"{H}/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve&field_tdr_date_value=2026")
srcs = re.findall(r"<script[^>]*\bsrc=[\"']?([^\"' >]+)", page)
print("scripts:", srcs, flush=True)
for m in re.finditer(r"dfu-textview[a-z-]*=[^ >]+", page):
    print("   attr:", m.group(0)[:300], flush=True)
inline = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", page, re.S)
for s in inline:
    if re.search(r"api|rates|textview", s, re.I):
        print("   inline:", s[:600].replace("\n", " "), flush=True)
for s in srcs:
    url = s if s.startswith("http") else H + (s if s.startswith("/") else "/" + s)
    if "treasury.gov" not in url:
        continue
    st, js, hd, dt = get(url)
    print(f"[{st}] {url} {len(js)} tekens", flush=True)
    for m in re.finditer(r"apiBase|api-base|textviewApi|/api/|field_tdr|_format|\.csv|xml\?", js):
        print("   ", js[max(0, m.start() - 200):m.end() + 250].replace("\n", " "), flush=True)

print("\n== API-gokken", flush=True)
for q in ["/api/rates?type=daily_treasury_yield_curve&field_tdr_date_value=2026",
          "/api/rates?type=daily_treasury_yield_curve&field_tdr_date_value_month=202611",
          "/api/rates/daily_treasury_yield_curve?field_tdr_date_value=2026",
          "/api/rates/daily_treasury_yield_curve/2026",
          "/api/rates?data=daily_treasury_yield_curve&field_tdr_date_value=2026",
          "/api/rates?type=daily_treasury_real_yield_curve&field_tdr_date_value=2026",
          "/api/rates"]:
    st, body, hd, dt = get(H + q)
    print(f"[{st}] {q} type={hd.get('Content-Type')} len={len(body)}: {body[:300]}".replace("\n", " "), flush=True)

print("\n== CNBC-geschiedenis", flush=True)
for url in ["https://ts-api.cnbc.com/harmony/app/bars/US10YTIP/1D/20261101000000/20261201235959/adjusted/EST5EDT.json",
            "https://ts-api.cnbc.com/harmony/app/charts/1M.json?symbol=US10YTIP",
            "https://ts-api.cnbc.com/harmony/app/charts/1M.json?symbol=US2Y"]:
    st, body, hd, dt = get(url)
    print(f"[{st}] {url} ({dt:.1f}s) len={len(body)}: {body[:700]}".replace("\n", " "), flush=True)
st, body, hd, dt = get("https://quote.cnbc.com/quote-html-webservice/quote.htm?symbols=US10YTIP%7CUS5YTIP&requestMethod=quick"
                       "&noform=1&realtime=1&client=flexQuote&output=json")
try:
    for q in json.loads(body)["QuickQuoteResult"]["QuickQuote"]:
        print("   ", {k: q.get(k) for k in ("symbol", "last", "change", "previous_day_closing", "last_time", "name", "curmktstatus")}, flush=True)
except Exception as e:
    print("   fout", e, body[:300], flush=True)
print("KLAAR", flush=True)
