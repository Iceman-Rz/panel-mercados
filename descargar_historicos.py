"""Descarga el histórico de TODOS los activos de la app (mapas y gráficos) en todas las
temporalidades a la carpeta historicos/. Se puede repetir: omite lo que ya se bajó hoy.
Uso: python descargar_historicos.py [--forzar]"""
import csv, json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
os.environ["SIN_BOT"] = "1"
import app

# intervalo de Yahoo -> alcance máximo que Yahoo ofrece
INTERVALOS = {"1d": "max", "1wk": "max", "1mo": "max", "60m": "730d", "30m": "60d", "15m": "60d",
              "5m": "60d", "2m": "60d", "1m": "7d"}
FORZAR = "--forzar" in sys.argv


def bajar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def yahoo(s, intervalo, alcance):
    tramo = "period1=0&period2=%d" % time.time() if alcance == "max" else "range=" + alcance
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?interval=%s&%s" % (urllib.parse.quote(s), intervalo, tramo)
    r = json.loads(bajar(url))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    vol = q.get("volume") or [0] * len(r["timestamp"])
    filas = []
    for i, t in enumerate(r["timestamp"]):
        v = [q[k][i] for k in ("open", "high", "low", "close")]
        if None not in v:
            filas.append([t] + v + [vol[i] or 0])
    return filas


def binance(s):  # alternativa solo para cripto, diario (últimos 1000 días, en USDT)
    url = "https://api.binance.com/api/v3/klines?interval=1d&limit=1000&symbol=" + s.replace("-USD", "USDT")
    return [[k[0] // 1000] + [float(x) for x in k[1:6]] for k in json.loads(bajar(url))]


def guardar(ruta, cabecera, filas):
    with open(ruta, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cabecera)
        w.writerows(filas)


def tarea(par):
    s, iv = par
    ruta = app.ruta_historico(s, iv)
    if not FORZAR and os.path.exists(ruta) and time.time() - os.path.getmtime(ruta) < 12 * 3600:
        return [s, iv, "ya estaba", 0, "", ""]
    fuentes = [("Yahoo", lambda: yahoo(s, iv, INTERVALOS[iv]))]
    if iv == "1d" and s.endswith("-USD"):
        fuentes.append(("Binance", lambda: binance(s)))
    error = ""
    for nombre, fn in fuentes:
        try:
            filas = fn()
            if not filas:
                raise ValueError("vacío")
            guardar(ruta, ["time", "open", "high", "low", "close", "volume"], filas)
            f = lambda t: time.strftime("%Y-%m-%d", time.gmtime(max(0, t)))
            time.sleep(0.2)
            return [s, iv, nombre, len(filas), f(filas[0][0]), f(filas[-1][0])]
        except Exception as e:
            error = type(e).__name__
    time.sleep(0.2)
    return [s, iv, "FALLÓ " + error, 0, "", ""]


def simbolos_de_la_app():
    s = [b["t"] for b in app.universo_visor("todos")]
    for tipo in ("sp500", "ndx100", "dow30", "r1000", "r2000", "mundo", "etfs", "cripto", "futuros", "temas"):
        s += [f["t"] for f in app.universo_mapa(tipo)[0]]
    s += [x[0] for x in app.MACRO + app.RESUMEN] + [x[0] for _, l in app.ECO for x in l]
    return list(dict.fromkeys(s))


def main():
    os.makedirs(app.DIR_HIST, exist_ok=True)
    simbolos = simbolos_de_la_app()
    pares = [(s, iv) for s in simbolos for iv in INTERVALOS]
    print(len(simbolos), "activos x", len(INTERVALOS), "temporalidades =", len(pares), "descargas")
    informe = []
    with ThreadPoolExecutor(4) as ex:
        for n, fila in enumerate(ex.map(tarea, pares), 1):
            informe.append(fila)
            if n % 50 == 0 or "FALL" in fila[2]:
                print(n, "/", len(pares), *fila[:3])
    for _, lista in app.FRED:
        for spec in lista:
            s = spec[0]
            try:
                filas = [l.split(",")[:2] for l in bajar("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + s).strip().splitlines()[1:]]
                filas = [f for f in filas if f[1] not in (".", "")]
                guardar(app.ruta_historico("fred_" + s), ["fecha", "valor"], filas)
                informe.append([s, "fred", "FRED", len(filas), filas[0][0], filas[-1][0]])
            except Exception as e:
                informe.append([s, "fred", "FALLÓ " + type(e).__name__, 0, "", ""])
    guardar(app.ruta_historico("_informe_v2"), ["activo", "temporalidad", "fuente", "registros", "desde", "hasta"], informe)
    mal = [f for f in informe if "FALL" in f[2]]
    print("\nListo. Descargas correctas:", len(informe) - len(mal), "de", len(informe))
    print("Fallidas (muchas son normales, p. ej. el mercado no ofrece minutos de ese activo):", len(mal))


if __name__ == "__main__":
    main()
