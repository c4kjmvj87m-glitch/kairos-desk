"""Diagnose 5 (alleen lezen): nieuwe vindplaats van de Treasury-rentedata, CNBC-rentequotes."""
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
B = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates"
for name, url in [("nominaal", f"{B}/TextView?type=daily_treasury_yield_curve&field_tdr_date_value=2026"),
                  ("nominaal maand", f"{B}/TextView?type=daily_treasury_yield_curve&field_tdr_date_value_month=202612"),
                  ("reëel", f"{B}/TextView?type=daily_treasury_real_yield_curve&field_tdr_date_value=2026")]:
    st, body, hd, dt = get(url)
    print(f"\n== [{st}] TextView {name}: {len(body)} tekens", flush=True)
    links = sorted(set(re.findall(r'(?:href|src|data-[a-z-]+)="([^"]+)"', body)))
    for l in links:
        if re.search(r"csv|xml|json|api|rates|data|\.js", l, re.I):
            print("   link:", l[:200], flush=True)
    print("   tabellen:", body.count("<table"), " rijen:", body.count("<tr"), flush=True)
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S)
    for rw in rows[:3] + rows[-3:]:
        cells = [re.sub(r"<[^>]+>|\s+", " ", c).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", rw, re.S)]
        print("   rij:", cells[:16], flush=True)
    for m in re.finditer(r"fetch\(|XMLHttpRequest|\$\.ajax|axios|/api/|\.json", body):
        print("   js:", body[max(0, m.start() - 120):m.end() + 160].replace("\n", " ")[:300], flush=True)
    i = body.find("<main")
    print("   main:", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body[i:i + 6000]))[:1200], flush=True)

print("\n== CNBC", flush=True)
for url in ["https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=US2Y%7CUS10Y%7CUS10YTIP"
            "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1",
            "https://quote.cnbc.com/quote-html-webservice/quote.htm?symbols=US2Y%7CUS10Y%7CUS10YTIP&requestMethod=quick"
            "&noform=1&realtime=1&client=flexQuote&output=json",
            "https://www.cnbc.com/quotes/US10YTIP"]:
    st, body, hd, dt = get(url)
    print(f"[{st}] {url[:90]} ({dt:.1f}s) len={len(body)}", flush=True)
    print("   ", body[:1500].replace("\n", " "), flush=True)
print("KLAAR", flush=True)
