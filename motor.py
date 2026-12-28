"""
Motor de análisis técnico y cálculo de señales para Panel de Mercados.
Soporta Supertrend(10,3) + EMA200, MACD + Momentum (ROC) y Cruce EMA 20/50 + ADX,
además de puntuación de temperatura multi-estrategia y métricas de amplitud.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def calcular_ema(serie: pd.Series, periodo: int) -> pd.Series:
    return serie.ewm(span=periodo, adjust=False).mean()


def calcular_atr(df: pd.DataFrame, periodo: int = 10) -> pd.Series:
    high = df["High"]
    low = df["Low"]
    close = df["Close"]
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / periodo, adjust=False).mean()


def calcular_supertrend(df: pd.DataFrame, periodo: int = 10, multiplicador: float = 3.0) -> pd.DataFrame:
    atr = calcular_atr(df, periodo)
    hl2 = (df["High"] + df["Low"]) / 2.0
    upper_band = hl2 + (multiplicador * atr)
    lower_band = hl2 - (multiplicador * atr)

    final_upper = upper_band.copy()
    final_lower = lower_band.copy()
    trend = np.ones(len(df), dtype=int)

    close = df["Close"].to_numpy()
    ub = upper_band.to_numpy()
    lb = lower_band.to_numpy()
    fub = final_upper.to_numpy()
    flb = final_lower.to_numpy()

    for i in range(1, len(df)):
        if ub[i] < fub[i - 1] or close[i - 1] > fub[i - 1]:
            fub[i] = ub[i]
        else:
            fub[i] = fub[i - 1]

        if lb[i] > flb[i - 1] or close[i - 1] < flb[i - 1]:
            flb[i] = lb[i]
        else:
            flb[i] = flb[i - 1]

        if trend[i - 1] == 1:
            trend[i] = -1 if close[i] < flb[i] else 1
        else:
            trend[i] = 1 if close[i] > fub[i] else -1

    supertrend_val = np.where(trend == 1, flb, fub)
    return pd.DataFrame(
        {"supertrend": supertrend_val, "supertrend_dir": trend},
        index=df.index,
    )


def calcular_macd_roc(df: pd.DataFrame) -> pd.DataFrame:
    close = df["Close"]
    ema12 = calcular_ema(close, 12)
    ema26 = calcular_ema(close, 26)
    macd = ema12 - ema26
    signal = calcular_ema(macd, 9)
    hist = macd - signal
    roc = ((close - close.shift(12)) / close.shift(12).replace(0, np.nan)) * 100.0
    return pd.DataFrame({"macd": macd, "macd_signal": signal, "macd_hist": hist, "roc": roc}, index=df.index)


def calcular_adx(df: pd.DataFrame, periodo: int = 14) -> pd.Series:
    high = df["High"]
    low = df["Low"]
    up_move = high.diff()
    down_move = -low.diff()

    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

    atr = calcular_atr(df, periodo).replace(0, np.nan)
    plus_di = 100.0 * pd.Series(plus_dm, index=df.index).ewm(alpha=1 / periodo, adjust=False).mean() / atr
    minus_di = 100.0 * pd.Series(minus_dm, index=df.index).ewm(alpha=1 / periodo, adjust=False).mean() / atr
    dx = (100.0 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)).fillna(0.0)
    return dx.ewm(alpha=1 / periodo, adjust=False).mean()


def analizar_activo(df: pd.DataFrame) -> dict:
    """Evalúa las estrategias configuradas y devuelve señal, confianza y temperatura."""
    if df is None or len(df) < 30:
        return {
            "accion": "neutral",
            "confianza": 50,
            "estrategia": "Sin datos suficientes",
            "temperatura": 50,
            "detalles": {},
        }

    close = df["Close"]
    ema20 = calcular_ema(close, 20)
    ema50 = calcular_ema(close, 50)
    ema200 = calcular_ema(close, min(200, len(df)))
    st = calcular_supertrend(df, 10, 3.0)
    mr = calcular_macd_roc(df)
    adx = calcular_adx(df, 14)

    ultimo_precio = float(close.iloc[-1])
    st_dir = int(st["supertrend_dir"].iloc[-1])
    e200 = float(ema200.iloc[-1])
    macd_hist = float(mr["macd_hist"].iloc[-1])
    roc_val = float(mr["roc"].iloc[-1]) if not np.isnan(mr["roc"].iloc[-1]) else 0.0
    e20 = float(ema20.iloc[-1])
    e50 = float(ema50.iloc[-1])
    adx_val = float(adx.iloc[-1])

    votos_compra = 0
    votos_venta = 0
    estrategia_principal = "Supertrend(10,3) + EMA200"

    # Estrategia 1: Supertrend(10,3) + EMA200
    if st_dir == 1 and ultimo_precio > e200:
        votos_compra += 2
        estrategia_principal = "Supertrend(10,3) + EMA200"
    elif st_dir == -1 and ultimo_precio < e200:
        votos_venta += 2
        estrategia_principal = "Supertrend(10,3) + EMA200"

    # Estrategia 2: MACD + Momentum (ROC)
    if macd_hist > 0 and roc_val > 0:
        votos_compra += 2
        if votos_compra >= 3:
            estrategia_principal = "MACD + Momentum (ROC)"
    elif macd_hist < 0 and roc_val < 0:
        votos_venta += 2
        if votos_venta >= 3:
            estrategia_principal = "MACD + Momentum (ROC)"

    # Estrategia 3: Cruce EMA 20/50 + ADX
    if e20 > e50 and adx_val >= 20:
        votos_compra += 1
        if votos_compra == 1:
            estrategia_principal = "Cruce EMA 20/50 + ADX"
    elif e20 < e50 and adx_val >= 20:
        votos_venta += 1
        if votos_venta == 1:
            estrategia_principal = "Cruce EMA 20/50 + ADX"

    total_votos = max(votos_compra + votos_venta, 1)
    if votos_compra > votos_venta:
        accion = "compra"
        confianza = min(100, int(round((votos_compra / 5.0) * 100)))
        temperatura = min(98, 55 + int(confianza * 0.4))
    elif votos_venta > votos_compra:
        accion = "venta"
        confianza = min(100, int(round((votos_venta / 5.0) * 100)))
        temperatura = max(5, 45 - int(confianza * 0.4))
    else:
        accion = "neutral"
        confianza = 50
        temperatura = 50

    return {
        "accion": accion,
        "confianza": max(confianza, 60) if accion != "neutral" else 50,
        "estrategia": estrategia_principal,
        "temperatura": temperatura,
        "detalles": {
            "ema20": round(e20, 4),
            "ema50": round(e50, 4),
            "ema200": round(e200, 4),
            "supertrend": round(float(st["supertrend"].iloc[-1]), 4),
            "macd_hist": round(macd_hist, 4),
            "roc": round(roc_val, 2),
            "adx": round(adx_val, 2),
        },
    }
