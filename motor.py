"""Motor cuantitativo: Termómetro multi-estrategia, auditoría regla por regla y calculadora de P&L.
Python puro (sin numpy). Entrada: lista de velas [{time, open, high, low, close, volume}, ...].
Aviso: los win rates son estimaciones heurísticas para calibrar con backtest propio, no resultados verificados."""
import math
import statistics

# ───────────────────────── Indicadores ─────────────────────────

def sma(x, n):
    out, s = [], 0.0
    for i, v in enumerate(x):
        s += v
        if i >= n:
            s -= x[i - n]
        out.append(s / n if i >= n - 1 else None)
    return out


def ema(x, n):
    k, prev, out = 2 / (n + 1), None, []
    for v in x:
        prev = v if prev is None else v * k + prev * (1 - k)
        out.append(prev)
    return out


def wilder(x, n):
    """Media de Wilder (RMA). Acepta None iniciales."""
    out, prev, buf = [], None, []
    for v in x:
        if v is None:
            out.append(None)
            continue
        if prev is None:
            buf.append(v)
            if len(buf) == n:
                prev = sum(buf) / n
                out.append(prev)
            else:
                out.append(None)
        else:
            prev = (prev * (n - 1) + v) / n
            out.append(prev)
    return out


def rsi(c, n=14):
    g, p = [None], [None]
    for i in range(1, len(c)):
        d = c[i] - c[i - 1]
        g.append(max(d, 0))
        p.append(max(-d, 0))
    ag, ap = wilder(g, n), wilder(p, n)
    return [None if a is None or b is None else (100 if b == 0 else 100 - 100 / (1 + a / b)) for a, b in zip(ag, ap)]


def true_range(v):
    tr = []
    for i, x in enumerate(v):
        if i == 0:
            tr.append(x["high"] - x["low"])
        else:
            cp = v[i - 1]["close"]
            tr.append(max(x["high"] - x["low"], abs(x["high"] - cp), abs(x["low"] - cp)))
    return tr


def atr_serie(v, n=14):
    return wilder(true_range(v), n)


def adx(v, n=14):
    """Devuelve (adx, +di, -di) como listas."""
    pdm, mdm = [0.0], [0.0]
    for i in range(1, len(v)):
        up, dn = v[i]["high"] - v[i - 1]["high"], v[i - 1]["low"] - v[i]["low"]
        pdm.append(up if up > dn and up > 0 else 0.0)
        mdm.append(dn if dn > up and dn > 0 else 0.0)
    a = wilder(true_range(v), n)
    sp, sm = wilder(pdm, n), wilder(mdm, n)
    pdi = [None if not (x and y is not None) else 100 * y / x for x, y in zip(a, sp)]
    mdi = [None if not (x and y is not None) else 100 * y / x for x, y in zip(a, sm)]
    dx = [None if p is None or m is None else (0 if p + m == 0 else 100 * abs(p - m) / (p + m)) for p, m in zip(pdi, mdi)]
    return wilder(dx, n), pdi, mdi


def macd(c, r=12, l=26, s=9):
    m = [a - b for a, b in zip(ema(c, r), ema(c, l))]
    sg = ema(m, s)
    return m, sg, [a - b for a, b in zip(m, sg)]


def bollinger(c, n=20, k=2):
    m = sma(c, n)
    sup, inf, ancho = [], [], []
    for i in range(len(c)):
        if m[i] is None:
            sup.append(None); inf.append(None); ancho.append(None)
            continue
        sd = statistics.pstdev(c[i - n + 1:i + 1])
        sup.append(m[i] + k * sd); inf.append(m[i] - k * sd)
        ancho.append((2 * k * sd) / m[i] if m[i] else 0)
    return m, sup, inf, ancho


def supertrend(v, n=10, mult=3.0):
    """Devuelve (dirección +1/-1, nivel) por vela."""
    a = atr_serie(v, n)
    dirs, niv, fu, fl = [], [], None, None
    d = 1
    for i, x in enumerate(v):
        if a[i] is None:
            dirs.append(0); niv.append(None)
            continue
        hl2 = (x["high"] + x["low"]) / 2
        u, l = hl2 + mult * a[i], hl2 - mult * a[i]
        if fu is None:
            fu, fl = u, l
        else:
            fu = u if (u < fu or v[i - 1]["close"] > fu) else fu
            fl = l if (l > fl or v[i - 1]["close"] < fl) else fl
        if d == 1 and x["close"] < fl:
            d = -1
        elif d == -1 and x["close"] > fu:
            d = 1
        dirs.append(d); niv.append(fl if d == 1 else fu)
    return dirs, niv


def ichimoku(v, t=9, k=26, b=52):
    def medio(i, n):
        s = v[max(0, i - n + 1):i + 1]
        return (max(x["high"] for x in s) + min(x["low"] for x in s)) / 2
    ten = [medio(i, t) if i >= t - 1 else None for i in range(len(v))]
    kij = [medio(i, k) if i >= k - 1 else None for i in range(len(v))]
    sb = [medio(i, b) if i >= b - 1 else None for i in range(len(v))]
    return ten, kij, sb


