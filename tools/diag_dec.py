"""Tijdelijke diagnose (alleen lezen): zilver en de Dow-future."""
import os, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
os.environ.setdefault("KAIROS_DATA_DIR", "/tmp/diag")
os.makedirs("/tmp/diag", exist_ok=True)
import desk as L  # noqa
import kairos as K  # noqa

NY = ZoneInfo("America/New_York")


def sect(t):
    print("\n==== " + t, flush=True)


def show(sym, hours=44, step=1):
    try:
        y = K.ychart(sym, "5d", "1h")
    except Exception as e:
        print(sym, "FOUT", str(e)[:150])
        return None
    b = y["bars"]
    print(f"{sym}: {len(b)} uurkaarsen, meta prijs {y['meta'].get('regularMarketPrice')}, chartPreviousClose {y['meta'].get('chartPreviousClose')}, "
          f"regularMarketTime {datetime.fromtimestamp(y['meta'].get('regularMarketTime') or 0, NY):%d-%m %H:%M} NY")
    for x in b[-hours:][::step]:
        t = datetime.fromtimestamp(x["t"], NY)
        print(f"   {t:%a %d-%m %H:%M} NY  o {x['o']:.3f} h {x['h']:.3f} l {x['l']:.3f} c {x['c']:.3f} v {x.get('v')}")
    days = K.day_candles(b) if b else []
    print("   dagen (17:00-17:00 NY):", [(d["d"], round(d["c"], 3)) for d in days[-4:]])
    return y


sect("zilver: spot (Yahoo XAGUSD=X), contracten SIH27 en SIZ26, Swissquote")
for s in ("XAGUSD=X", "SIH27.CMX", "SIZ26.CMX"):
    show(s, hours=30, step=2)
    print()
try:
    print("Swissquote XAG:", L.spot_quote("XAG"))
    print("Swissquote XAU:", L.spot_quote("XAU"))
except Exception as e:
    print("spot FOUT", e)

sect("goud ter controle: spot (Yahoo XAUUSD=X) en GCG27")
for s in ("XAUUSD=X", "GCG27.CMX"):
    show(s, hours=30, step=3)
    print()

sect("dagbalken van zilver (1d) volgens Yahoo")
for s in ("SIH27.CMX", "SIZ26.CMX", "XAGUSD=X"):
    try:
        y = K.ychart(s, "1mo", "1d", False)
        print(s, [(datetime.fromtimestamp(b["t"], NY).strftime("%d-%m %H:%M"), round(b["c"], 3)) for b in y["bars"][-5:]], "prev", y["meta"].get("chartPreviousClose"))
        q = K.quote_from(y, futures=True)
        print("   quote_from:", round(q["px"], 3), "prev", q["prev"], "chg%", round(q["chgPct"], 3) if q["chgPct"] is not None else None)
    except Exception as e:
        print(s, "FOUT", str(e)[:150])

sect("Dow-future: huidig en volgend contract")
for sym in ("YMZ26.CBT", "YMH27.CBT"):
    try:
        y = K.ychart(sym, "5d", "1h")
        print(sym, "uurkaarsen", len(y["bars"]), "laatste", round(y["bars"][-1]["c"], 1), "vol48", sum(x.get("v") or 0 for x in y["bars"][-48:]))
    except Exception as e:
        print(sym, "FOUT", str(e)[:150])
print("klaar")
