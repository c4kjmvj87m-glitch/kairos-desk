"""Tijdelijke diagnose (alleen lezen): klopt alles rond de Fed-vergadering, de rol van de indexfutures en de jaarwissel?"""
import os, sys, json, re
from datetime import datetime, timezone, date
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
os.environ.setdefault("KAIROS_DATA_DIR", "/tmp/diag")
os.makedirs("/tmp/diag", exist_ok=True)
import desk as L  # noqa
import kairos as K  # noqa


def sect(t):
    print("\n==== " + t, flush=True)


sect("1. fed-funds-futures: bestaan en prijzen")
for s in ["ZQZ26.CBT", "ZQF27.CBT", "ZQG27.CBT", "ZQH27.CBT", "ZQJ27.CBT"]:
    try:
        q = K.ychart(s, "5d", "1d", prepost=False)
        print(s, "prijs", q["meta"].get("regularMarketPrice"), "kaarsen", len(q["bars"]), "-> implied", round(100 - q["meta"].get("regularMarketPrice"), 3))
    except Exception as e:
        print(s, "FOUT", str(e)[:150])

sect("2. NY Fed en FOMC-kalender")
print(L.fetch("https://markets.newyorkfed.org/api/rates/unsecured/effr/last/1.json")[:500])
page = L.fetch("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", timeout=30)
for y in (2026, 2027, 2028):
    i = page.find(f"{y} FOMC Meetings")
    print(y, "staat op de pagina:", i >= 0)
    if i >= 0:
        seg = page[i:i + 30000]
        j = seg.find("FOMC Meetings", 40)
        seg = seg[:j] if j > 0 else seg
        print("   ", re.findall(r'fomc-meeting__month[^>]*><strong>([A-Za-z/]+)</strong></div>\s*<div class="fomc-meeting__date[^>]*>([^<]+)</div>', seg))

sect("3. fed_block() met nagemaakte tijd (echte bronnen)")
REAL = L.NOW
for t in ["2026-12-09T12:15:00Z", "2026-12-09T21:15:00Z", "2026-12-10T06:15:00Z", "2026-12-11T21:15:00Z", "2027-01-04T06:15:00Z"]:
    K.NOW = L.NOW = datetime.fromisoformat(t.replace("Z", "+00:00"))
    try:
        o = K.fed_block()
        print(t, {k: o[k] for k in ("meeting", "hike", "hold", "cut", "rate", "src", "effr", "post", "prev")})
    except Exception as e:
        print(t, "FOUT", str(e)[:200])
K.NOW = L.NOW = REAL
print("echt nu:", {k: v for k, v in K.fed_block().items() if k in ("meeting", "hike", "hold", "cut", "rate", "effr", "post", "prev")})

sect("4. indexfutures: huidig contract en het volgende (rol op 10 dec)")
orig = K.index_contract
for key in ("US500", "US100"):
    cash, root, exch = K.INDEX[key]
    now_c = orig(root, exch)
    nxt_c = f"{root}H27.{exch}"
    for label, sym in (("nu", now_c), ("volgend", nxt_c)):
        try:
            K.index_contract = lambda r_, e_, now=None, _s=sym: _s
            S = K.index_series(key)
            lv = K.build_levels(S)
            h1, m15 = S.get("h1") or [], S.get("m15") or []
            span = lambda b: (datetime.fromtimestamp(b[0]["t"], timezone.utc).strftime("%d-%m %H:%M") + " .. " + datetime.fromtimestamp(b[-1]["t"], timezone.utc).strftime("%d-%m %H:%M")) if b else "-"
            vol = lambda b: sum(x.get("v") or 0 for x in b[-48:])
            print(f"{key} {label} {sym}: px {S['px']:.2f} basis {S['basis']} | h1 {len(h1)} kaarsen {span(h1)} vol48 {vol(h1)} | m15 {len(m15)} kaarsen {span(m15)} | dagen {len(S.get('days') or [])}")
            print("     niveaus:", [(round(x.get('lo', x.get('p')), 1), x.get('kind')) for x in lv][:6])
            print("     trend:", K.htf_facts(S))
        except Exception as e:
            print(key, label, sym, "FOUT", str(e)[:200])
K.index_contract = orig

sect("5. rente en jaarwissel")
try:
    rows = K.treasury_curve()
    print("treasury curve:", len(rows), "rijen, laatste", rows[-1])
    rr = K.treasury_real10()
    print("treasury real:", len(rr), "rijen, laatste", rr[-1])
except Exception as e:
    print("FOUT", str(e)[:200])
for yr in (2026, 2027):
    try:
        txt = L.fetch(f"{K.TSY}/daily-treasury-rate-archives/par-yield-curve-rates-{yr}.csv", timeout=30, tries=1)
        print(yr, "bestand bestaat, regels:", len(txt.splitlines()))
    except Exception as e:
        print(yr, "bestand:", str(e)[:100])

sect("6. contractkeuze rond de jaarwissel")
for t in ["2026-12-10T06:15:00Z", "2026-12-22T06:15:00Z", "2027-01-04T06:15:00Z", "2027-02-02T06:15:00Z"]:
    now = datetime.fromisoformat(t.replace("Z", "+00:00"))
    print(t, "goud", K.gold_contracts(now), "| ES", orig("ES", "CME", now), "| NQ", orig("NQ", "CME", now),
          "| CL", K.fut_candidates("CL", "NYM", 3, now), "| BZ", K.fut_candidates("BZ", "NYM", 3, now))
print("klaar")