def vwap_ancla(v, intradia):
    """VWAP anclado al día (intradía) o móvil de 20 velas (diario o mayor). Devuelve (vwap, desvío)."""
    vw, sd, pv, vv, pv2, dia = [], [], 0.0, 0.0, 0.0, None
    cola = []
    for x in v:
        tip = (x["high"] + x["low"] + x["close"]) / 3
        vol = x.get("volume") or 0
        if vol <= 0:
            vol = 1.0  # activos sin volumen (forex): VWAP ≈ promedio de precio típico
        if intradia:
            d = x["time"] // 86400
            if d != dia:
                dia, pv, vv, pv2 = d, 0.0, 0.0, 0.0
            pv += tip * vol; vv += vol; pv2 += tip * tip * vol
            m = pv / vv
            vw.append(m); sd.append(math.sqrt(max(pv2 / vv - m * m, 0)))
        else:
            cola.append((tip, vol))
            cola = cola[-20:]
            tv = sum(a * b for a, b in cola); vt = sum(b for _, b in cola)
            m = tv / vt
            vw.append(m); sd.append(math.sqrt(max(sum(a * a * b for a, b in cola) / vt - m * m, 0)))
    return vw, sd


def pivotes(v, k=3):
    """Fractales: (índice, precio) de swing highs y lows confirmados."""
    hs, ls = [], []
    for i in range(k, len(v) - k):
        if all(v[i]["high"] > v[j]["high"] for j in range(i - k, i + k + 1) if j != i):
            hs.append((i, v[i]["high"]))
        if all(v[i]["low"] < v[j]["low"] for j in range(i - k, i + k + 1) if j != i):
            ls.append((i, v[i]["low"]))
    return hs, ls


# ───────────────────────── Reglas atómicas ─────────────────────────

def _f(n, d=2):
    return f"{n:,.{d}f}"


def _dec(p):
    return 2 if abs(p) >= 100 else 4 if abs(p) >= 1 else 6


def regla(rid, texto, peso, ok, g, valor, falta, falta_num=0.0):
    """g = grado de cumplimiento suave 0..1 (1 si ok). falta = texto de distancia al disparo."""
    return {"id": rid, "texto": texto, "peso": peso, "ok": bool(ok), "g": max(0.0, min(1.0, 1.0 if ok else g)),
            "valor": valor, "falta": "" if ok else falta, "falta_num": 0.0 if ok else falta_num}


def r_mayor(rid, texto, peso, val, umbral, escala, nombre, d=2, unidad=""):
    """Cumple si val > umbral. escala: distancia a la que g llega a 0."""
    ok = val > umbral
    dist = umbral - val
    return regla(rid, texto, peso, ok, 1 - dist / escala if escala else 0, f"{nombre} {_f(val, d)}",
                 f"{nombre} {_f(val, d)}: debe subir {_f(dist, d)}{unidad} hasta {_f(umbral, d)}", dist / escala if escala else 0)


def r_menor(rid, texto, peso, val, umbral, escala, nombre, d=2, unidad=""):
    ok = val < umbral
    dist = val - umbral
    return regla(rid, texto, peso, ok, 1 - dist / escala if escala else 0, f"{nombre} {_f(val, d)}",
                 f"{nombre} {_f(val, d)}: debe bajar {_f(dist, d)}{unidad} hasta {_f(umbral, d)}", dist / escala if escala else 0)


def r_precio_sobre(rid, texto, peso, precio, nivel, a, nombre, lado):
    """Precio vs un nivel. lado +1: precio > nivel; -1: precio < nivel. Distancia en % y en ATR."""
    d = _dec(precio)
    if lado > 0:
        ok, dist = precio > nivel, nivel - precio
        verbo = "falta +"
    else:
        ok, dist = precio < nivel, precio - nivel
        verbo = "falta −"
    pct = dist / precio * 100 if precio else 0
    return regla(rid, texto, peso, ok, 1 - dist / a if a else 0, f"Precio {_f(precio, d)} vs {nombre} {_f(nivel, d)}",
                 f"{verbo}{pct:.2f}% en precio ({dist / a if a else 0:.1f} ATR) hasta {nombre} {_f(nivel, d)}", dist / a if a else 0)


def r_rango(rid, texto, peso, val, lo, hi, escala, nombre, d=1):
    ok = lo <= val <= hi
    if val < lo:
        dist, msg = lo - val, f"{nombre} {_f(val, d)}: debe subir {_f(lo - val, d)} hasta la zona {lo}-{hi}"
    else:
        dist, msg = val - hi, f"{nombre} {_f(val, d)}: debe bajar {_f(val - hi, d)} hasta la zona {lo}-{hi}"
    return regla(rid, texto, peso, ok, 1 - dist / escala, f"{nombre} {_f(val, d)}", msg, dist / escala)


def r_bool(rid, texto, peso, ok, valor, falta, g=0.0):
    return regla(rid, texto, peso, ok, g, valor, falta, 1.0)


# ───────────────────────── Contexto de cálculo ─────────────────────────

def contexto(v, intradia=True):
    c = [x["close"] for x in v]
    h = [x["high"] for x in v]
    l = [x["low"] for x in v]
    vol = [x.get("volume") or 0 for x in v]
    n = len(v) - 1
    ax, pdi, mdi = adx(v)
    m, sg, hist = macd(c)
    bm, bs, bi, bw = bollinger(c)
    at = atr_serie(v)
    st_dir, st_niv = supertrend(v)
    ten, kij, sb = ichimoku(v)
    vw, vs = vwap_ancla(v, intradia)
    hs, ls = pivotes(v)
    vm = sma(vol, 20)
    return {"v": v, "c": c, "h": h, "l": l, "vol": vol, "n": n, "p": c[n], "adx": ax, "pdi": pdi, "mdi": mdi,
            "macd": m, "sig": sg, "hist": hist, "bm": bm, "bs": bs, "bi": bi, "bw": bw, "atr": at,
            "a": at[n] or (statistics.mean(true_range(v)[-14:]) or 1e-9), "st_dir": st_dir, "st_niv": st_niv,
            "ten": ten, "kij": kij, "sb": sb, "vw": vw, "vs": vs, "hs": hs, "ls": ls, "vm": vm,
            "e20": ema(c, 20), "e50": ema(c, 50), "e200": ema(c, 200), "rsi": rsi(c), "sma20": sma(c, 20),
            "intradia": intradia}


