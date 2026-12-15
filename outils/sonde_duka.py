import requests, time
for url in ("https://datafeed.dukascopy.com/datafeed/XAUUSD/2026/10/01/BID_candles_min_1.bi5",
            "https://www.dukascopy.com/", "https://datafeed.dukascopy.com/"):
    for essai in range(2):
        t = time.time()
        try:
            r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            print(url, "->", r.status_code, len(r.content), "octets", f"{time.time()-t:.1f}s")
        except Exception as e:
            print(url, "-> ERR", type(e).__name__, str(e)[:90], f"{time.time()-t:.1f}s")
