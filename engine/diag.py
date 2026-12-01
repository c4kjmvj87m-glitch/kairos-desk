"""Diagnose 7 (alleen lezen): paden van de Treasury-rentebestanden na de nieuwe website."""
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def get(url, timeout=25):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"}), timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300], dict(e.headers)
    except Exception as e:
        return None, f"{type(e).__name__}: {e}", {}


print("NU", datetime.now(timezone.utc).isoformat(), flush=True)
H = "https://home.treasury.gov"
T = H + "/resource-center/data-chart-center/interest-rates"
st, page, _ = get(T + "/TextView?type=daily_treasury_yield_curve&field_tdr_date_value=2026")
src = re.findall(r"<script[^>]*\bsrc=[\"']?([^\"' >]*dfu-textview[^\"' >]*)", page)[0]
st, js, _ = get(H + src)
i = js.find("o={")
print("CONFIG:", js[i:i + 2600], flush=True)
j = js.find("async function pe(")
print("\nPE:", js[j:j + 2600], flush=True)
for m in re.finditer(r"manifest[^;]{0,200}", js):
    print("MANIFEST:", m.group(0)[:260], flush=True)
    break
slugs = sorted(set(re.findall(r'slug:"([^"]+)"', js)))
bases = sorted(set(re.findall(r'archiveBase:"([^"]+)"', js)))
keys = sorted(set(re.findall(r'key:"([^"]+)"', js)))
print("\nslugs", slugs, "bases", bases, "keys", keys, flush=True)
for sl in slugs:
    for path in (f"/current-month/{sl}/csv/current-month.csv",):
        st, body, hd = get(T + path)
        print(f"[{st}] {path} type={hd.get('Content-Type')} len={len(body)}: {body[:260]!r}", flush=True)
for b in bases:
    for yr in ("2026", "2025"):
        st, body, hd = get(f"{T}/daily-treasury-rate-archives/{b}-{yr}.csv")
        lines = body.splitlines()
        print(f"[{st}] archief {b}-{yr}.csv len={len(body)}: {lines[:2]} ... {lines[-1:]}", flush=True)
for k in keys:
    for path in (f"/api/rates/{k}/manifest.json", f"/api/rates/{k}.json", f"/api/rates/{k}/current-month.json", "/api/rates/manifest.json"):
        st, body, hd = get(H + path)
        if st == 200:
            print(f"[{st}] {path}: {body[:400]!r}", flush=True)
print("KLAAR", flush=True)