def _spans(X, i):
    """Nube Ichimoku vigente en i (spanA/spanB calculados hace 26 velas)."""
    j = i - 26
    if j < 0 or X["ten"][j] is None or X["kij"][j] is None or X["sb"][j] is None:
        return None, None
    return (X["ten"][j] + X["kij"][j]) / 2, X["sb"][j]


# ───────────────────────── Estrategias (reglas por lado: s=+1 compra, s=-1 venta) ─────────────────────────

def est_ema_adx(X, s):
    n, p, a = X["n"], X["p"], X["a"]
    e20, e50, e200 = X["e20"][n], X["e50"][n], X["e200"][n]
    R = [
        r_precio_sobre("c1", "EMA20 " + (">" if s > 0 else "<") + " EMA50", 25, e20 * 1.0, e50, a, "EMA50", s),
        r_precio_sobre("c2", "Precio " + (">" if s > 0 else "<") + " EMA200", 25, p, e200, a, "EMA200", s),
    ]
    R[0]["valor"] = f"EMA20 {_f(e20, _dec(p))} vs EMA50 {_f(e50, _dec(p))}"
    R[0]["falta"] = "" if R[0]["ok"] else f"EMA20 debe {'superar' if s > 0 else 'caer bajo'} a la EMA50 ({abs(e50 - e20) / p * 100:.2f}% de diferencia)"
    ad = X["adx"][n] or 0
    R.append(r_mayor("c3", "ADX(14) > 25 (hay tendencia)", 25, ad, 25, 25, "ADX", 1, " pts"))
    di = (X["pdi"][n] or 0) - (X["mdi"][n] or 0)
    R.append(r_mayor("c4", ("+DI > −DI" if s > 0 else "−DI > +DI"), 15, s * di, 0, 20, "Diferencial DI", 1, " pts"))
    pend = X["e20"][n] - X["e20"][n - 3]
    R.append(r_mayor("c5", "Pendiente EMA20 " + ("positiva" if s > 0 else "negativa"), 10, s * pend / a, 0, 0.5, "Pendiente/ATR", 2))
    return R


def est_rsi_div(X, s):
    n, c, r = X["n"], X["c"], X["rsi"]
    rv = r[n] or 50
    R = [r_menor("c1", "RSI(14) ≤ 35 (sobreventa)", 40, rv, 35.0001, 20, "RSI", 1, " pts")] if s > 0 else \
        [r_mayor("c1", "RSI(14) ≥ 65 (sobrecompra)", 40, rv, 64.9999, 20, "RSI", 1, " pts")]
    # divergencia entre dos tramos de 10 velas
    a1, a2 = range(n - 19, n - 9), range(n - 9, n + 1)
    ok = False
    if n >= 40 and all(r[i] is not None for i in range(n - 19, n + 1)):
        if s > 0:
            i1 = min(a1, key=lambda i: X["l"][i]); i2 = min(a2, key=lambda i: X["l"][i])
            ok = X["l"][i2] < X["l"][i1] and r[i2] > r[i1]
        else:
            i1 = max(a1, key=lambda i: X["h"][i]); i2 = max(a2, key=lambda i: X["h"][i])
            ok = X["h"][i2] > X["h"][i1] and r[i2] < r[i1]
    R.append(r_bool("c2", "Divergencia " + ("alcista" if s > 0 else "bajista") + " precio/RSI (20 velas)", 35, ok,
                    "Divergencia detectada" if ok else "Sin divergencia",
                    "Sin divergencia: el precio debe marcar un extremo nuevo mientras el RSI no lo confirma"))
    R.append(r_mayor("c3", "RSI girando a favor", 25, s * (rv - (r[n - 1] or rv)), 0, 3, "Δ RSI", 2, " pts"))
    return R


def est_macd(X, s):
    n, a = X["n"], X["a"]
    m, sg, h = X["macd"], X["sig"], X["hist"]
    return [
        r_mayor("c1", "MACD " + (">" if s > 0 else "<") + " señal", 30, s * (m[n] - sg[n]) / a, 0, 0.15, "MACD−señal/ATR", 3),
        r_mayor("c2", "Histograma " + ("creciente" if s > 0 else "decreciente"), 25, s * (h[n] - h[n - 1]) / a, 0, 0.05, "ΔHist/ATR", 3),
        r_mayor("c3", "MACD " + ("> 0" if s > 0 else "< 0"), 20, s * m[n] / a, 0, 0.5, "MACD/ATR", 3),
        r_mayor("c4", "Momentum ROC(10) " + ("> 0" if s > 0 else "< 0"), 25, s * (X["c"][n] / X["c"][n - 10] - 1) * 100, 0, 2, "ROC10", 2, "%"),
    ]


def est_bb_squeeze(X, s):
    n, p = X["n"], X["p"]
    bw = [x for x in X["bw"][-120:] if x is not None]
    umbral = sorted(bw)[int(len(bw) * 0.2)] if len(bw) > 30 else 0
    reciente = min(x for x in X["bw"][n - 9:n + 1] if x is not None)
    R = [r_menor("c1", "Squeeze: ancho BB en el 20% más bajo (últimas 10 velas)", 30, reciente * 100, umbral * 100 + 1e-9, max(umbral * 100, 1e-6) * 2, "Ancho BB", 2, "%")]
    banda = X["bs"][n] if s > 0 else X["bi"][n]
    R.append(r_precio_sobre("c2", "Cierre " + ("sobre banda superior" if s > 0 else "bajo banda inferior"), 40, p, banda, X["a"], "Banda " + ("sup." if s > 0 else "inf."), s))
    vm = X["vm"][n] or 1
    R.append(r_mayor("c3", "Volumen > 1.2× media(20)", 30, X["vol"][n] / vm if vm else 0, 1.2, 1.2, "Vol/media", 2, "×"))
    return R


