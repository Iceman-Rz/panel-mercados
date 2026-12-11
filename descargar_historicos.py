"""Descarga el histórico diario de TODOS los activos de la app a la carpeta historicos/.
Uso: python descargar_historicos.py   (se puede repetir: actualiza y reintenta)"""
import csv, json, os, time, urllib.parse, urllib.request
os.environ["SIN_BOT"] = "1"
import app


def bajar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def yahoo(s):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/%s?interval=1d&period1=0&period2=%d"
           % (urllib.parse.quote(s), time.time()))
    r = json.loads(bajar(url))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    filas = []
    for i, t in enumerate(r["timestamp"]):
        v = [q[k][i] for k in ("open", "high", "low", "close")]
        if None not in v:
            filas.append([t] + v + [(q.get("volume") or [0] * len(r["timestamp"]))[i] or 0])
    return filas


def binance(s):  # alternativa solo para cripto (últimos 1000 días, precio en USDT)
    url = "https://api.binance.com/api/v3/klines?interval=1d&limit=1000&symbol=" + s.replace("-USD", "USDT")
    return [[k[0] // 1000] + [float(x) for x in k[1:6]] for k in json.loads(bajar(url))]


def guardar(nombre, cabecera, filas):
    with open(app.ruta_historico(nombre), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cabecera)
        w.writerows(filas)


def main():
    os.makedirs(app.DIR_HIST, exist_ok=True)
    simbolos = [b["t"] for b in app.universo_visor("todos")]
    simbolos += [s for s, *_ in app.MACRO + app.RESUMEN] + [s for _, l in app.ECO for s, _ in l]
    simbolos = list(dict.fromkeys(simbolos))
    informe = []
    for n, s in enumerate(simbolos, 1):
        fuentes = [("Yahoo", yahoo)] + ([("Binance", binance)] if s.endswith("-USD") else [])
        for fuente, fn in fuentes:
            try:
                filas = fn(s)
                if not filas:
                    raise ValueError("vacío")
                guardar(s, ["time", "open", "high", "low", "close", "volume"], filas)
                informe.append([s, fuente, len(filas), time.strftime("%Y-%m-%d", time.gmtime(max(0, filas[0][0]))),
                                time.strftime("%Y-%m-%d", time.gmtime(filas[-1][0]))])
                break
            except Exception as e:
                error = type(e).__name__
        else:
            informe.append([s, "FALLÓ " + error, 0, "", ""])
        print(n, "/", len(simbolos), *informe[-1][:3])
        time.sleep(0.5)
    for _, lista in app.FRED:
        for spec in lista:
            s = spec[0]
            try:
                txt = bajar("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + s)
                filas = [l.split(",")[:2] for l in txt.strip().splitlines()[1:]]
                filas = [f for f in filas if f[1] not in (".", "")]
                guardar("fred_" + s, ["fecha", "valor"], filas)
                informe.append([s, "FRED", len(filas), filas[0][0], filas[-1][0]])
            except Exception as e:
                informe.append([s, "FALLÓ " + type(e).__name__, 0, "", ""])
            print(*informe[-1][:3])
    guardar("_informe", ["activo", "fuente", "registros", "desde", "hasta"], informe)
    mal = [f[0] for f in informe if not f[2]]
    print("\nDescargados:", len(informe) - len(mal), "de", len(informe))
    print("Sin datos:", ", ".join(mal) or "ninguno")


if __name__ == "__main__":
    main()
