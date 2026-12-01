"""Wacht tot het geplande moment van de desk-run: 07:15, 13:15 of 22:15 (Brusselse tijd), op werkdagen.

GitHub start geplande workflows vaak 40 tot 140 minuten te laat. Daarom start de workflow 2 tot 3 uur
op voorhand, en wacht dit script tot precies het juiste moment. Kwam de start toch te laat, dan draait
de run meteen. Schrijft run=true/false en slot=<tijd> naar GITHUB_OUTPUT.

De laatste 20 minuten van het wachten noteert het om de 30 seconden de spotprijs van goud (Swissquote).
Yahoo geeft de goud-future ongeveer 10 minuten te laat; met deze metingen kan de desk-run het verschil
future-spot toch op hetzelfde moment meten (zie gold_basis in kairos.py).
"""
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

BXL = ZoneInfo("Europe/Brussels")
SLOTS = [(7, 15), (13, 15), (22, 15)]
LEAD_MAX = timedelta(hours=3, minutes=40)
SAMPLE = timedelta(minutes=20)
SPOT_FILE = os.path.join(os.environ.get("RUNNER_TEMP") or "/tmp", "kairos_spot.json")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def out(key, val):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{key}={val}\n")
    print(f"{key}={val}")


def spot_mid():
    """Spotprijs van goud nu: midden van bied en laat bij de krapste spread, met het tijdstip van de koers."""
    req = urllib.request.Request("https://forex-data-feed.swissquote.com/public-quotes/bboquotes/instrument/XAU/USD",
                                 headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=10) as r:
        feeds = json.loads(r.read().decode("utf-8"))
    best = None
    for feed in feeds if isinstance(feeds, list) else []:
        for pr in feed.get("spreadProfilePrices") or []:
            b, a = pr.get("bid"), pr.get("ask")
            if isinstance(b, (int, float)) and isinstance(a, (int, float)) and 0 < b <= a and isinstance(feed.get("ts"), (int, float)):
                if best is None or a - b < best[1] - best[0]:
                    best = (b, a, feed["ts"])
    return {"t": best[2] / 1000, "p": (best[0] + best[1]) / 2} if best else None


def sample_until(slot):
    rows = []
    while datetime.now(BXL) < slot:
        try:
            s = spot_mid()
            if s and (not rows or s["t"] != rows[-1]["t"]):
                rows.append(s)
                with open(SPOT_FILE, "w", encoding="utf-8") as fh:
                    json.dump(rows, fh)
        except Exception as e:  # een gemiste meting is geen probleem
            print(f"spotprijs: {str(e)[:120]}", flush=True)
        time.sleep(max(0.0, min(30.0, (slot - datetime.now(BXL)).total_seconds())))
    print(f"{len(rows)} spotprijzen van goud genoteerd.", flush=True)


def main():
    now = datetime.now(BXL)
    if os.environ.get("GITHUB_EVENT_NAME") != "schedule":
        print("Handmatig gestart: geen wachttijd.")
        out("slot", "")
        out("run", "true")
        return
    slots = [now.replace(hour=h, minute=m, second=0, microsecond=0) for h, m in SLOTS]
    ahead = [s for s in slots if s > now]
    behind = [s for s in slots if s <= now]
    asof = None
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "desk.json"), encoding="utf-8") as fh:
            asof = datetime.fromisoformat(json.load(fh)["asof"].replace("Z", "+00:00"))
    except Exception:
        pass
    missed = [s for s in behind if now - s <= timedelta(hours=5) and (asof is None or asof < s - timedelta(minutes=20))]
    if missed:
        slot = missed[-1]  # een eerder slot van vandaag is niet gedaan: eerst dat, meteen
    elif ahead and ahead[0] - now <= LEAD_MAX:
        slot = ahead[0]
    elif behind:
        slot = behind[-1]
    else:
        print("Geen tijdslot in de buurt.")
        out("run", "false")
        return
    wait = (slot - now).total_seconds()
    if wait > 0:
        print(f"Gestart om {now:%H:%M}. Wacht {wait / 60:.0f} minuten tot {slot:%H:%M}.", flush=True)
        quiet = (slot - SAMPLE - datetime.now(BXL)).total_seconds()
        if quiet > 0:
            time.sleep(quiet)
        sample_until(slot)
    else:
        print(f"Gestart om {now:%H:%M}, {-wait / 60:.0f} minuten na {slot:%H:%M}: meteen draaien als dat slot nog niet gedaan is.")
    out("slot", slot.isoformat())
    out("run", "true")


if __name__ == "__main__":
    main()