def est_ruptura_vol(X, s):
    n, p, a, v = X["n"], X["p"], X["a"], X["v"]
    previas = v[n - 20:n]
    nivel = max(x["high"] for x in previas) if s > 0 else min(x["low"] for x in previas)
    vm = X["vm"][n] or 1
    x = v[n]
    rng = (x["high"] - x["low"]) or 1e-9
    pos = (x["close"] - x["low"]) / rng if s > 0 else (x["high"] - x["close"]) / rng
    return [
        r_precio_sobre("c1", "Cierre rompe " + ("máximo" if s > 0 else "mínimo") + " de 20 velas", 40, p, nivel, a, "Nivel 20v", s),
        r_mayor("c2", "Volumen > 1.5× media(20)", 30, X["vol"][n] / vm if vm else 0, 1.5, 1.5, "Vol/media", 2, "×"),
        r_mayor("c3", "Cierre en el 30% " + ("alto" if s > 0 else "bajo") + " de la vela", 15, pos, 0.7, 0.7, "Posición", 2),
        r_mayor("c4", "ADX > 20", 15, X["adx"][n] or 0, 20, 20, "ADX", 1, " pts"),
    ]


def est_ichimoku(X, s):
    n, p, a = X["n"], X["p"], X["a"]
    sa, sb = _spans(X, n)
    if sa is None:
        return [r_bool("c1", "Datos insuficientes para Ichimoku", 100, False, "—", "Faltan velas")]
    borde = max(sa, sb) if s > 0 else min(sa, sb)
    ten, kij = X["ten"][n], X["kij"][n]
    fa = (X["ten"][n] + X["kij"][n]) / 2
    fb = X["sb"][n]
    return [
        r_precio_sobre("c1", "Precio " + ("sobre" if s > 0 else "bajo") + " la nube", 30, p, borde, a, "Nube", s),
        r_mayor("c2", "Tenkan " + (">" if s > 0 else "<") + " Kijun", 25, s * (ten - kij) / a, 0, 0.5, "Tenkan−Kijun/ATR", 2),
        r_mayor("c3", "Chikou: cierre " + (">" if s > 0 else "<") + " cierre de hace 26", 20, s * (p - X["c"][n - 26]) / a, 0, 2, "Chikou/ATR", 2),
        r_mayor("c4", "Nube futura " + ("alcista" if s > 0 else "bajista") + " (SpanA vs SpanB)", 25, s * (fa - fb) / a, 0, 1, "SpanA−SpanB/ATR", 2),
    ]


def est_vwap(X, s):
    n, p, a = X["n"], X["p"], X["a"]
    vw, sd = X["vw"][n], X["vs"][n] or 1e-9
    z = (p - vw) / sd
    pend = X["vw"][n] - X["vw"][max(0, n - 5)]
    vm = X["vm"][n] or 1
    rel = X["vol"][n] / vm if vm else 1
    return [
        r_precio_sobre("c1", "Precio " + ("sobre" if s > 0 else "bajo") + " VWAP", 35, p, vw, a, "VWAP", s),
        r_mayor("c2", "VWAP con pendiente " + ("positiva" if s > 0 else "negativa"), 20, s * pend / a, 0, 0.3, "Pendiente VWAP/ATR", 3),
        r_rango("c3", "Precio no extendido (0 a 2σ del VWAP)", 25, s * z, 0, 2, 2, "Desvío σ", 2),
        r_mayor("c4", "Volumen relativo ≥ 1", 20, rel, 0.999, 1, "Vol/media", 2, "×"),
    ]


def est_smc(X, s):
    n, p, a, v = X["n"], X["p"], X["a"], X["v"]
    hs, ls = X["hs"], X["ls"]
    piv = hs if s > 0 else ls
    piv = [q for q in piv if q[0] <= n - 3]
    R = []
    if not piv:
        return [r_bool("c1", "Sin estructura suficiente", 100, False, "—", "Faltan pivotes")]
    ref = piv[-1]
    # BOS: algún cierre de las últimas 8 velas rompió el último pivote
    rompio = any((v[i]["close"] > ref[1]) if s > 0 else (v[i]["close"] < ref[1]) for i in range(max(ref[0] + 1, n - 8), n + 1))
    R.append(regla("c1", "BOS: ruptura de estructura (" + ("último swing high" if s > 0 else "último swing low") + ")", 35, rompio,
                   1 - (abs(ref[1] - p) / (2 * a)), f"Swing {_f(ref[1], _dec(p))}",
                   f"{'falta +' if s > 0 else 'falta −'}{abs(ref[1] - p) / p * 100:.2f}% ({abs(ref[1] - p) / a:.1f} ATR) para romper {_f(ref[1], _dec(p))}", abs(ref[1] - p) / (2 * a)))
    # Order block: última vela contraria antes del impulso (15 velas)
    ob = None
    for i in range(n - 1, max(n - 25, 1), -1):
        contraria = v[i]["close"] < v[i]["open"] if s > 0 else v[i]["close"] > v[i]["open"]
        impulso = (v[min(i + 3, n)]["close"] - v[i]["close"]) * s > 1.2 * a
        if contraria and impulso:
            ob = (v[i]["low"], v[i]["high"])
            break
    if ob:
        lo, hi = ob
        dentro = lo - 0.3 * a <= p <= hi + 0.3 * a
        dist = (p - hi) if p > hi else (lo - p)
        R.append(regla("c2", "Retest de Order Block " + ("alcista" if s > 0 else "bajista"), 35, dentro, 1 - max(dist, 0) / (3 * a),
                       f"OB {_f(lo, _dec(p))}–{_f(hi, _dec(p))}", f"Precio a {max(dist, 0) / p * 100:.2f}% ({max(dist, 0) / a:.1f} ATR) de la zona OB {_f(lo, _dec(p))}–{_f(hi, _dec(p))}", max(dist, 0) / (3 * a)))
    else:
        R.append(r_bool("c2", "Retest de Order Block " + ("alcista" if s > 0 else "bajista"), 35, False, "Sin OB reciente", "No hay order block válido en las últimas 25 velas"))
    # FVG sin rellenar (últimas 10 velas)
    fvg = False
    for i in range(n - 9, n + 1):
        if i < 2:
            continue
        if s > 0 and v[i]["low"] > v[i - 2]["high"] and min(x["low"] for x in v[i:n + 1]) > v[i - 2]["high"] - 0.0:
            fvg = True
        if s < 0 and v[i]["high"] < v[i - 2]["low"] and max(x["high"] for x in v[i:n + 1]) < v[i - 2]["low"]:
            fvg = True
    R.append(r_bool("c3", "Fair Value Gap " + ("alcista" if s > 0 else "bajista") + " vigente (10 velas)", 30, fvg,
                    "FVG vigente" if fvg else "Sin FVG", "No hay hueco de valor razonable sin rellenar"))
    return R


