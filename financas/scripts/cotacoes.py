"""Busca cotações (IBM, USD/BRL, BTC/USD) no Yahoo Finance e grava quotes.json.
Roda via GitHub Actions; o site lê esse arquivo para a cotação da IBM."""
import json, urllib.request, datetime

def yahoo(sym):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1d&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    m = json.load(urllib.request.urlopen(req, timeout=20))["chart"]["result"][0]["meta"]
    return {"price": m["regularMarketPrice"], "prevClose": m.get("chartPreviousClose") or m.get("previousClose")}

out = {"updatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat()}
for key, sym in {"ibm": "IBM", "usdbrl": "BRL=X", "btcusd": "BTC-USD"}.items():
    try:
        out[key] = yahoo(sym)
    except Exception as e:
        print("falhou", sym, e)
try:
    old = json.load(open("financas/quotes.json"))
    for k in ("ibm", "usdbrl", "btcusd"):
        out.setdefault(k, old.get(k))
except Exception:
    pass
json.dump(out, open("financas/quotes.json", "w"), indent=1)
print(out)
