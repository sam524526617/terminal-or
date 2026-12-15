"""Diagnostic PPI : que dit le flux ForexFactory, et qu'affiche le terminal en ligne ?"""
import json, re, urllib.request

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")

print("=== FLUX FOREXFACTORY (thisweek) ===")
try:
    d = json.loads(get("https://nfs.faireconomy.media/ff_calendar_thisweek.json"))
    print("événements:", len(d))
    for e in d:
        t = e.get("title", "")
        if re.search(r"ppi|producer", t, re.I):
            print(f"- {e.get('date')} | {t} | impact={e.get('impact')} | "
                  f"actual={e.get('actual')!r} forecast={e.get('forecast')!r} previous={e.get('previous')!r}")
except Exception as ex:
    print("ERR flux:", type(ex).__name__, ex)

print("\n=== PAGE EN LIGNE (agenda) ===")
try:
    page = get("https://sam524526617.github.io/terminal-or/?t=1")
    txt = re.sub(r"<[^>]+>", " ", page)
    # lignes de l'agenda contenant PPI
    for m in re.finditer(r"ppi|prix à la production", page, re.I):
        bout = re.sub(r"<[^>]+>", " ", page[max(0, m.start()-350):m.start()+120])
        bout = re.sub(r"\s+", " ", bout).strip()
        print("…", bout[-220:])
        break
    else:
        print("aucune mention de PPI dans la page")
    # bandeau prochaine annonce / dernier chiffre
    b = re.search(r"Prix à la production.{0,200}", txt)
    print("\ncontexte:", re.sub(r"\s+", " ", b.group(0)).strip() if b else "—")
except Exception as ex:
    print("ERR page:", type(ex).__name__, ex)