def est_supertrend(X, s):
    n, p, a = X["n"], X["p"], X["a"]
    d = X["st_dir"][n]
    niv = X["st_niv"][n] or p
    return [
        r_bool("c1", "Supertrend(10,3) " + ("alcista" if s > 0 else "bajista"), 50, d == s, "Alcista" if d > 0 else "Bajista" if d < 0 else "—",
               f"Supertrend en dirección contraria: el precio debe {'cerrar sobre' if s > 0 else 'cerrar bajo'} {_f(niv, _dec(p))} ({abs(niv - p) / p * 100:.2f}%)",
               max(0.0, 1 - abs(niv - p) / (3 * a))),
        r_precio_sobre("c2", "Precio " + (">" if s > 0 else "<") + " EMA200", 25, p, X["e200"][n], a, "EMA200", s),
        r_mayor("c3", "ADX > 20", 25, X["adx"][n] or 0, 20, 20, "ADX", 1, " pts"),
    ]


def est_reversion(X, s):
    n, p = X["n"], X["p"]
    m = X["sma20"][n]
    sd = statistics.pstdev(X["c"][n - 19:n + 1]) or 1e-9
    z = (p - m) / sd
    return [
        r_menor("c1", "Z-score precio vs SMA20 ≤ −2", 40, z, -1.9999, 2, "Z", 2) if s > 0 else r_mayor("c1", "Z-score precio vs SMA20 ≥ +2", 40, z, 1.9999, 2, "Z", 2),
        r_menor("c2", "ADX < 20 (régimen de rango)", 30, X["adx"][n] or 0, 20, 15, "ADX", 1, " pts"),
        r_mayor("c3", "Cierre rebotando a favor", 30, s * (p - X["c"][n - 1]) / X["a"], 0, 0.3, "Δ cierre/ATR", 2),
    ]


# id, nombre, familia, función, régimen favorable, win rate base por temporalidad [1-5m, 15m-1h, 4h, 1D, 1S], por qué
def est_estocastico(X, s):
    def k(i):
        h, l = max(X["h"][i-13:i+1]), min(X["l"][i-13:i+1])
        return 50 if h == l else 100 * (X["c"][i] - l) / (h - l)
    n = X["n"]
    K = [k(n - j) for j in range(4)]
    d, da = sum(K[:3]) / 3, sum(K[1:]) / 3
    ext = min(K) if s > 0 else max(K)
    return [
        r_bool("c1", "Estocástico(14) pasó por sobre" + ("venta (<20)" if s > 0 else "compra (>80)"), 40, ext < 20 if s > 0 else ext > 80, f"%K {K[0]:.0f}", "Falta llegar a la zona extrema"),
        r_bool("c2", "%K " + ("sobre" if s > 0 else "bajo") + " %D", 35, s * (K[0] - d) > 0, f"%K {K[0]:.0f} / %D {d:.0f}", "Falta el cruce"),
        r_bool("c3", "%D girando " + ("al alza" if s > 0 else "a la baja"), 25, s * (d - da) > 0, f"%D {d:.0f}", "Falta el giro"),
    ]


def est_cruce_50_200(X, s):
    n, p = X["n"], X["p"]
    e50, e200 = X["e50"][n], X["e200"][n]
    return [
        r_bool("c1", "EMA50 " + (">" if s > 0 else "<") + " EMA200", 50, s * (e50 - e200) > 0, f"{e50:.2f} vs {e200:.2f}", "Falta el cruce 50/200"),
        r_bool("c2", "Precio " + (">" if s > 0 else "<") + " EMA50", 25, s * (p - e50) > 0, f"{p:.2f}", "Precio del lado contrario a la EMA50"),
        r_bool("c3", "Pendiente EMA50", 25, s * (e50 - X["e50"][n-5]) > 0, f"{e50:.2f}", "La EMA50 aún no acompaña"),
    ]


