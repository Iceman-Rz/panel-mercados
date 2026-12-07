# Panel de Mercados - version para celular (Termux)
# Solo necesita Flask. Datos: Yahoo Finance (gratis, algunos con retraso).
import json
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.parse
import urllib.request
from flask import Flask, jsonify, request, send_from_directory

import os
AQUI = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=None)

MERCADOS = {
    "Índices": [("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow Jones"),
                ("^GDAXI", "DAX"), ("^FTSE", "FTSE 100"), ("^N225", "Nikkei")],
    "Acciones": [("AAPL", "Apple"), ("MSFT", "Microsoft"), ("NVDA", "Nvidia"),
                 ("TSLA", "Tesla"), ("AMZN", "Amazon"), ("GOOGL", "Alphabet")],
    "Cripto": [("BTC-USD", "Bitcoin"), ("ETH-USD", "Ethereum"), ("SOL-USD", "Solana"),
               ("XRP-USD", "XRP"), ("BNB-USD", "BNB")],
    "Futuros": [("ES=F", "S&P 500 futuro"), ("NQ=F", "Nasdaq futuro"), ("GC=F", "Oro"),
                ("CL=F", "Petróleo WTI"), ("SI=F", "Plata")],
    "Forex": [("EURUSD=X", "EUR/USD"), ("GBPUSD=X", "GBP/USD"), ("USDJPY=X", "USD/JPY"),
              ("USDCOP=X", "USD/COP"), ("AUDUSD=X", "AUD/USD")],
    "Renta fija": [("^TNX", "Bono EE.UU. 10 años (rendimiento)"), ("^FVX", "Bono 5 años (rendimiento)"),
                   ("^TYX", "Bono 30 años (rendimiento)"), ("TLT", "ETF bonos largo plazo"),
                   ("IEF", "ETF bonos 7-10 años")],
    "ETF": [("SPY", "SPY (S&P 500)"), ("QQQ", "QQQ (Nasdaq 100)"), ("GLD", "GLD (Oro)"),
            ("IWM", "IWM (Small caps)"), ("XLE", "XLE (Energía)")],
}

MACRO = [
    ("^TNX", "Rendimiento bono 10 años", "Sube cuando el mercado espera tasas altas"),
    ("^IRX", "Rendimiento letra 13 semanas", "Referencia de la tasa de corto plazo"),
    ("DX-Y.NYB", "Índice del dólar (DXY)", "Dólar fuerte suele presionar a activos de riesgo"),
    ("^VIX", "Índice de miedo (VIX)", "Sobre 25-30 indica nerviosismo en el mercado"),
    ("GC=F", "Oro", "Refugio en momentos de incertidumbre"),
    ("CL=F", "Petróleo WTI", "Afecta inflación y energía"),
    ("^GSPC", "S&P 500", "Termómetro general de la bolsa"),
    ("USDCOP=X", "Dólar en pesos colombianos", "Tu referencia local"),
]

# nombre: (intervalo Yahoo, rango, agrupar de a N velas de 1 hora)
TEMPORALIDADES = {
    "M1": ("1m", "5d", 1), "M2": ("2m", "5d", 1), "M5": ("5m", "5d", 1),
    "M15": ("15m", "1mo", 1), "M30": ("30m", "1mo", 1), "H1": ("60m", "3mo", 1),
    "H4": ("60m", "6mo", 4), "D1": ("1d", "2y", 1), "S1": ("1wk", "5y", 1),
    "MES": ("1mo", "10y", 1),
}
INTRADIA = {"M1", "M2", "M5", "M15", "M30", "H1", "H4"}
_cache = {}


def _cacheado(clave, segundos, fn):
    ahora = time.time()
    if clave in _cache and ahora - _cache[clave][0] < segundos:
        return _cache[clave][1]
    valor = fn()
    _cache[clave] = (ahora, valor)
    return valor


