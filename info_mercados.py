"""Nombres y descripciones de índices, renta fija y futuros: símbolo|nombre|descripción|qué lo mueve."""
_R = "Sube o baja según las tasas de interés, la inflación y lo que se espera de la Reserva Federal."
_A = "Lo mueven las ganancias de las empresas, las tasas de interés y el ánimo de los inversionistas."
_E = "Lo mueven el clima, las cosechas, la demanda mundial y el dólar."
_M = "Lo mueven la demanda industrial, la economía de China, la oferta minera y el dólar."
_N = "Lo mueven la producción, los inventarios, el clima, la economía y los conflictos."
_G = "Lo mueven la oferta de animales, el costo del alimento y la demanda de carne."
INDICES = f"""^GSPC|S&P 500|Unas 500 grandes empresas de Estados Unidos; referencia principal de su bolsa.|{_A}
^IXIC|Nasdaq Composite|Todas las acciones comunes del mercado Nasdaq, con mucho peso tecnológico.|{_A}
^DJI|Dow Jones Industrial|30 grandes empresas de Estados Unidos, ponderadas por precio.|{_A}
^RUT|Russell 2000|Unas 2.000 empresas pequeñas de Estados Unidos.|{_A}
^NDX|Nasdaq 100|Las 100 mayores empresas no financieras del Nasdaq.|{_A}
^VIX|VIX|Volatilidad esperada del S&P 500 a 30 días.|Suele subir cuando hay temor y la bolsa cae.
^GDAXI|DAX|40 grandes empresas de Alemania.|{_A}
^FTSE|FTSE 100|100 grandes empresas cotizadas en Londres.|{_A}
^FCHI|CAC 40|40 grandes empresas de Francia.|{_A}
^STOXX50E|Euro Stoxx 50|50 grandes empresas de la zona euro.|{_A}
^N225|Nikkei 225|225 grandes empresas de Japón.|{_A}
^HSI|Hang Seng|Principales empresas cotizadas en Hong Kong.|{_A}
^BVSP|Bovespa|Principales acciones de la bolsa de Brasil.|{_A}
^MXX|IPC México|Principales acciones de la bolsa mexicana.|{_A}"""
BONOS = f"""^IRX|Letra del Tesoro 13 semanas|Rendimiento de la deuda de EE.UU. a tres meses; la cifra es una tasa, no un precio.|{_R}
^FVX|Bono del Tesoro 5 años|Rendimiento de la deuda de EE.UU. a cinco años; la cifra es una tasa, no un precio.|{_R}
^TNX|Bono del Tesoro 10 años|Rendimiento a diez años, referencia para hipotecas y créditos.|{_R}
^TYX|Bono del Tesoro 30 años|Rendimiento de la deuda de EE.UU. a treinta años.|{_R}"""
_F = [("ES","S&P 500 E-mini",_A),("NQ","Nasdaq 100 E-mini",_A),("YM","Dow Jones E-mini",_A),("RTY","Russell 2000 E-mini",_A),
 ("GC","Oro",_R),("SI","Plata",_M),("HG","Cobre",_M),("PL","Platino",_M),("PA","Paladio",_M),("ALI","Aluminio",_M),
 ("CL","Petróleo WTI",_N),("BZ","Petróleo Brent",_N),("NG","Gas natural",_N),("HO","Combustible de calefacción",_N),("RB","Gasolina",_N),
 ("ZC","Maíz",_E),("ZS","Soya",_E),("ZW","Trigo blando",_E),("KE","Trigo duro de Kansas",_E),("ZO","Avena",_E),("ZR","Arroz",_E),
 ("ZL","Aceite de soya",_E),("ZM","Harina de soya",_E),("KC","Café",_E),("SB","Azúcar",_E),("CC","Cacao",_E),("CT","Algodón",_E),
 ("OJ","Jugo de naranja",_E),("LBR","Madera",_N),("LE","Ganado en pie",_G),("GF","Ganado de engorde",_G),("HE","Cerdo",_G),
 ("ZN","Bono del Tesoro 10 años",_R),("ZB","Bono del Tesoro 30 años",_R)]

INFO = {}
for sector, texto in (("Índice", INDICES), ("Renta fija", BONOS)):
    for linea in texto.split("\n"):
        t, n, d, a = linea.split("|")
        INFO[t] = {"nombre": n, "sector": sector, "descripcion": d, "ampliacion": a}
for t, n, a in _F:
    d = f"Contrato a futuro sobre {n}: acuerdo para comprarlo o venderlo en una fecha posterior a un precio pactado hoy."
    if t in ("ZN", "ZB"):
        a = "Aquí la cifra es un precio: suele bajar cuando las tasas de interés suben."
    INFO[t + "=F"] = {"nombre": n, "sector": "Futuros", "descripcion": d, "ampliacion": a}