ESTRATEGIAS = [
    ("estoc", "Estocástico 14-3", "reversion", est_estocastico, "rango", [44, 46, 48, 50, 50], "Útil en rango; en tendencia fuerte da señales tempranas."),
    ("c50200", "Cruce EMA 50/200", "tendencia", est_cruce_50_200, "tendencia", [38, 41, 45, 49, 51], "Lento: sirve para la tendencia de fondo, no para entrar rápido."),
    ("ema_adx", "Cruce EMA 20/50 + ADX", "tendencia", est_ema_adx, "tendencia", [42, 45, 48, 50, 51],
     "En marcos cortos el ruido produce latigazos (whipsaws); en 4H–1D el cruce filtra mejor. Sube con ADX alto."),
    ("rsi_div", "RSI extremo + Divergencia", "reversion", est_rsi_div, "rango", [44, 47, 50, 52, 52],
     "Contratendencia: funciona en rangos; en tendencia fuerte el RSI puede quedarse extremo."),
    ("macd", "MACD + Momentum (ROC)", "momentum", est_macd, "tendencia", [41, 44, 47, 49, 50],
     "Retrasado: bueno confirmando, malo en lateral. Menos fiable en M1–M5 por ruido."),
    ("bb_sq", "Bollinger Squeeze + Ruptura", "ruptura", est_bb_squeeze, "ambos", [40, 43, 46, 48, 49],
     "Las rupturas tras compresión tienen buena expectativa pero muchas falsas rupturas en marcos cortos."),
    ("ruptura", "Ruptura S/R con volumen", "ruptura", est_ruptura_vol, "tendencia", [40, 43, 46, 48, 50],
     "El volumen filtra falsas rupturas; en forex el volumen de Yahoo es poco fiable."),
    ("ichimoku", "Ichimoku (nube + Tenkan/Kijun)", "tendencia", est_ichimoku, "tendencia", [38, 42, 46, 50, 52],
     "Diseñado para diario/semanal; en intradía las 26 velas de nube son demasiado cortas."),
    ("vwap", "VWAP institucional", "institucional", est_vwap, "ambos", [47, 48, 46, 44, 42],
     "El VWAP diario se reinicia cada día: es más útil en intradía; en 1D/1S se usa una versión móvil de 20 velas."),
    ("smc", "SMC: BOS + Order Block + FVG", "estructura", est_smc, "ambos", [41, 44, 47, 48, 48],
     "Muy discrecional: la detección algorítmica de OB/FVG es una aproximación. Mejor en marcos medios."),
    ("supertrend", "Supertrend(10,3) + EMA200", "tendencia", est_supertrend, "tendencia", [40, 43, 46, 49, 50],
     "Excelente en tendencias, sufre en rango. Win rate bajo pero con R:R alto."),
    ("reversion", "Reversión a la media (Z-score)", "reversion", est_reversion, "rango", [50, 52, 50, 48, 46],
     "Alta tasa de acierto con payoff pequeño en rango; pierde mucho si el régimen cambia a tendencia."),
]
FAMILIAS = ["tendencia", "momentum", "ruptura", "estructura", "institucional", "reversion"]
GRUPO_TF = {"M1": 0, "M2": 0, "M5": 0, "M15": 1, "M30": 1, "H1": 1, "H4": 2, "D1": 3, "S1": 4, "MES": 4}


def semaforo(t):
    if t >= 70: return {"nivel": 5, "nombre": "Compra fuerte", "emoji": "🟢"}
    if t >= 57: return {"nivel": 4, "nombre": "Compra débil", "emoji": "🟡"}
    if t > 43: return {"nivel": 3, "nombre": "Neutral / rango", "emoji": "⚪"}
    if t > 30: return {"nivel": 2, "nombre": "Venta débil", "emoji": "🟠"}
    return {"nivel": 1, "nombre": "Venta fuerte", "emoji": "🔴"}


def _evaluar_lado(fn, X, s):
    try:
        R = fn(X, s)
    except Exception:
        return None
    tot = sum(r["peso"] for r in R) or 1
    return {"reglas": R, "cumpl": sum(r["peso"] for r in R if r["ok"]) / tot * 100, "blando": sum(r["peso"] * r["g"] for r in R) / tot}


