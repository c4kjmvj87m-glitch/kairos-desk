# KAIROS Macro Desk

Je KAIROS-desk, los van het Claude-abonnement. De pagina is een exacte kopie van de desk in Claude: dezelfde code, hetzelfde uiterlijk en dezelfde onderdelen.

- **App:** https://c4kjmvj87m-glitch.github.io/kairos-desk/ (zet hem op het beginscherm van je telefoon)
- **Verversen:** de workflow *KAIROS desk-run* draait op werkdagen om 07:15, 13:15 en 22:15 (Brusselse tijd), net als in Claude. Het scherm ververst vanzelf.
  GitHub start geplande runs vaak 1 tot 2 uur te laat. Daarom start de workflow ruim op voorhand (04:07, 10:07 en 19:07, met een reserve anderhalf uur later) en wacht `engine/wait_slot.py` tot het juiste moment.

## Hoe het werkt

| Onderdeel | Bron |
|---|---|
| Goud | spotprijs van Swissquote; kaarsen van het actiefste COMEX-contract, omgerekend naar spot. Het verschil future-spot wordt gemeten met spotprijzen van de 20 minuten voor de run (Yahoo geeft de future 10 minuten te laat) |
| S&P 500 en Nasdaq 100 | de index (Yahoo); buiten de beurstijden de future, omgerekend zoals een CFD |
| Zones en plannen | berekend uit de M15- en H1-kaarsen: basis met een sterke departure, alleen verse zones |
| Dollar, olie, zilver, koper, valuta | Yahoo Finance; olie, zilver en koper als los contract (het voorste met echt volume), zodat de dagverandering ook klopt als het contract wisselt |
| Rente (2 en 10 jaar, reëel) | live van CNBC (Tradeweb), slotstanden van het Amerikaanse ministerie van Financiën (nieuwe adressen sinds eind november 2026) |
| Fed-kans | berekend uit de fed-funds-futures, rente van de NY Fed, vergaderdata van de Fed. Na het besluit (14:00 New York) telt meteen de volgende vergadering; de NY Fed meldt de nieuwe rente pas 1 à 2 dagen later, dus het besluit wordt tot dan uit de futures afgeleid |
| Agenda | ForexFactory |
| Nieuws en stemming | Google News, CNN Fear & Greed, Stocktwits |
| Berichten op X | Claude zoekt ze op internet (4 zoekopdrachten per run) |
| Teksten, plannen, les en quiz | Claude Haiku 5.5, in hetzelfde eenvoudige Nederlands als in Claude |

**Kosten:** ongeveer € 4 per maand aan Claude-tegoed (ongeveer 6 cent per run, 3 runs per werkdag; gemeten op 5 december 2026: $ 0,063 per run). Zonder zoeken op X zet je de variabele `KAIROS_SEARCHES` op `0` (Settings → Secrets and variables → Actions → Variables). Dan kost het ongeveer € 1 per maand.

## Sleutels (Settings → Secrets and variables → Actions)

| Secret | Waarvoor |
|---|---|
| `ANTHROPIC_API_KEY` | Claude: de analyse, de teksten en het zoeken op X. **Nodig voor de AI-uitleg.** |
| `GROQ_API_KEY` | Optioneel: gratis reserve als Claude niet werkt (schrijft dan alle AI-teksten, maar zoekt niet op X). Staat nu niet ingesteld. |
| `GEMINI_API_KEY` | Optioneel: tweede gratis reserve (Google Gemini). Staat nu niet ingesteld. |

Variabelen (tab *Variables*, allemaal optioneel): `KAIROS_SEARCHES` (aantal zoekopdrachten op X, `0` = uit), `KAIROS_CLAUDE_MODEL`, `KAIROS_GEMINI_MODEL`, `KAIROS_GROQ_MODEL` (andere modelnaam als de standaard ooit wordt uitgezet).

Zet een sleutel nooit in een chat of in een bestand.

**Als het Claude-tegoed op is:** de desk blijft draaien met koersen, zones, plannen, scores, agenda en Fed-kans. Alleen de AI-uitleg ontbreekt dan; in het vak "Voor jou" op de startpagina staat dan "AI-uitleg ontbreekt deze run". Vul het tegoed aan en de volgende run is weer volledig.

## Op je toestel

- **Je naam in de begroeting:** open de app één keer met `?naam=JouwNaam` achter de link.
- **Vraag de desk:** bij je eerste vraag plak je een Claude-sleutel. Die blijft alleen op dat toestel en gaat alleen naar Claude. Je mag hiervoor een aparte sleutel maken.
- **Logboek:** je trades blijven op het toestel waar je ze invoert.
- **Voorlezen:** gebruikt de stem van je toestel.

## Bestanden

- `index.html`: de kopie van de Claude-desk, gemaakt met `tools/sync_page.py`.
- `kairos-shim.js`: vervangt wat Claude levert (database, naam, logboek, voorlezen, Vraag de desk).
- `engine/kairos.py`: de desk-run; schrijft `data/desk.json`, `data/runs.json` en `data/state.json`. `engine/desk.py` bevat de bouwstenen.

Geen financieel advies. Koersen lopen achter op je broker: controleer ze in MT5 en trade nooit zonder stop.
