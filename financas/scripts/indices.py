"""Histórico diário de índices públicos (CDI, dólar, Ibovespa, S&P 500, Bitcoin e ações) desde 2017.
Grava indices.json, usado pela aba Investimentos. Só dados de mercado, nada pessoal.
Roda na Action de cotações e só baixa de novo se o arquivo tiver mais de 20 horas."""
import json, sys, time, urllib.request, datetime as dt

OUT = "financas/indices.json"
INI = dt.date(2017, 1, 1)
AGORA = dt.datetime.now(dt.timezone.utc)
SYMS = {"usd": "BRL=X", "ibov": "^BVSP", "sp500": "^SP500TR", "btc": "BTC-USD",
        "ibm": "IBM", "vt": "VT", "nvda": "NVDA", "tflo": "TFLO"}

def baixa(url):
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            return json.load(urllib.request.urlopen(req, timeout=40))
        except Exception as e:
            print("tentativa", i + 1, url[:70], e); time.sleep(5 * (i + 1))
    raise RuntimeError(url)

def yahoo(sym):
    p1 = int(dt.datetime(2016, 12, 20, tzinfo=dt.timezone.utc).timestamp())
    r = baixa(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}?period1={p1}&period2={int(AGORA.timestamp())}&interval=1d")["chart"]["result"][0]
    gmt = r["meta"].get("gmtoffset", 0)
    # preço de tela (sem ajustar dividendos): é o que multiplica a quantidade de ações
    return {(dt.datetime.fromtimestamp(t + gmt, dt.timezone.utc)).date(): c
            for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}

def cdi():
    s = {}
    for a in range(INI.year, AGORA.year + 1):
        for x in baixa(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial=01/01/{a}&dataFinal=31/12/{a}"):
            d, m, y = map(int, x["data"].split("/")); s[dt.date(y, m, d)] = float(x["valor"])
    return s

def main():
    try:
        old = json.load(open(OUT))
        if (AGORA - dt.datetime.fromisoformat(old["updatedAt"])).total_seconds() < 20 * 3600 and "--force" not in sys.argv:
            return print("indices.json ainda é recente")
    except FileNotFoundError:
        pass
    taxa = cdi()
    series = {k: yahoo(v) for k, v in SYMS.items()}
    fim = AGORA.date()
    dias = [INI + dt.timedelta(n) for n in range((fim - INI).days + 1)]
    dias = [d for d in dias if d.weekday() < 5]
    out = {"updatedAt": AGORA.isoformat(), "datas": [d.isoformat() for d in dias],
           "cdiAte": max(taxa).isoformat(), "cdi": []}
    f = 100.0
    for d in dias:   # índice no fechamento do dia
        if d in taxa: f *= 1 + taxa[d] / 100
        out["cdi"].append(round(f, 4))
    for k, s in series.items():
        ord_ = sorted(s); i = -1; v = []
        for d in dias:
            while i + 1 < len(ord_) and ord_[i + 1] <= d: i += 1
            v.append(None if i < 0 else float(f"{s[ord_[i]]:.6g}"))
        out[k] = v
        print(k, len(s), v[0], v[-1])
    json.dump(out, open(OUT, "w"), separators=(",", ":"))
    print("ok", len(dias), out["cdiAte"], out["cdi"][-1])

main()