def evaluar(v, tf="D1", intradia=True):
    """Calcula Termómetro global, semáforo por estrategia y auditoría regla por regla."""
    if len(v) < 210:
        return {"error": "Se necesitan al menos 210 velas para calcular las estrategias (EMA200/Ichimoku)."}
    X = contexto(v, intradia)
    n, ax = X["n"], X["adx"][X["n"]] or 0
    gtf = GRUPO_TF.get(tf, 1)
    r_trend = max(0.0, min(1.0, (ax - 15) / 15))  # 0 = rango, 1 = tendencia
    out = []
    for eid, nombre, fam, fn, reg, wr, porque in ESTRATEGIAS:
        b, a_ = _evaluar_lado(fn, X, 1), _evaluar_lado(fn, X, -1)
        if not b or not a_:
            continue
        # mezcla 50/50 de cumplimiento estricto (todas las condiciones) y blando (cercanía) → −1..+1
        sc = 0.5 * (b["cumpl"] - a_["cumpl"]) / 100 + 0.5 * (b["blando"] - a_["blando"])
        t = 50 + 50 * sc
        lado = "compra" if sc >= 0 else "venta"
        L = b if lado == "compra" else a_
        ajuste = 0
        if reg == "tendencia": ajuste = round(6 * (r_trend - 0.5) * 2)
        elif reg == "rango": ajuste = round(6 * (0.5 - r_trend) * 2)
        wr_act = max(35, min(62, wr[gtf] + ajuste))
        out.append({"id": eid, "nombre": nombre, "familia": fam, "regimen": reg, "temp": round(t, 1), "semaforo": semaforo(t),
                    "lado": lado, "cumplimiento": round(L["cumpl"], 1), "avance": round(L["blando"] * 100, 1),
                    "reglas": [{k: (round(x, 3) if isinstance(x, float) else x) for k, x in r.items()} for r in L["reglas"]],
                    "winrate": {"base": wr[gtf], "actual": wr_act, "por_tf": wr, "porque": porque}})
    if not out:
        return {"error": "No se pudo calcular ninguna estrategia."}
    # Motor de ponderación: promedio dentro de familia (evita doble conteo) + pesos por régimen
    w_trend = {"tendencia": .30, "momentum": .15, "ruptura": .20, "estructura": .15, "institucional": .15, "reversion": .05}
    w_range = {"tendencia": .10, "momentum": .10, "ruptura": .10, "estructura": .15, "institucional": .20, "reversion": .35}
    fam_t, w_use = {}, {}
    for f in FAMILIAS:
        ss = [o["temp"] for o in out if o["familia"] == f]
        if ss:
            fam_t[f] = sum(ss) / len(ss)
            w_use[f] = r_trend * w_trend[f] + (1 - r_trend) * w_range[f]
    sw = sum(w_use.values())
    bruto = sum(fam_t[f] * w_use[f] for f in fam_t) / sw
    signos = [1 if t > 55 else -1 if t < 45 else 0 for t in fam_t.values()]
    dom = 1 if sum(signos) > 0 else -1 if sum(signos) < 0 else 0
    acuerdo = sum(1 for x in signos if x == dom) / len(signos) if dom else 0.5
    glob = 50 + (bruto - 50) * (0.6 + 0.4 * acuerdo)  # contracción por desacuerdo
    return {"tf": tf, "precio": X["p"], "atr": X["a"], "adx": round(ax, 1),
            "regimen": "tendencia" if ax >= 25 else "rango" if ax < 20 else "transición",
            "global": {"temp": round(glob, 1), "semaforo": semaforo(glob), "acuerdo": round(acuerdo * 100), "bruto": round(bruto, 1)},
            "familias": {f: {"temp": round(fam_t[f], 1), "peso": round(w_use[f] / sw * 100, 1)} for f in fam_t},
            "estrategias": out}


def resumen_scanner(ev):
    """Mejor estrategia (mayor cumplimiento) y las 2 reglas que más faltan."""
    if "error" in ev:
        return None
    mejor = max(ev["estrategias"], key=lambda o: (o["cumplimiento"], o["avance"]))
    falt = sorted([r for r in mejor["reglas"] if not r["ok"]], key=lambda r: r["falta_num"])[:2]
    cat = "listo" if mejor["cumplimiento"] >= 80 else "radar" if mejor["cumplimiento"] >= 55 else "lejos"
    return {"cat": cat, "estrategia": mejor["nombre"], "lado": mejor["lado"], "cumplimiento": mejor["cumplimiento"],
            "temp": ev["global"]["temp"], "falta": [r["falta"] for r in falt], "precio": ev["precio"]}


# ───────────────────────── Calculadora de P&L ─────────────────────────

def calcular_pnl(d):
    """Calculadora de posición. Entradas (dict):
    capital, monto (nominal invertido, ya con apalancamiento aplicado sobre margen si lev>1 → margen = monto/lev),
    entrada, sl, tps [{precio, pct}], lado ('compra'/'venta'), apal, spread_pct, comision_pct, tipo, pip_size, tamano_contrato."""
    cap, monto, ent, sl = float(d["capital"]), float(d["monto"]), float(d["entrada"]), float(d["sl"])
    lado = 1 if d.get("lado", "compra") == "compra" else -1
    apal = max(1.0, float(d.get("apal") or 1))
    spread = float(d.get("spread_pct") or 0) / 100
    com = float(d.get("comision_pct") or 0) / 100
    nominal = monto * apal           # exposición
    unidades = nominal / ent
    coste = nominal * (spread + 2 * com)  # entrada + salida
    if (sl - ent) * lado >= 0:
        return {"error": "El Stop Loss debe estar del lado de la pérdida (bajo la entrada en compra, sobre la entrada en venta)."}
    perd_bruta = abs(ent - sl) * unidades
    perd = perd_bruta + coste
    tps = [t for t in (d.get("tps") or []) if t.get("precio")]
    if not tps:
        return {"error": "Define al menos un Take Profit."}
    suma = sum(float(t.get("pct") or 0) for t in tps) or 100
    gan_b = 0.0
    det = []
    for i, t in enumerate(tps, 1):
        pr, w = float(t["precio"]), float(t.get("pct") or 0) / suma
        if (pr - ent) * lado <= 0:
            return {"error": f"TP{i} debe estar del lado de la ganancia."}
        g = (pr - ent) * lado * unidades * w
        gan_b += g
        det.append({"tp": i, "precio": pr, "parte": round(w * 100, 1), "ganancia": round(g, 2),
                    "rr": round(abs(pr - ent) / abs(ent - sl), 2)})
    gan = gan_b - coste
    rr = gan_b / perd_bruta if perd_bruta else 0
    rr_neto = gan / perd if perd else 0
    be = 1 / (1 + rr_neto) if rr_neto > 0 else 1
    pip = float(d.get("pip_size") or 0)
    sl_pips = abs(ent - sl) / pip if pip else None
    return {"unidades": round(unidades, 6), "nominal": round(nominal, 2), "margen": round(monto, 2),
            "ganancia_neta": round(gan, 2), "ganancia_pct_cuenta": round(gan / cap * 100, 2),
            "perdida_max": round(perd, 2), "perdida_pct_cuenta": round(perd / cap * 100, 2),
            "rr": round(rr, 2), "rr_neto": round(rr_neto, 2), "winrate_min": round(be * 100, 1),
            "costes": round(coste, 2), "valor_pip": round(pip * unidades, 4) if pip else None, "sl_pips": round(sl_pips, 1) if sl_pips else None,
            "riesgo_cuenta_pct": round(perd / cap * 100, 2), "tps": det,
            "alerta": "Riesgo > 2% de la cuenta: por encima de lo habitual." if perd / cap > 0.02 else "",
            "liquidacion_pct": round(100 / apal, 1) if apal > 1 else None}


