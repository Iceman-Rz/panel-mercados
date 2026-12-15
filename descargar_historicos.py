"""Descarga y MANTIENE ACTUALIZADO el histórico de todos los activos de la app en historicos/.

- Incremental: si ya hay archivo, solo pide lo que falta y lo fusiona (no se pierde nada).
- Acumulativo: Yahoo solo da 7 días de 1m, 60 días de 5m/15m/30m y 730 días de 60m; al repetir el
  script cada pocas horas, esas ventanas se van acumulando y el histórico crece con el tiempo.
- Seguro: escribe a un archivo temporal y lo reemplaza (nunca deja un CSV a medias) y, si la descarga
  falla, conserva lo que ya había.
Uso: python descargar_historicos.py [--forzar] [--rapido]
  --forzar  ignora la frescura y vuelve a consultar todo
  --rapido  solo los activos del Radar/Mercados (los demás de la app se omiten)"""
import csv, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
os.environ["SIN_BOT"] = "1"
import app

# intervalo de Yahoo -> alcance máximo que ofrece (primera descarga)
INTERVALOS = {"1d": "max", "1wk": "max", "1mo": "max", "60m": "730d", "30m": "60d", "15m": "60d",
              "5m": "60d", "2m": "60d", "1m": "7d"}
VENTANA = {"1m": 7, "2m": 60, "5m": 60, "15m": 60, "30m": 60, "60m": 730}      # días que Yahoo conserva
PASO = {"1m": 60, "2m": 120, "5m": 300, "15m": 900, "30m": 1800, "60m": 3600, "1d": 86400, "1wk": 604800, "1mo": 2678400}
FRESCO = {iv: (2 * 3600 if iv in VENTANA else 5 * 3600) for iv in INTERVALOS}   # no repetir antes de esto
FORZAR = "--forzar" in sys.argv
RAPIDO = "--rapido" in sys.argv
COLS = ["time", "open", "high", "low", "close", "volume"]


def bajar(url, intentos=3):
    for n in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and n < intentos - 1:
                time.sleep(2 + 4 * n)       # Yahoo limita el ritmo: esperar y reintentar
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if n < intentos - 1:
                time.sleep(2)
                continue
            raise


def yahoo(s, intervalo, alcance=None, p1=None, p2=None):
    if p1 is not None:
        tramo = "period1=%d&period2=%d" % (p1, p2)
    elif alcance == "max":
        tramo = "period1=0&period2=%d" % time.time()
    else:
        tramo = "range=" + alcance
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?interval=%s&%s" % (urllib.parse.quote(s), intervalo, tramo)
    r = json.loads(bajar(url))["chart"]["result"][0]
    marcas = r.get("timestamp") or []
    q = r["indicators"]["quote"][0]
    vol = q.get("volume") or [0] * len(marcas)
    filas = []
    for i, t in enumerate(marcas):
        v = [q[k][i] for k in ("open", "high", "low", "close")]
        if None not in v:
            filas.append([int(t)] + v + [vol[i] or 0])
    return filas


