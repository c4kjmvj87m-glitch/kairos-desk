"""Wacht tot het geplande moment van de desk-run: 07:15, 13:15 of 22:15 (Brusselse tijd), op werkdagen.

GitHub start geplande workflows vaak 40 tot 140 minuten te laat. Daarom start de workflow 2 tot 3 uur
op voorhand, en wacht dit script tot precies het juiste moment. Kwam de start toch te laat, dan draait
de run meteen. Schrijft run=true/false en slot=<tijd> naar GITHUB_OUTPUT.
"""
import json
import os
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

BXL = ZoneInfo("Europe/Brussels")
SLOTS = [(7, 15), (13, 15), (22, 15)]
LEAD_MAX = timedelta(hours=3, minutes=40)


def out(key, val):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{key}={val}\n")
    print(f"{key}={val}")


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
        time.sleep(wait)
    else:
        print(f"Gestart om {now:%H:%M}, {-wait / 60:.0f} minuten na {slot:%H:%M}: meteen draaien als dat slot nog niet gedaan is.")
    out("slot", slot.isoformat())
    out("run", "true")


if __name__ == "__main__":
    main()