def simular_curva(capital, winrate, rr, riesgo_pct, n, sims=200, semilla=7):
    """Monte Carlo: n operaciones, riesgo fijo % por operación, ganancia = rr·riesgo. Devuelve percentiles y esperanza."""
    import random
    rnd = random.Random(semilla)
    p = winrate / 100
    esp_r = p * rr - (1 - p)  # esperanza en múltiplos de R
    curvas, dd_max = [], []
    for _ in range(sims):
        e, pico, dd, c = capital, capital, 0.0, [capital]
        for _ in range(n):
            e *= 1 + (riesgo_pct / 100) * (rr if rnd.random() < p else -1)
            pico = max(pico, e)
            dd = max(dd, (pico - e) / pico)
            c.append(e)
        curvas.append(c); dd_max.append(dd)
    def pc(q):
        return [round(sorted(c[i] for c in curvas)[int(q * (sims - 1))], 2) for i in range(n + 1)]
    finales = sorted(c[-1] for c in curvas)
    return {"p10": pc(.10), "p50": pc(.50), "p90": pc(.90), "esperanza_R": round(esp_r, 3),
            "esperanza_usd": round(esp_r * capital * riesgo_pct / 100, 2),
            "prob_perdida": round(sum(1 for f in finales if f < capital) / sims * 100, 1),
            "dd_mediano": round(sorted(dd_max)[sims // 2] * 100, 1), "dd_p90": round(sorted(dd_max)[int(sims * .9)] * 100, 1)}


def metricas_operaciones(cerradas):
    """Profit Factor, Expectancy, Win rate y Drawdown máximo desde una lista de operaciones cerradas [{pnl}, ...]."""
    p = [float(x.get("pnl", 0)) for x in cerradas]
    if not p:
        return {"n": 0}
    gan, per = [x for x in p if x > 0], [-x for x in p if x < 0]
    eq, pico, dd = 0.0, 0.0, 0.0
    for x in p:
        eq += x; pico = max(pico, eq); dd = max(dd, pico - eq)
    return {"n": len(p), "winrate": round(len(gan) / len(p) * 100, 1), "profit_factor": round(sum(gan) / sum(per), 2) if per else None,
            "expectancy": round(sum(p) / len(p), 2), "neto": round(sum(p), 2), "dd_max": round(dd, 2)}


# ───────── Backtest de una o varias estrategias ─────────
def backtest(v, ids, modo="todas", tf="D1", intradia=False, velas_prueba=250, costo=0.001, max_velas=30):
    """Señal al cierre, entrada en la apertura siguiente, stop 1.5 ATR, objetivo 3 ATR (1:2). Sin mirar el futuro."""
    sel = [e for e in ESTRATEGIAS if e[0] in ids]
    if not sel or len(v) < 260:
        return {"error": "Elige estrategias y usa un activo con al menos 260 velas."}
    need = len(sel) if modo == "todas" else len(sel) // 2 + 1
    ini = max(220, len(v) - velas_prueba)
    ops, pos, pend, marcas = [], None, None, []
    for i in range(ini, len(v)):
        w = v[max(0, i - 299):i + 1]
        X = contexto(w, intradia)
        o, h, l, c = (w[-1][k] for k in ("open", "high", "low", "close"))
        if pend and not pos:
            s, a = pend
            pos = {"s": s, "e": o, "sl": o - s * 1.5 * a, "tp": o + s * 3 * a, "i": i}
            marcas.append({"time": v[i]["time"], "position": "belowBar" if s > 0 else "aboveBar", "shape": "arrowUp" if s > 0 else "arrowDown", "color": "#10b981" if s > 0 else "#f43f5e", "text": "C" if s > 0 else "V"})
        pend = None
        if pos:
            s, salida = pos["s"], None
            sl_hit = l <= pos["sl"] if s > 0 else h >= pos["sl"]
            tp_hit = h >= pos["tp"] if s > 0 else l <= pos["tp"]
            if sl_hit:  # si toca ambos en la misma vela se asume el stop (conservador)
                salida = min(o, pos["sl"]) if s > 0 else max(o, pos["sl"])
            elif tp_hit:
                salida = pos["tp"]
            elif i - pos["i"] >= max_velas:
                salida = c
            if salida is not None:
                ops.append(s * (salida / pos["e"] - 1) - costo)
                pos = None
            continue
        for s in (1, -1):
            n_ok = 0
            for e in sel:
                r = _evaluar_lado(e[3], X, s)
                n_ok += bool(r and r["cumpl"] >= 75)
            if n_ok >= need:
                pend = (s, X["a"])
                break
    cap, pico, dd = 1.0, 1.0, 0.0
    for r in ops:
        cap *= 1 + r
        pico = max(pico, cap)
        dd = max(dd, 1 - cap / pico)
    g, p = sum(r for r in ops if r > 0), -sum(r for r in ops if r < 0)
    return {"operaciones": len(ops), "acierto": round(100 * sum(r > 0 for r in ops) / len(ops), 1) if ops else None,
            "retorno": round((cap - 1) * 100, 2), "caida_max": round(dd * 100, 2),
            "factor": round(g / p, 2) if p else None, "velas": len(v) - ini, "marcas": marcas}