def binance(s):  # solo cripto, diario (últimos 1000 días, en USDT); respaldo si Yahoo falla
    url = "https://api.binance.com/api/v3/klines?interval=1d&limit=1000&symbol=" + s.replace("-USD", "USDT")
    return [[k[0] // 1000] + [float(x) for x in k[1:6]] for k in json.loads(bajar(url))]


def clave(iv, t):
    return t if iv in VENTANA else t // 86400   # en diario/semanal/mensual el día en curso cambia de hora


def leer(ruta):
    with open(ruta) as f:
        filas = [l.split(",") for l in f.read().split()[1:]]
    return [[int(float(x[0]))] + [float(y) for y in x[1:6]] for x in filas if len(x) >= 6]


def fusionar(previo, nuevos, iv):
    d = {clave(iv, r[0]): r for r in previo}
    for r in nuevos:
        d[clave(iv, r[0])] = r      # lo nuevo reemplaza (corrige la vela que estaba en curso)
    return [d[k] for k in sorted(d)]


def guardar(ruta, cabecera, filas):
    tmp = ruta + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cabecera)
        w.writerows(filas)
    os.replace(tmp, ruta)           # reemplazo atómico


def yahoo_inc(s, iv, previo):
    ahora = int(time.time())
    if previo:
        ult = previo[-1][0]
        ventana = VENTANA.get(iv)
        if ventana is None or ahora - ult < ventana * 86400 * 0.9:   # aún dentro de lo que Yahoo conserva
            try:
                return yahoo(s, iv, None, max(0, ult - 3 * PASO[iv]), ahora + 86400)
            except urllib.error.HTTPError as e:
                if e.code == 404:       # sin velas nuevas (mercado cerrado): no es un fallo
                    return []
                raise
    return yahoo(s, iv, INTERVALOS[iv])


def fecha(t):
    return time.strftime("%Y-%m-%d", time.gmtime(max(0, t)))


def tarea(par):
    s, iv = par
    ruta = app.ruta_historico(s, iv)
    try:
        previo = leer(ruta) if os.path.exists(ruta) else []
    except Exception:
        previo = []
    info = lambda fuente, filas: [s, iv, fuente, len(filas), fecha(filas[0][0]) if filas else "", fecha(filas[-1][0]) if filas else ""]
    if not FORZAR and previo and time.time() - os.path.getmtime(ruta) < FRESCO[iv]:
        return info("ya estaba", previo)
    nuevos, fuente, error = [], "Yahoo", ""
    try:
        nuevos = yahoo_inc(s, iv, previo)
    except Exception as e:
        error = type(e).__name__
        if iv == "1d" and s.endswith("-USD"):
            try:
                ult = previo[-1][0] if previo else -1
                nuevos = [r for r in binance(s) if r[0] > ult] if previo else binance(s)
                fuente, error = "Binance", ""
            except Exception as e2:
                error += "+Binance:" + type(e2).__name__
    time.sleep(0.2)
    if error or (not nuevos and not previo):
        return info("FALLÓ " + (error or "vacío") + (" (se conserva lo guardado)" if previo else ""), previo)
    mezcla = fusionar(previo, nuevos, iv)
    if mezcla != previo:
        guardar(ruta, COLS, mezcla)
    else:
        os.utime(ruta)              # sin cambios: marcar como revisado
    return info(fuente + (" +%d" % (len(mezcla) - len(previo)) if previo else ""), mezcla)


def simbolos_de_la_app():
    s = [b[0] for l in app.MERCADOS.values() for b in l]          # primero lo del Radar
    if RAPIDO:
        return list(dict.fromkeys(s))
    s += [b["t"] for b in app.universo_visor("todos")]
    for tipo in ("sp500", "ndx100", "dow30", "r1000", "r2000", "mundo", "etfs", "cripto", "futuros", "temas"):
        s += [f["t"] for f in app.universo_mapa(tipo)[0]]
    s += [x[0] for x in app.MACRO + app.RESUMEN] + [x[0] for _, l in app.ECO for x in l]
    return list(dict.fromkeys(s))


def main():
    t0 = time.time()
    os.makedirs(app.DIR_HIST, exist_ok=True)
    simbolos = simbolos_de_la_app()
    pares = [(s, iv) for s in simbolos for iv in INTERVALOS]
    print(len(simbolos), "activos x", len(INTERVALOS), "temporalidades =", len(pares), "consultas")
    informe = []
    with ThreadPoolExecutor(4) as ex:
        for n, fila in enumerate(ex.map(tarea, pares), 1):
            informe.append(fila)
            if n % 50 == 0 or "FALL" in fila[2]:
                print(n, "/", len(pares), *fila[:3])
    if not RAPIDO:
        for _, lista in app.FRED:
            for spec in lista:
                s = spec[0]
                try:
                    filas = [l.split(",")[:2] for l in bajar("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + s).strip().splitlines()[1:]]
                    filas = [f for f in filas if f[1] not in (".", "")]
                    if not filas:
                        raise ValueError("vacío")
                    guardar(app.ruta_historico("fred_" + s), ["fecha", "valor"], filas)
                    informe.append([s, "fred", "FRED", len(filas), filas[0][0], filas[-1][0]])
                except Exception as e:
                    informe.append([s, "fred", "FALLÓ " + type(e).__name__, 0, "", ""])
    guardar(app.ruta_historico("_informe_v2"), ["activo", "temporalidad", "fuente", "registros", "desde", "hasta"], informe)
    mal = [f for f in informe if "FALL" in f[2]]
    estado = {"actualizado": int(time.time()), "segundos": round(time.time() - t0), "consultas": len(informe),
              "correctas": len(informe) - len(mal), "fallidas": len(mal), "rapido": RAPIDO,
              "fallos": [f[:3] for f in mal[:200]]}
    tmp = os.path.join(app.DIR_HIST, "_estado.json.tmp")
    with open(tmp, "w") as f:
        json.dump(estado, f)
    os.replace(tmp, os.path.join(app.DIR_HIST, "_estado.json"))
    print("\nListo en", estado["segundos"], "s. Correctas:", estado["correctas"], "de", estado["consultas"])
    print("Fallidas (muchas son normales, p. ej. el mercado no ofrece minutos de ese activo):", estado["fallidas"])


if __name__ == "__main__":
    main()