def pedir_yahoo(simbolo, intervalo, rango):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.parse.quote(simbolo) + f"?interval={intervalo}&range={rango}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        datos = json.loads(r.read().decode("utf-8"))
    res = datos["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    vols = q.get("volume") or []
    velas = []
    for i, t in enumerate(res.get("timestamp") or []):
        o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        if None in (o, h, l, c):
            continue
        vol = vols[i] if i < len(vols) and vols[i] is not None else 0
        velas.append({"time": int(t), "open": o, "high": h, "low": l, "close": c, "volume": vol})
    return velas


def agrupar_velas(v, n):
    salida, actual, paso = [], None, 3600 * n
    for x in v:
        b = x["time"] // paso
        if actual is None or b != actual["_b"]:
            actual = {"_b": b, "time": x["time"], "open": x["open"], "high": x["high"],
                      "low": x["low"], "close": x["close"],
                      "volume": x.get("volume", 0)}
            salida.append(actual)
        else:
            actual["high"] = max(actual["high"], x["high"])
            actual["low"] = min(actual["low"], x["low"])
            actual["close"] = x["close"]
            actual["volume"] += x.get("volume", 0)
    for c in salida:
        c.pop("_b")
    return salida


def velas(simbolo, tf):
    intervalo, rango, agrupar = TEMPORALIDADES[tf]

    def pedir():
        v = pedir_yahoo(simbolo, intervalo, rango)
        return agrupar_velas(v, agrupar) if agrupar > 1 else v

    return _cacheado((simbolo, tf), 25 if tf in INTRADIA else 120, pedir)


def cierres_diarios(simbolo):
    return _cacheado((simbolo, "1d"), 120,
                     lambda: [v["close"] for v in pedir_yahoo(simbolo, "1d", "7d")])


def ema(valores, periodo):
    k = 2 / (periodo + 1)
    salida, prev = [], None
    for v in valores:
        prev = v if prev is None else v * k + prev * (1 - k)
        salida.append(prev)
    return salida


def atr(v, n=14):
    tr = []
    for i, x in enumerate(v):
        if i == 0:
            tr.append(x["high"] - x["low"])
        else:
            cp = v[i - 1]["close"]
            tr.append(max(x["high"] - x["low"], abs(x["high"] - cp), abs(x["low"] - cp)))
    ult = tr[-n:]
    return sum(ult) / len(ult) if ult else 0


def tendencia(v):
    if len(v) < 55:
        return "sin datos"
    cierres = [x["close"] for x in v]
    dif = ema(cierres, 20)[-1] - ema(cierres, 50)[-1]
    a = atr(v)
    if a == 0:
        return "sin datos"
    if abs(dif) < 0.25 * a:
        return "lateral"
    return "alcista" if dif > 0 else "bajista"


def decidir(v, tend_tf, tend_h1, tend_m15):
    precio, a = v[-1]["close"], atr(v)
    previas = v[-21:-1]
    techo = max(x["high"] for x in previas)
    piso = min(x["low"] for x in previas)
    compra = [precio > techo, tend_tf == "alcista", tend_m15 == "alcista", tend_h1 == "alcista"]
    venta = [precio < piso, tend_tf == "bajista", tend_m15 == "bajista", tend_h1 == "bajista"]
    if all(compra):
        senal, puntos = "COMPRAR", 4
        motivo = f"Rompió el techo de {techo:,.4f} con tendencia alcista alineada (temporalidad elegida, M15 y H1)."
        stop, objetivo = precio - 1.5 * a, precio + 3 * a
    elif all(venta):
        senal, puntos = "VENDER", 4
        motivo = f"Rompió el piso de {piso:,.4f} con tendencia bajista alineada (temporalidad elegida, M15 y H1)."
        stop, objetivo = precio + 1.5 * a, precio - 3 * a
    else:
        senal, stop, objetivo = "ESPERAR", None, None
        puntos = max(sum(compra), sum(venta))
        ult = v[-30:]
        rango = max(x["high"] for x in ult) - min(x["low"] for x in ult)
        if rango < 3 * a:
            motivo = (f"Consolidación: el precio se mueve entre {piso:,.4f} y {techo:,.4f}. "
                      "Aún no hay nada que hacer.")
        else:
            motivo = "Las temporalidades no están alineadas y no hay ruptura clara."
    return {"senal": senal, "puntos": puntos, "motivo": motivo, "techo": techo,
            "piso": piso, "stop": stop, "objetivo": objetivo, "atr": a}


@app.route("/")
def inicio():
    return send_from_directory(AQUI, "index.html")


@app.route("/api/mercados")
def api_mercados():
    return jsonify({m: [{"simbolo": s, "nombre": n} for s, n in lista] for m, lista in MERCADOS.items()})


@app.route("/api/analisis")
def api_analisis():
    simbolo = request.args.get("simbolo", "BTC-USD")
    tf = request.args.get("tf", "M5")
    if tf not in TEMPORALIDADES:
        tf = "M5"
    try:
        todas = {t: velas(simbolo, t) for t in {"M5", "M15", "H1", tf}}
        v = todas[tf]
        if len(v) < 55:
            return jsonify({"error": "Este activo no tiene suficientes datos ahora (¿mercado cerrado?)."})
        precio = v[-1]["close"]
        cierres = cierres_diarios(simbolo)
        cambio = (precio / cierres[-2] - 1) * 100 if len(cierres) >= 2 and cierres[-2] else None
        tends = {t: tendencia(todas[t]) for t in ("M5", "M15", "H1")}
        tend_tf = tends[tf] if tf in tends else tendencia(v)
        dec = decidir(v, tend_tf, tends["H1"], tends["M15"])
        ult = v[-288:]
        return jsonify({"precio": precio, "cambio": cambio, "tendencias": tends, "decision": dec,
                        "velas": v[-400:], "intradia": tf in INTRADIA,
                        "maximo": max(x["high"] for x in ult), "minimo": min(x["low"] for x in ult)})
    except Exception as e:
        return jsonify({"error": f"No se pudieron traer los datos: {e}"})


@app.route("/api/macro")
def api_macro():
    filas = []
    for simbolo, nombre, nota in MACRO:
        try:
            c = cierres_diarios(simbolo)
            if len(c) >= 2:
                filas.append({"nombre": nombre, "nota": nota, "valor": c[-1],
                              "cambio": (c[-1] / c[-2] - 1) * 100})
        except Exception:
            pass
    return jsonify(filas)



# ---- Mapa de calor: (simbolo, sector, tamano aproximado en miles de millones) ----
SP500 = [
    ("NVDA", "Tecnología", 4500), ("AAPL", "Tecnología", 4000), ("MSFT", "Tecnología", 3800),
    ("AVGO", "Tecnología", 1600), ("ORCL", "Tecnología", 800), ("PLTR", "Tecnología", 400),
    ("AMD", "Tecnología", 350), ("CSCO", "Tecnología", 300), ("IBM", "Tecnología", 280),
    ("MU", "Tecnología", 250), ("CRM", "Tecnología", 250), ("INTC", "Tecnología", 150),
    ("QCOM", "Tecnología", 170), ("TXN", "Tecnología", 170), ("ADBE", "Tecnología", 180),
    ("GOOGL", "Comunicación", 3600), ("META", "Comunicación", 1800), ("NFLX", "Comunicación", 500),
    ("TMUS", "Comunicación", 260), ("DIS", "Comunicación", 200), ("T", "Comunicación", 190),
    ("VZ", "Comunicación", 180),
    ("AMZN", "Consumo cíclico", 2400), ("TSLA", "Consumo cíclico", 1400), ("HD", "Consumo cíclico", 380),
    ("MCD", "Consumo cíclico", 220), ("BKNG", "Consumo cíclico", 170), ("LOW", "Consumo cíclico", 150),
    ("SBUX", "Consumo cíclico", 110), ("NKE", "Consumo cíclico", 100),
    ("WMT", "Consumo básico", 800), ("COST", "Consumo básico", 420), ("PG", "Consumo básico", 380),
    ("KO", "Consumo básico", 300), ("PM", "Consumo básico", 250), ("PEP", "Consumo básico", 200),
    ("MO", "Consumo básico", 100),
    ("BRK-B", "Finanzas", 1050), ("JPM", "Finanzas", 800), ("V", "Finanzas", 650), ("MA", "Finanzas", 520),
    ("BAC", "Finanzas", 350), ("WFC", "Finanzas", 270), ("MS", "Finanzas", 230), ("GS", "Finanzas", 220),
    ("AXP", "Finanzas", 220), ("C", "Finanzas", 190),
    ("LLY", "Salud", 900), ("JNJ", "Salud", 450), ("ABBV", "Salud", 380), ("UNH", "Salud", 300),
    ("MRK", "Salud", 250), ("ABT", "Salud", 230), ("TMO", "Salud", 200), ("ISRG", "Salud", 190),
    ("AMGN", "Salud", 160), ("PFE", "Salud", 150),
    ("GE", "Industriales", 300), ("CAT", "Industriales", 250), ("RTX", "Industriales", 230),
    ("UNP", "Industriales", 140), ("HON", "Industriales", 140), ("BA", "Industriales", 140),
    ("DE", "Industriales", 130), ("LMT", "Industriales", 110), ("UPS", "Industriales", 95),
    ("XOM", "Energía", 480), ("CVX", "Energía", 280), ("COP", "Energía", 120), ("EOG", "Energía", 70),
    ("SLB", "Energía", 60),
    ("NEE", "Servicios públicos", 150), ("SO", "Servicios públicos", 100), ("DUK", "Servicios públicos", 95),
    ("LIN", "Materiales", 220), ("SHW", "Materiales", 90), ("FCX", "Materiales", 70),
    ("PLD", "Inmobiliario", 100), ("AMT", "Inmobiliario", 90), ("EQIX", "Inmobiliario", 80),
]
CRIPTO = [
    ("BTC-USD", "Criptomonedas", 100), ("ETH-USD", "Criptomonedas", 35), ("XRP-USD", "Criptomonedas", 12),
    ("BNB-USD", "Criptomonedas", 12), ("SOL-USD", "Criptomonedas", 10), ("DOGE-USD", "Criptomonedas", 5),
    ("ADA-USD", "Criptomonedas", 4), ("TRX-USD", "Criptomonedas", 4), ("LINK-USD", "Criptomonedas", 2.5),
    ("AVAX-USD", "Criptomonedas", 2), ("DOT-USD", "Criptomonedas", 1.5), ("LTC-USD", "Criptomonedas", 1.2),
    ("BCH-USD", "Criptomonedas", 1.2), ("SHIB-USD", "Criptomonedas", 1.2),
]
RESUMEN = [
    ("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow Jones"), ("BTC-USD", "Bitcoin"),
    ("GC=F", "Oro"), ("CL=F", "Petróleo"), ("USDCOP=X", "Dólar/COP"), ("^VIX", "Miedo (VIX)"),
    ("^TNX", "Bono 10 años"),
]


def variacion(simbolo):
    try:
        c = cierres_diarios(simbolo)
        if len(c) >= 2 and c[-2]:
            return c[-1], (c[-1] / c[-2] - 1) * 100
    except Exception:
        pass
    return None, None


def precio_actual(simbolo):
    return _cacheado((simbolo, "px"), 20, lambda: pedir_yahoo(simbolo, "1d", "5d")[-1]["close"])


@app.route("/api/mapa")
def api_mapa():
    grupo = request.args.get("grupo", "sp500")
    lista = CRIPTO if grupo == "cripto" else SP500

    def pedir():
        with ThreadPoolExecutor(max_workers=10) as ex:
            res = list(ex.map(lambda x: variacion(x[0]), lista))
        return [{"t": t, "sector": sec, "peso": p, "precio": r[0], "cambio": r[1]}
                for (t, sec, p), r in zip(lista, res)]

    return jsonify(_cacheado(("mapa", grupo), 90, pedir))


@app.route("/api/resumen")
def api_resumen():
    def pedir():
        with ThreadPoolExecutor(max_workers=9) as ex:
            res = list(ex.map(lambda x: variacion(x[0]), RESUMEN))
        return [{"t": t, "nombre": n, "precio": r[0], "cambio": r[1]} for (t, n), r in zip(RESUMEN, res)]

    return jsonify(_cacheado(("resumen",), 60, pedir))


@app.route("/api/precios")
def api_precios():
    simbolos = [s for s in request.args.get("simbolos", "").split(",") if s][:20]
    salida = {}
    for s in simbolos:
        try:
            salida[s] = precio_actual(s)
        except Exception:
            salida[s] = None
    return jsonify(salida)



def precio_vivo(simbolo):
    """Ultimo precio conocido (Yahoo), con cache muy corta para el modo de segundos."""
    def pedir():
        url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
               + urllib.parse.quote(simbolo) + "?interval=1m&range=1d")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            meta = json.loads(r.read().decode("utf-8"))["chart"]["result"][0]["meta"]
        return meta.get("regularMarketPrice")
    return _cacheado((simbolo, "vivo"), 2, pedir)


@app.route("/api/precio")
def api_precio():
    simbolo = request.args.get("simbolo", "BTC-USD")
    try:
        return jsonify({"precio": precio_vivo(simbolo)})
    except Exception:
        return jsonify({"precio": None})


@app.route("/api/cotizaciones")
def api_cotizaciones():
    simbolos = [s for s in request.args.get("simbolos", "").split(",") if s][:30]
    if not simbolos:
        return jsonify({})
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(variacion, simbolos))
    return jsonify({s: {"precio": r[0], "cambio": r[1]} for s, r in zip(simbolos, res)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
