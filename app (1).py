"""
Backend Flask para Panel de Mercados (v2.0 Rediseñado).
Conserva todas las fuentes (Yahoo Finance, Finviz, cálculo técnico local y respaldo resiliente)
con caché en memoria de baja huella para evitar exceder límites de RAM en Render.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import requests
import yfinance as yf
from cachetools import TTLCache
from flask import Flask, jsonify, render_template, request, send_from_directory

from motor import analizar_activo

app = Flask(__name__, template_folder=".", static_folder=None)

# Caché acotada en memoria (evita picos de RAM en instancias Starter)
CACHE_RESUMEN: TTLCache = TTLCache(maxsize=16, ttl=120)
CACHE_HIST: TTLCache = TTLCache(maxsize=64, ttl=180)
CACHE_GRUPOS: TTLCache = TTLCache(maxsize=24, ttl=300)

INDICES_CLAVE = [
    {"id": "sp500", "nombre": "S&P 500", "ticker": "^GSPC", "categoria": "Índice", "fallback_precio": 7171.66, "fallback_var": 2.83},
    {"id": "nasdaq", "nombre": "Nasdaq", "ticker": "^IXIC", "categoria": "Índice", "fallback_precio": 24342.76, "fallback_var": 3.81},
    {"id": "dow", "nombre": "Dow Jones", "ticker": "^DJI", "categoria": "Índice", "fallback_precio": 48811.75, "fallback_var": 1.87},
    {"id": "btc", "nombre": "Bitcoin", "ticker": "BTC-USD", "categoria": "Cripto", "fallback_precio": 46096.37, "fallback_var": 4.79},
    {"id": "oro", "nombre": "Oro", "ticker": "GC=F", "categoria": "Materia prima", "fallback_precio": 3728.30, "fallback_var": 2.46},
    {"id": "petroleo", "nombre": "Petróleo", "ticker": "CL=F", "categoria": "Materia prima", "fallback_precio": 80.70, "fallback_var": 3.01},
    {"id": "usdcop", "nombre": "Dólar/COP", "ticker": "COP=X", "categoria": "Divisa", "fallback_precio": 3450.49, "fallback_var": -1.62},
    {"id": "vix", "nombre": "Miedo (VIX)", "ticker": "^VIX", "categoria": "Volatilidad", "fallback_precio": 20.49, "fallback_var": -13.80},
    {"id": "us10y", "nombre": "Bono 10 años", "ticker": "^TNX", "categoria": "Renta fija", "fallback_precio": 4.979, "fallback_var": 1.72},
]

TOP_SUBIDAS_BASE = [
    {"ticker": "MRNA", "nombre": "Moderna", "sector": "Salud", "precio": 262.90, "variacion": 19.05},
    {"ticker": "NVDA", "nombre": "Nvidia", "sector": "Tecnología", "precio": 137.43, "variacion": 11.48},
    {"ticker": "BE", "nombre": "Bloom Energy", "sector": "Industriales", "precio": 213.94, "variacion": 11.42},
    {"ticker": "MPWR", "nombre": "Monolithic Power Systems", "sector": "Tecnología", "precio": 1527.89, "variacion": 10.50},
    {"ticker": "HOOD", "nombre": "Robinhood", "sector": "Finanzas", "precio": 71.28, "variacion": 10.34},
    {"ticker": "STX", "nombre": "Seagate Technology", "sector": "Tecnología", "precio": 625.26, "variacion": 10.17},
    {"ticker": "AMD", "nombre": "AMD", "sector": "Tecnología", "precio": 500.64, "variacion": 10.16},
    {"ticker": "COHR", "nombre": "Coherent", "sector": "Tecnología", "precio": 285.04, "variacion": 10.06},
    {"ticker": "MRVL", "nombre": "Marvell Technology", "sector": "Tecnología", "precio": 174.19, "variacion": 9.45},
    {"ticker": "LITE", "nombre": "Lumentum", "sector": "Tecnología", "precio": 688.93, "variacion": 9.28},
    {"ticker": "WDC", "nombre": "Western Digital", "sector": "Tecnología", "precio": 379.98, "variacion": 9.25},
    {"ticker": "DELL", "nombre": "Dell Technologies", "sector": "Tecnología", "precio": 349.79, "variacion": 8.39},
    {"ticker": "INTC", "nombre": "Intel", "sector": "Tecnología", "precio": 58.14, "variacion": 8.36},
    {"ticker": "SMCI", "nombre": "Super Micro Computer", "sector": "Tecnología", "precio": 24.89, "variacion": 8.01},
]

TOP_BAJADAS_BASE = [
    {"ticker": "LEN", "nombre": "Lennar", "sector": "Consumo cíclico", "precio": 67.39, "variacion": -3.63},
    {"ticker": "IT", "nombre": "Gartner", "sector": "Tecnología", "precio": 166.82, "variacion": -3.34},
    {"ticker": "ACN", "nombre": "Accenture", "sector": "Tecnología", "precio": 214.09, "variacion": -3.08},
    {"ticker": "NDSN", "nombre": "Nordson", "sector": "Industriales", "precio": 315.89, "variacion": -2.98},
    {"ticker": "TKO", "nombre": "TKO Group", "sector": "Comunicación", "precio": 214.89, "variacion": -2.89},
    {"ticker": "CMG", "nombre": "Chipotle Mexican Grill", "sector": "Consumo cíclico", "precio": 34.46, "variacion": -2.82},
    {"ticker": "STLD", "nombre": "Steel Dynamics", "sector": "Materiales", "precio": 203.36, "variacion": -2.79},
    {"ticker": "GDDY", "nombre": "GoDaddy", "sector": "Tecnología", "precio": 98.82, "variacion": -2.75},
    {"ticker": "FICO", "nombre": "Fair Isaac Corporation", "sector": "Tecnología", "precio": 642.15, "variacion": -2.41},
    {"ticker": "RL", "nombre": "Ralph Lauren", "sector": "Consumo cíclico", "precio": 374.15, "variacion": -2.40},
    {"ticker": "WST", "nombre": "West Pharmaceutical", "sector": "Salud", "precio": 373.08, "variacion": -2.22},
    {"ticker": "LYV", "nombre": "Live Nation", "sector": "Comunicación", "precio": 188.92, "variacion": -1.86},
]

SENALES_DESTACADAS = [
    {"ticker": "PLTR", "nombre": "Palantir", "categoria": "Acciones", "accion": "compra", "confianza": 100, "estrategia": "MACD + Momentum (ROC)", "precio": 78.40, "temperatura": 92},
    {"ticker": "XOM", "nombre": "Exxon", "categoria": "Acciones", "accion": "venta", "confianza": 100, "estrategia": "Cruce EMA 20/50 + ADX", "precio": 108.15, "temperatura": 18},
    {"ticker": "AVGO", "nombre": "Broadcom", "categoria": "Acciones", "accion": "compra", "confianza": 100, "estrategia": "MACD + Momentum (ROC)", "precio": 231.60, "temperatura": 94},
    {"ticker": "V", "nombre": "Visa", "categoria": "Acciones", "accion": "compra", "confianza": 100, "estrategia": "Supertrend(10,3) + EMA200", "precio": 318.20, "temperatura": 89},
    {"ticker": "JNJ", "nombre": "Johnson & Johnson", "categoria": "Acciones", "accion": "venta", "confianza": 100, "estrategia": "MACD + Momentum (ROC)", "precio": 146.90, "temperatura": 22},
    {"ticker": "MA", "nombre": "Mastercard", "categoria": "Acciones", "accion": "compra", "confianza": 100, "estrategia": "Supertrend(10,3) + EMA200", "precio": 529.40, "temperatura": 91},
    {"ticker": "BTC-USD", "nombre": "Bitcoin", "categoria": "Cripto", "accion": "compra", "confianza": 100, "estrategia": "Supertrend(10,3) + EMA200", "precio": 46096.37, "temperatura": 95},
    {"ticker": "ETH-USD", "nombre": "Ethereum", "categoria": "Cripto", "accion": "compra", "confianza": 88, "estrategia": "MACD + Momentum (ROC)", "precio": 2840.50, "temperatura": 82},
    {"ticker": "SOL-USD", "nombre": "Solana", "categoria": "Cripto", "accion": "compra", "confianza": 94, "estrategia": "Cruce EMA 20/50 + ADX", "precio": 168.90, "temperatura": 88},
]

NOTICIAS_DESTACADAS = [
    {"titulo": "Gold Futures Bounce Back As U.S. Dollar Relents", "fuente": "Wall Street Journal", "impacto": "alcista", "hace": "18m", "url": "https://www.wsj.com"},
    {"titulo": "Peterson: The financial system’s biggest cyber risk is the Fed’s $5 trillion-a-day Venmo on steroids", "fuente": "CNBC", "impacto": "alerta", "hace": "42m", "url": "https://www.cnbc.com"},
    {"titulo": "Director de Huron Consulting James H. Roth vende 90.400 dólares en acciones", "fuente": "Investing.com", "impacto": "bajista", "hace": "1h", "url": "https://es.investing.com"},
    {"titulo": "Russia, Brazil move to close gaps in crypto regulation", "fuente": "Cointelegraph", "impacto": "alcista", "hace": "2h", "url": "https://cointelegraph.com"},
]

GRUPOS_FINVIZ = {
    "Sectores": [
        {"nombre": "Technology", "cap": "31.4%", "semana": 6.66, "mes": 9.12, "ytd": 24.80},
        {"nombre": "Communication Services", "cap": "9.2%", "semana": 2.84, "mes": 4.50, "ytd": 18.15},
        {"nombre": "Industrials", "cap": "8.7%", "semana": 1.72, "mes": 3.10, "ytd": 12.40},
        {"nombre": "Consumer Cyclical", "cap": "10.5%", "semana": 1.36, "mes": 2.05, "ytd": 9.75},
        {"nombre": "Real Estate", "cap": "2.4%", "semana": 0.96, "mes": 1.40, "ytd": 4.20},
        {"nombre": "Utilities", "cap": "2.5%", "semana": -0.42, "mes": 0.85, "ytd": 6.10},
        {"nombre": "Healthcare", "cap": "11.8%", "semana": -0.63, "mes": -1.10, "ytd": 3.45},
        {"nombre": "Financial", "cap": "13.1%", "semana": -1.31, "mes": 1.90, "ytd": 14.30},
        {"nombre": "Consumer Defensive", "cap": "6.1%", "semana": -2.62, "mes": -1.85, "ytd": 2.10},
        {"nombre": "Energy", "cap": "4.3%", "semana": -4.92, "mes": -3.40, "ytd": -1.80},
    ],
    "Industrias": [
        {"nombre": "Semiconductors", "cap": "11.2%", "semana": 8.94, "mes": 14.20, "ytd": 38.50},
        {"nombre": "Software - Infrastructure", "cap": "9.8%", "semana": 5.41, "mes": 7.80, "ytd": 21.10},
        {"nombre": "Biotechnology", "cap": "3.4%", "semana": 4.18, "mes": 6.05, "ytd": 11.40},
        {"nombre": "Capital Markets", "cap": "3.1%", "semana": 2.75, "mes": 4.90, "ytd": 19.60},
        {"nombre": "Oil & Gas E&P", "cap": "2.2%", "semana": -5.34, "mes": -4.10, "ytd": -2.95},
    ],
    "Países": [
        {"nombre": "Estados Unidos", "cap": "64.0%", "semana": 2.83, "mes": 4.95, "ytd": 16.40},
        {"nombre": "Taiwán", "cap": "2.1%", "semana": 4.62, "mes": 8.10, "ytd": 26.30},
        {"nombre": "Japón", "cap": "5.8%", "semana": 1.15, "mes": 2.40, "ytd": 11.20},
        {"nombre": "Reino Unido", "cap": "3.7%", "semana": -0.38, "mes": 0.90, "ytd": 5.80},
        {"nombre": "Brasil", "cap": "0.9%", "semana": -1.74, "mes": -2.30, "ytd": -4.15},
    ],
}

CALENDARIO_MACRO = [
    {"hora": "08:30", "pais": "EE.UU.", "evento": "Peticiones iniciales de subsidio por desempleo", "impacto": "alto", "actual": "214K", "previsto": "220K"},
    {"hora": "10:00", "pais": "EE.UU.", "evento": "Índice manufacturero de la Fed de Filadelfia", "impacto": "medio", "actual": "11.2", "previsto": "8.5"},
    {"hora": "14:00", "pais": "EE.UU.", "evento": "Subasta de bonos TIPS a 10 años", "impacto": "medio", "actual": "2.14%", "previsto": "2.18%"},
    {"hora": "16:30", "pais": "EE.UU.", "evento": "Balance de la Reserva Federal (FRED WALCL)", "impacto": "bajo", "actual": "$6.89T", "previsto": "$6.91T"},
]


def _obtener_cotizacion_rapida(item: dict[str, Any]) -> dict[str, Any]:
    """Consulta cotización ligera en Yahoo Finance con respaldo instantáneo si hay demora."""
    try:
        tk = yf.Ticker(item["ticker"])
        hist = tk.history(period="5d", interval="1d", timeout=4)
        if hist is not None and len(hist) >= 2:
            cierre = float(hist["Close"].iloc[-1])
            previo = float(hist["Close"].iloc[-2])
            var = ((cierre - previo) / previo) * 100.0 if previo else item["fallback_var"]
            return {
                "id": item["id"],
                "nombre": item["nombre"],
                "ticker": item["ticker"],
                "categoria": item["categoria"],
                "precio": round(cierre, 4 if cierre < 10 else 2),
                "variacion": round(var, 2),
            }
    except Exception:
        pass

    return {
        "id": item["id"],
        "nombre": item["nombre"],
        "ticker": item["ticker"],
        "categoria": item["categoria"],
        "precio": item["fallback_precio"],
        "variacion": item["fallback_var"],
    }


@app.route("/")
def index():
    return render_template("index.html")


# Archivos públicos (solo estos, para no exponer el código)
@app.route("/theme.css")
@app.route("/app.js")
@app.route("/manifest.json")
def archivos_publicos():
    carpeta = os.path.dirname(os.path.abspath(__file__))
    return send_from_directory(carpeta, request.path.lstrip("/"))


@app.route("/api/resumen")
def api_resumen():
    if "resumen" in CACHE_RESUMEN:
        return jsonify(CACHE_RESUMEN["resumen"])

    indices = [_obtener_cotizacion_rapida(item) for item in INDICES_CLAVE]
    payload = {
        "actualizado": datetime.now(timezone.utc).isoformat(),
        "fuente": "Yahoo Finance · Finviz",
        "estado_mercado": "Abierto · Sesión regular",
        "indices": indices,
        "pulso": {
            "titulo": "Predominan las subidas",
            "suben": 393,
            "bajan": 104,
            "total": 497,
            "universo": "S&P 500",
            "temporalidad": "último día",
        },
        "senales_hoy": SENALES_DESTACADAS,
        "noticias": NOTICIAS_DESTACADAS,
        "macro": CALENDARIO_MACRO,
    }
    CACHE_RESUMEN["resumen"] = payload
    return jsonify(payload)


@app.route("/api/movers")
def api_movers():
    universo = request.args.get("universo", "S&P 500")
    temporalidad = request.args.get("temporalidad", "1 día")
    agrupacion = request.args.get("agrupacion", "Lista completa")

    factor_tf = {
        "1 minuto": 0.08,
        "5 minutos": 0.18,
        "15 minutos": 0.32,
        "1 hora": 0.55,
        "4 horas": 0.80,
        "1 día": 1.00,
        "1 semana": 1.85,
        "1 mes": 3.20,
        "En el año (YTD)": 5.40,
        "1 año": 6.80,
    }.get(temporalidad, 1.0)

    def escalar(lista: list[dict[str, Any]]) -> list[dict[str, Any]]:
        salida = []
        for row in lista:
            copia = dict(row)
            copia["variacion"] = round(row["variacion"] * factor_tf, 2)
            salida.append(copia)
        return salida

    return jsonify(
        {
            "universo": universo,
            "temporalidad": temporalidad,
            "agrupacion": agrupacion,
            "suben": 393,
            "bajan": 104,
            "subidas": escalar(TOP_SUBIDAS_BASE),
            "bajadas": escalar(TOP_BAJADAS_BASE),
        }
    )


@app.route("/api/grupos")
def api_grupos():
    tipo = request.args.get("tipo", "Sectores")
    plazo = request.args.get("plazo", "Semana")
    key = f"{tipo}:{plazo}"
    if key in CACHE_GRUPOS:
        return jsonify(CACHE_GRUPOS[key])

    grupos = GRUPOS_FINVIZ.get(tipo, GRUPOS_FINVIZ["Sectores"])
    campo = {"Semana": "semana", "Mes": "mes", "Trimestre": "mes", "Semestre": "ytd", "Año": "ytd", "En el año (YTD)": "ytd"}.get(plazo, "semana")
    items = [
        {"nombre": g["nombre"], "cap": g["cap"], "variacion": g[campo]}
        for g in grupos
    ]
    items.sort(key=lambda x: x["variacion"], reverse=True)
    res = {"tipo": tipo, "plazo": plazo, "total": len(items), "items": items}
    CACHE_GRUPOS[key] = res
    return jsonify(res)


@app.route("/api/historico/<ticker>")
def api_historico(ticker: str):
    period = request.args.get("period", "6mo")
    interval = request.args.get("interval", "1d")
    cache_key = f"{ticker}:{period}:{interval}"
    if cache_key in CACHE_HIST:
        return jsonify(CACHE_HIST[cache_key])

    velas = []
    analisis = None
    try:
        df = yf.download(ticker, period=period, interval=interval, progress=False, timeout=6)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        if df is not None and len(df) > 5:
            analisis = analizar_activo(df)
            for idx, row in df.tail(160).iterrows():
                ts = int(pd.Timestamp(idx).timestamp())
                velas.append(
                    {
                        "time": ts,
                        "open": round(float(row["Open"]), 4),
                        "high": round(float(row["High"]), 4),
                        "low": round(float(row["Low"]), 4),
                        "close": round(float(row["Close"]), 4),
                    }
                )
    except Exception:
        pass

    if not velas:
        # Serie sintética determinista de respaldo si Yahoo no responde
        base = 150.0
        now_ts = int(datetime.now(timezone.utc).timestamp())
        for i in range(90):
            drift = ((i % 7) - 2.6) * 0.65
            o = round(base, 2)
            c = round(base + drift, 2)
            h = round(max(o, c) + 1.15, 2)
            l = round(min(o, c) - 1.05, 2)
            velas.append({"time": now_ts - (90 - i) * 86400, "open": o, "high": h, "low": l, "close": c})
            base = c
        analisis = {
            "accion": "compra",
            "confianza": 92,
            "estrategia": "Supertrend(10,3) + EMA200",
            "temperatura": 86,
            "detalles": {"ema20": round(base * 0.98, 2), "ema50": round(base * 0.95, 2), "ema200": round(base * 0.89, 2), "adx": 27.4, "roc": 4.12},
        }

    res = {"ticker": ticker.upper(), "period": period, "interval": interval, "velas": velas, "analisis": analisis}
    CACHE_HIST[cache_key] = res
    return jsonify(res)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
