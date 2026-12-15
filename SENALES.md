# Módulos de señales: Termómetro · Auditoría/Radar · Calculadora P&L

Archivos nuevos/modificados: `motor.py` (nuevo), `app.py` (+6 rutas al final), `index.html` (pestaña **Señales** + tarjeta **Termómetro** en Gráfico). `requirements.txt` no cambia (motor en Python puro).

## 1. Base metodológica
- **Technical Rating (TradingView)**: promedio de votos −1/0/+1 de medias móviles y osciladores; Fuerte compra > 0.5, Compra > 0.1, Neutral ±0.1, Venta < −0.1, Fuerte venta < −0.5. Este motor toma la idea (votación agregada, 5 niveles) pero usa **estrategias completas con reglas atómicas ponderadas** y agrupa por **familias** para no contar dos veces indicadores redundantes.
- **Régimen**: ADX(14) ≥ 25 tendencia, < 20 rango, entre ambos transición. Cambia pesos y win rates.

## 2. Matriz maestra (10 estrategias)
Semáforo común (T = temperatura 0–100): 🟢 ≥70 · 🟡 57–69 · ⚪ 44–56 · 🟠 31–43 · 🔴 ≤30.
`T = 50 + 50·(0.5·(Cumpl_compra − Cumpl_venta) + 0.5·(Avance_compra − Avance_venta))` donde *Cumpl* = suma de pesos de reglas cumplidas (estricto) y *Avance* = suma ponderada de grados 0–1 de cercanía (suave).

| Estrategia | Familia | Reglas atómicas (peso %) | Régimen | Win rate base 1–5m / 15m–1H / 4H / 1D / 1S |
|---|---|---|---|---|
| EMA20/50 + ADX | Tendencia | EMA20>EMA50 (25) · P>EMA200 (25) · ADX>25 (25) · +DI>−DI (15) · pendiente EMA20>0 (10) | Tendencia | 42 / 45 / 48 / 50 / 51 |
| RSI extremo + divergencia | Reversión | RSI≤35 (40) · divergencia (35) · RSI girando (25) | Rango | 44 / 47 / 50 / 52 / 52 |
| MACD + momentum | Momentum | MACD>señal (30) · hist. creciente (25) · MACD>0 (20) · ROC10>0 (25) | Tendencia | 41 / 44 / 47 / 49 / 50 |
| Bollinger squeeze | Ruptura | ancho BB en 20% inferior (30) · cierre fuera de banda (40) · vol>1.2× (30) | Ambos | 40 / 43 / 46 / 48 / 49 |
| Ruptura S/R + volumen | Ruptura | cierre > máx 20v (40) · vol>1.5× (30) · cierre en 30% extremo (15) · ADX>20 (15) | Tendencia | 40 / 43 / 46 / 48 / 50 |
| Ichimoku | Tendencia | P sobre nube (30) · Tenkan>Kijun (25) · Chikou libre (20) · nube futura alcista (25) | Tendencia | 38 / 42 / 46 / 50 / 52 |
| VWAP | Institucional | P>VWAP (35) · pendiente>0 (20) · 0≤z≤2σ (25) · vol rel ≥1 (20) | Ambos | 47 / 48 / 46 / 44 / 42 |
| SMC (BOS+OB+FVG) | Estructura | BOS (35) · retest OB (35) · FVG vigente (30) | Ambos | 41 / 44 / 47 / 48 / 48 |
| Supertrend(10,3)+EMA200 | Tendencia | dirección (50) · P vs EMA200 (25) · ADX>20 (25) | Tendencia | 40 / 43 / 46 / 49 / 50 |
| Reversión Z-score | Reversión | z≤−2 (40) · ADX<20 (30) · cierre rebotando (30) | Rango | 50 / 52 / 50 / 48 / 46 |

(Todas las reglas tienen su espejo para venta.) **Ajuste por régimen:** ±6 puntos de win rate según si el ADX favorece o perjudica a la estrategia (se muestra «ajustado» en la app).

> **Importante:** estos win rates son **estimaciones heurísticas** razonables (sin ventaja robusta, cercanas a 40–55%), **no** resultados de un backtest verificado. Úsalos como punto de partida y reemplázalos por los de tu propio backtest fuera de muestra con costes reales. Lo que importa es la esperanza matemática: `E = p·R − (1−p)`; win rate mínimo = `1/(1+R:R)`.

## 3. Motor de ponderación (anti-multicolinealidad)
1. Cada estrategia → T_i. 2. **Promedio dentro de cada familia** (3 estrategias de tendencia valen como una familia, no como tres votos). 3. Pesos por régimen interpolados con `r = clamp((ADX−15)/15, 0, 1)`: `w = r·w_tendencia + (1−r)·w_rango` (tendencia: Tendencia .30, Ruptura .20, Momentum/Estructura/Institucional .15, Reversión .05; rango: Reversión .35, Institucional .20, Estructura .15, resto .10). 4. **Contracción por desacuerdo:** `T = 50 + (T_bruto − 50)·(0.6 + 0.4·acuerdo)`. 5. **Multi-temporalidad** (M15 .15, H1 .25, H4 .25, D1 .35) como segunda lectura.

## 4. Esquema de datos (respuesta de `/api/termometro`)
```ts
interface Termometro { tf:string; precio:number; atr:number; adx:number; regimen:"tendencia"|"rango"|"transición";
  global:{temp:number; semaforo:Semaforo; acuerdo:number; bruto:number};
  mtf:Record<string,{temp:number;semaforo:Semaforo}>; mtf_global?:{temp:number;semaforo:Semaforo};
  familias:Record<string,{temp:number;peso:number}>; estrategias:Estrategia[] }
interface Semaforo { nivel:1|2|3|4|5; nombre:string; emoji:string }
interface Estrategia { id:string; nombre:string; familia:string; regimen:string; temp:number; semaforo:Semaforo;
  lado:"compra"|"venta"; cumplimiento:number; avance:number; reglas:Regla[];
  winrate:{base:number; actual:number; por_tf:number[]; porque:string} }
interface Regla { id:string; texto:string; peso:number; ok:boolean; g:number; valor:string; falta:string; falta_num:number }
```
Otras rutas: `GET /api/scanner?mercado=&tf=&limite=` (→ `listo[] / radar[] / lejos[]`), `POST /api/pnl`, `POST /api/simular`, `POST /api/metricas`.

## 5. Calibración y riesgo
- **Overfitting:** no optimices periodos/umbrales sobre toda la historia; usa *walk-forward* y fuera de muestra; fija los parámetros (los de este motor son los clásicos) y evalúa con costes y deslizamiento.
- **Costes:** la calculadora descuenta spread + comisión de entrada y salida; un R:R de 1:1.5 puede volverse 1:1.2 con costes.
- **Riesgo por operación:** 0.5–2% de la cuenta; la app avisa si pasas de 2%. Con apalancamiento, vigila el precio de liquidación.
- **Limitaciones conocidas:** el volumen de Yahoo en forex/índices es poco fiable; SMC (order blocks/FVG) se detecta con una aproximación algorítmica; el VWAP se ancla por día UTC; los datos de Yahoo tienen retraso en algunos mercados.
- *Disclaimer:* material educativo; no es asesoría financiera ni garantía de resultados. Opera primero en demo.
