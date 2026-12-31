# Backtest de las 12 estrategias

Datos reales diarios 2013-2018 (plotly/datasets, all_stocks_5yr): 498 acciones del S&P 500.
Señal al cierre (≥75% de reglas), entrada en la apertura siguiente, stop 1.5 ATR, objetivo 3 ATR, máximo 30 velas, costo 0.1%.
Columnas finales: media por operación (%).

| Estrategia | Operaciones | Acierto % | Media % | Factor | Compras | Ventas | Hasta 2015 | Desde 2016 |
|---|---|---|---|---|---|---|---|---|
| RSI extremo + Divergencia | 7152 | 36.0 | +0.00 | 1.00 | +0.75 | -0.30 | +0.25 | -0.18 |
| Reversión a la media (Z-score) | 1588 | 36.0 | -0.02 | 0.99 | +0.71 | -0.67 | -0.31 | +0.23 |
| SMC: BOS + Order Block + FVG | 5389 | 35.6 | -0.15 | 0.93 | +0.12 | -0.44 | -0.28 | -0.02 |
| Estocástico 14-3 | 38988 | 34.9 | -0.16 | 0.92 | +0.37 | -0.53 | -0.04 | -0.27 |
| Cruce EMA 50/200 | 33719 | 36.3 | -0.16 | 0.92 | +0.13 | -0.87 | -0.18 | -0.15 |
| Cruce EMA 20/50 + ADX | 34665 | 35.5 | -0.22 | 0.90 | +0.14 | -0.86 | -0.34 | -0.11 |
| MACD + Momentum (ROC) | 40789 | 34.9 | -0.27 | 0.88 | +0.20 | -0.78 | -0.39 | -0.15 |
| Supertrend(10,3) + EMA200 | 39027 | 34.9 | -0.28 | 0.87 | +0.17 | -0.88 | -0.42 | -0.15 |
| VWAP institucional | 40750 | 34.7 | -0.30 | 0.87 | +0.14 | -0.82 | -0.45 | -0.15 |
| Ichimoku (nube + Tenkan/Kijun) | 37403 | 34.8 | -0.30 | 0.87 | +0.10 | -0.90 | -0.47 | -0.14 |
| Bollinger Squeeze + Ruptura | 10197 | 33.6 | -0.34 | 0.84 | -0.13 | -0.55 | -0.44 | -0.26 |
| Ruptura S/R con volumen | 10309 | 32.9 | -0.46 | 0.80 | -0.10 | -0.83 | -0.64 | -0.31 |

Comprar y mantener: +54% promedio por acción en el mismo periodo.

Límites: periodo antiguo, solo acciones en diario; no cubre cripto, forex ni intradía. No simula una cartera. No garantiza resultados futuros.