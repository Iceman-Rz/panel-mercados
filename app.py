# Panel de Mercados - version para celular (Termux)
# Solo necesita Flask. Datos: Yahoo Finance (gratis, algunos con retraso).
import http.cookiejar
import json
import math
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.parse
import urllib.request
from flask import Flask, jsonify, request, send_from_directory

import os
AQUI = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=None)

# ======================================================================
#  DATOS MAESTROS (tamaños en miles de millones de dólares, aproximados)
#  Formato de acciones: TICKER|Industria|País (vacío = EE.UU.)|Cap|Marca
#  Marca: S = S&P 500, R = Russell 1000 (resto), R2 = Russell 2000 (muestra), W = mundo
# ======================================================================
ACCIONES_TXT = """
# Tecnología
NVDA|Semiconductores||4500|S
AVGO|Semiconductores||1600|S
AMD|Semiconductores||350|S
MU|Semiconductores||250|S
QCOM|Semiconductores||170|S
TXN|Semiconductores||170|S
INTC|Semiconductores||150|S
ADI|Semiconductores||120|S
MRVL|Semiconductores||70|S
NXPI|Semiconductores||55|S
MCHP|Semiconductores||35|S
AMAT|Equipos de semiconductores||200|S
LRCX|Equipos de semiconductores||150|S
KLAC|Equipos de semiconductores||130|S
SMCI|Hardware||25|S
MSFT|Software de infraestructura||3800|S
ORCL|Software de infraestructura||800|S
PLTR|Software de infraestructura||400|S
PANW|Software de infraestructura||130|S
CRWD|Software de infraestructura||120|S
FTNT|Software de infraestructura||70|S
DDOG|Software de infraestructura||45|R
SNOW|Software de infraestructura||60|R
NET|Software de infraestructura||70|R
ZS|Software de infraestructura||40|R
MDB|Software de infraestructura||30|R
OKTA|Software de infraestructura||15|R
CRM|Software de aplicaciones||250|S
NOW|Software de aplicaciones||190|S
ADBE|Software de aplicaciones||180|S
INTU|Software de aplicaciones||190|S
WDAY|Software de aplicaciones||65|S
ADSK|Software de aplicaciones||65|S
SNPS|Software de aplicaciones||80|S
CDNS|Software de aplicaciones||80|S
APP|Software de aplicaciones||150|S
TEAM|Software de aplicaciones||50|R
HUBS|Software de aplicaciones||30|R
TWLO|Software de aplicaciones||17|R
DOCU|Software de aplicaciones||15|R
U|Software de aplicaciones||10|R
RBLX|Entretenimiento interactivo||70|R
AAPL|Electrónica de consumo||4000|S
CSCO|Equipos de comunicación||300|S
ANET|Equipos de comunicación||130|S
IBM|Servicios de TI||280|S
ACN|Servicios de TI||200|S
DELL|Hardware||90|S
HPQ|Hardware||28|S
WDC|Hardware||25|S
IONQ|Computación cuántica||12|R2
RGTI|Computación cuántica||5|R2
QUBT|Computación cuántica||3|R2
SOUN|Software de aplicaciones||3|R2
BBAI|Software de aplicaciones||2|R2
# Comunicación
GOOGL|Internet||3600|S
META|Internet||1800|S
PINS|Internet||22|R
SNAP|Internet||15|R
NFLX|Entretenimiento||500|S
DIS|Entretenimiento||200|S
WBD|Entretenimiento||25|S
ROKU|Entretenimiento||10|R
EA|Videojuegos||50|S
TTWO|Videojuegos||45|S
TMUS|Telecomunicaciones||260|S
T|Telecomunicaciones||190|S
VZ|Telecomunicaciones||180|S
CMCSA|Telecomunicaciones||130|S
CHTR|Telecomunicaciones||50|S
# Consumo cíclico
AMZN|Comercio electrónico||2400|S
EBAY|Comercio electrónico||40|S
CHWY|Comercio electrónico||15|R
ETSY|Comercio electrónico||6|R
CVNA|Minoristas de autos||45|R
TSLA|Fabricantes de autos||1400|S
GM|Fabricantes de autos||55|S
F|Fabricantes de autos||45|S
RIVN|Fabricantes de autos||15|R
LCID|Fabricantes de autos||5|R2
HD|Mejoras del hogar||380|S
LOW|Mejoras del hogar||150|S
TJX|Minoristas de ropa||140|S
ROST|Minoristas de ropa||50|S
NKE|Calzado y ropa||100|S
LULU|Calzado y ropa||25|S
MCD|Restaurantes||220|S
SBUX|Restaurantes||110|S
CMG|Restaurantes||70|S
YUM|Restaurantes||40|S
BKNG|Viajes||170|S
ABNB|Viajes||75|S
MAR|Hoteles||75|S
HLT|Hoteles||65|S
RCL|Cruceros||70|S
CCL|Cruceros||30|S
LVS|Casinos||35|S
DKNG|Apuestas||20|R
# Consumo básico
WMT|Tiendas de descuento||800|S
COST|Tiendas de descuento||420|S
TGT|Tiendas de descuento||45|S
DG|Tiendas de descuento||20|S
KR|Supermercados||45|S
PG|Productos del hogar||380|S
CL|Productos del hogar||70|S
KMB|Productos del hogar||45|S
KO|Bebidas||300|S
PEP|Bebidas||200|S
MNST|Bebidas||60|S
KDP|Bebidas||45|S
CELH|Bebidas||12|R
PM|Tabaco||250|S
MO|Tabaco||100|S
MDLZ|Alimentos||85|S
GIS|Alimentos||35|S
# Finanzas
JPM|Bancos||800|S
BAC|Bancos||350|S
WFC|Bancos||270|S
C|Bancos||190|S
USB|Bancos||70|S
PNC|Bancos||75|S
SOFI|Bancos digitales||25|R
MS|Mercados de capitales||230|S
GS|Mercados de capitales||220|S
SCHW|Mercados de capitales||160|S
BLK|Gestión de activos||150|S
BX|Gestión de activos||180|S
KKR|Gestión de activos||110|S
APO|Gestión de activos||80|S
V|Servicios de pago||650|S
MA|Servicios de pago||520|S
PYPL|Servicios de pago||65|S
XYZ|Servicios de pago||45|S
AXP|Crédito||220|S
COF|Crédito||80|S
AFRM|Crédito||20|R
UPST|Crédito||6|R2
BRK-B|Seguros diversificados||1050|S
PGR|Seguros||150|S
CB|Seguros||110|S
MET|Seguros||55|S
AIG|Seguros||45|S
SPGI|Datos financieros||150|S
MCO|Datos financieros||85|S
ICE|Bolsas||90|S
CME|Bolsas||95|S
COIN|Bolsas cripto||70|S
HOOD|Corretaje||80|S
MSTR|Software y bitcoin||70|R
RIOT|Minería de bitcoin||5|R2
MARA|Minería de bitcoin||6|R2
CLSK|Minería de bitcoin||3|R2
CIFR|Minería de bitcoin||3|R2
IREN|Minería de bitcoin||5|R2
WULF|Minería de bitcoin||2|R2
# Salud
LLY|Farmacéuticas||900|S
JNJ|Farmacéuticas||450|S
ABBV|Farmacéuticas||380|S
MRK|Farmacéuticas||250|S
PFE|Farmacéuticas||150|S
BMY|Farmacéuticas||100|S
AMGN|Biotecnología||160|S
GILD|Biotecnología||120|S
VRTX|Biotecnología||110|S
REGN|Biotecnología||70|S
MRNA|Biotecnología||10|S
UNH|Seguros de salud||300|S
ELV|Seguros de salud||80|S
CI|Seguros de salud||85|S
CVS|Servicios de salud||80|S
HIMS|Servicios de salud||10|R2
ABT|Equipos médicos||230|S
ISRG|Equipos médicos||190|S
MDT|Equipos médicos||120|S
SYK|Equipos médicos||140|S
BSX|Equipos médicos||140|S
TMO|Herramientas científicas||200|S
DHR|Herramientas científicas||150|S
# Industriales
GE|Aeroespacial y defensa||300|S
RTX|Aeroespacial y defensa||230|S
BA|Aeroespacial y defensa||140|S
LMT|Aeroespacial y defensa||110|S
NOC|Aeroespacial y defensa||70|S
GD|Aeroespacial y defensa||75|S
HWM|Aeroespacial y defensa||70|S
RKLB|Aeroespacial y defensa||20|R2
ASTS|Aeroespacial y defensa||15|R2
JOBY|Aeroespacial y defensa||8|R2
ACHR|Aeroespacial y defensa||5|R2
LUNR|Aeroespacial y defensa||2|R2
CAT|Maquinaria||250|S
DE|Maquinaria||130|S
ETN|Equipo eléctrico||130|S
EMR|Equipo eléctrico||75|S
GEV|Equipo eléctrico||120|S
HON|Conglomerados||140|S
MMM|Conglomerados||85|S
UNP|Ferrocarriles||140|S
CSX|Ferrocarriles||65|S
UPS|Logística||95|S
FDX|Logística||60|S
DAL|Aerolíneas||40|S
UBER|Transporte||190|S
# Energía
XOM|Petróleo integrado||480|S
CVX|Petróleo integrado||280|S
COP|Exploración y producción||120|S
EOG|Exploración y producción||70|S
OXY|Exploración y producción||45|S
SLB|Servicios petroleros||60|S
PSX|Refinación||55|S
MPC|Refinación||50|S
VLO|Refinación||45|S
KMI|Oleoductos||60|S
WMB|Oleoductos||70|S
OKE|Oleoductos||45|S
FSLR|Energía solar||20|S
ENPH|Energía solar||5|S
PLUG|Hidrógeno||1.5|R2
# Servicios públicos
NEE|Electricidad||150|S
SO|Electricidad||100|S
DUK|Electricidad||95|S
CEG|Electricidad||100|S
VST|Electricidad||60|S
AEP|Electricidad||55|S
D|Electricidad||48|S
# Materiales
LIN|Químicos industriales||220|S
APD|Químicos industriales||65|S
SHW|Químicos de especialidad||90|S
ECL|Químicos de especialidad||70|S
DOW|Químicos||20|S
FCX|Cobre||70|S
NEM|Oro||90|S
NUE|Acero||30|S
# Inmobiliario
PLD|REIT industrial||100|S
AMT|REIT de torres||90|S
CCI|REIT de torres||40|S
EQIX|REIT de centros de datos||80|S
WELL|REIT de salud||100|S
SPG|REIT de centros comerciales||60|S
O|REIT de alquiler neto||50|S
PSA|REIT de almacenamiento||50|S
# Tecnología
TSM|Semiconductores|Taiwán|1800|W
ASML|Equipos de semiconductores|Países Bajos|400|W
SAP|Software de aplicaciones|Alemania|300|W
005930.KS|Hardware|Corea del Sur|400|W
INFY|Servicios de TI|India|75|W
SHOP|Software de aplicaciones|Canadá|180|W
# Comunicación
0700.HK|Internet|China|600|W
SPOT|Entretenimiento|Suecia|100|W
AMX|Telecomunicaciones|México|50|W
# Consumo cíclico
BABA|Comercio electrónico|China|300|W
PDD|Comercio electrónico|China|150|W
JD|Comercio electrónico|China|50|W
MELI|Comercio electrónico|Uruguay|100|W
TM|Fabricantes de autos|Japón|250|W
NIO|Fabricantes de autos|China|10|W
SONY|Electrónica de consumo|Japón|150|W
MC.PA|Lujo|Francia|300|W
# Consumo básico
NESN.SW|Alimentos|Suiza|250|W
UL|Productos del hogar|Reino Unido|150|W
DEO|Bebidas|Reino Unido|60|W
FMX|Bebidas|México|35|W
# Finanzas
HSBC|Bancos|Reino Unido|220|W
TD|Bancos|Canadá|120|W
RY|Bancos|Canadá|180|W
MUFG|Bancos|Japón|150|W
SAN|Bancos|España|120|W
BBVA|Bancos|España|70|W
HDB|Bancos|India|180|W
IBN|Bancos|India|100|W
ITUB|Bancos|Brasil|65|W
NU|Bancos digitales|Brasil|70|W
CIB|Bancos|Colombia|10|W
BAP|Bancos|Perú|15|W
# Salud
NVO|Farmacéuticas|Dinamarca|250|W
AZN|Farmacéuticas|Reino Unido|230|W
NVS|Farmacéuticas|Suiza|220|W
SNY|Farmacéuticas|Francia|120|W
# Energía
2222.SR|Petróleo integrado|Arabia Saudita|1600|W
SHEL|Petróleo integrado|Reino Unido|210|W
TTE|Petróleo integrado|Francia|140|W
BP|Petróleo integrado|Reino Unido|90|W
PBR|Petróleo integrado|Brasil|90|W
EC|Petróleo integrado|Colombia|20|W
RELIANCE.NS|Petróleo y químicos|India|200|W
# Materiales
BHP|Minería diversificada|Australia|130|W
RIO|Minería diversificada|Reino Unido|100|W
VALE|Minería de hierro|Brasil|45|W
SQM|Litio|Chile|10|W
CX|Cemento|México|12|W
# Industriales
SPCX|Aeroespacial y defensa||1800|R
AIR.PA|Aeroespacial y defensa|Francia|160|W
# Energía
YPF|Petróleo integrado|Argentina|12|W
# Comunicación
BIDU|Internet|China|30|W
# Consumo cíclico
VOW3.DE|Fabricantes de autos|Alemania|50|W
ADS.DE|Calzado y ropa|Alemania|35|W
"""

ETFS_TXT = """
SPY|SPDR S&P 500|Índices amplios|600
VOO|Vanguard S&P 500|Índices amplios|550
IVV|iShares S&P 500|Índices amplios|550
VTI|Vanguard Total Market|Índices amplios|450
QQQ|Invesco Nasdaq 100|Índices amplios|350
IWM|iShares Russell 2000|Índices amplios|65
DIA|SPDR Dow Jones|Índices amplios|35
XLK|Sector Tecnología|Sectores|75
XLF|Sector Financiero|Sectores|50
XLV|Sector Salud|Sectores|38
XLE|Sector Energía|Sectores|30
XLY|Sector Consumo cíclico|Sectores|22
XLC|Sector Comunicación|Sectores|22
XLI|Sector Industriales|Sectores|20
XLU|Sector Servicios públicos|Sectores|18
XLP|Sector Consumo básico|Sectores|16
XLRE|Sector Inmobiliario|Sectores|8
XLB|Sector Materiales|Sectores|6
VNQ|Inmobiliario (VNQ)|Sectores|35
SMH|Semiconductores|Temáticos|30
ARKK|ARK Innovation|Temáticos|6
EFA|Mercados desarrollados|Internacionales|60
VWO|Mercados emergentes (Vanguard)|Internacionales|85
EEM|Mercados emergentes (iShares)|Internacionales|20
EWZ|Brasil|Internacionales|5
EWW|México|Internacionales|2
GLD|Oro|Materias primas|100
SLV|Plata|Materias primas|15
USO|Petróleo|Materias primas|1.5
TLT|Bonos Tesoro 20+ años|Renta fija|55
IEF|Bonos Tesoro 7-10 años|Renta fija|30
SHY|Bonos Tesoro 1-3 años|Renta fija|24
BND|Bonos total mercado|Renta fija|130
LQD|Bonos corporativos|Renta fija|30
HYG|Bonos alto rendimiento|Renta fija|15
IBIT|Bitcoin (BlackRock)|Cripto|80
GDX|Mineras de oro (VanEck)|Materias primas|13
XME|Metales y minería (SPDR)|Materias primas|2
JNUG|Mineras de oro junior x2|Materias primas|0.5
XOP|Exploración de petróleo y gas|Materias primas|3
IEMG|Mercados emergentes (iShares Core)|Internacionales|90
FXI|China (iShares)|Internacionales|7
URTH|Mundo (MSCI World)|Internacionales|7
IYR|Inmobiliario (iShares)|Sectores|4
SQQQ|Nasdaq 100 inverso x3|Temáticos|2
ETHA|Ethereum (BlackRock)|Cripto|10
"""

CRIPTO_TXT = """
BTC-USD|Bitcoin|Reserva de valor|1000
ETH-USD|Ethereum|Capa 1|350
XRP-USD|XRP|Pagos|130
BNB-USD|BNB|Capa 1|100
SOL-USD|Solana|Capa 1|90
DOGE-USD|Dogecoin|Meme|40
ADA-USD|Cardano|Capa 1|30
TRX-USD|TRON|Capa 1|28
LINK-USD|Chainlink|Infraestructura|10
AVAX-USD|Avalanche|Capa 1|10
DOT-USD|Polkadot|Capa 1|7
LTC-USD|Litecoin|Pagos|7
BCH-USD|Bitcoin Cash|Pagos|9
SHIB-USD|Shiba Inu|Meme|6
XLM-USD|Stellar|Pagos|9
HBAR-USD|Hedera|Capa 1|8
XMR-USD|Monero|Privacidad|6
NEAR-USD|NEAR|Capa 1|4
AAVE-USD|Aave|DeFi|4
ETC-USD|Ethereum Classic|Capa 1|3
ATOM-USD|Cosmos|Capa 1|2
FIL-USD|Filecoin|Infraestructura|2
ALGO-USD|Algorand|Capa 1|2
DASH-USD|Dash|Privacidad|0.5
"""

FUTUROS_TXT = """
ES=F|S&P 500 (E-mini)|Índices|300
NQ=F|Nasdaq 100 (E-mini)|Índices|250
YM=F|Dow Jones (E-mini)|Índices|120
RTY=F|Russell 2000 (E-mini)|Índices|80
GC=F|Oro|Metales|200
SI=F|Plata|Metales|80
HG=F|Cobre|Metales|60
PL=F|Platino|Metales|25
CL=F|Petróleo WTI|Energía|180
BZ=F|Petróleo Brent|Energía|150
NG=F|Gas natural|Energía|70
ZC=F|Maíz|Agrícolas|50
ZS=F|Soya|Agrícolas|45
ZW=F|Trigo|Agrícolas|35
KC=F|Café|Agrícolas|30
SB=F|Azúcar|Agrícolas|20
CC=F|Cacao|Agrícolas|18
PA=F|Paladio|Metales|15
ALI=F|Aluminio|Metales|12
HO=F|Combustible de calefacción|Energía|20
RB=F|Gasolina|Energía|25
CT=F|Algodón|Agrícolas|10
OJ=F|Jugo de naranja|Agrícolas|3
ZL=F|Aceite de soya|Agrícolas|15
ZM=F|Harina de soya|Agrícolas|14
ZO=F|Avena|Agrícolas|2
ZR=F|Arroz|Agrícolas|3
KE=F|Trigo duro (Kansas)|Agrícolas|10
LBR=F|Madera|Agrícolas|3
LE=F|Ganado en pie|Ganadería|20
GF=F|Ganado de engorde|Ganadería|8
HE=F|Cerdo|Ganadería|9
ZN=F|Bono 10 años EE.UU.|Bonos|100
ZB=F|Bono 30 años EE.UU.|Bonos|60
"""

FOREX_TXT = """
EURUSD=X|EUR/USD
GBPUSD=X|GBP/USD
USDJPY=X|USD/JPY
USDCOP=X|USD/COP
AUDUSD=X|AUD/USD
USDCAD=X|USD/CAD
USDCHF=X|USD/CHF
NZDUSD=X|NZD/USD
EURGBP=X|EUR/GBP
EURJPY=X|EUR/JPY
USDMXN=X|USD/MXN
USDBRL=X|USD/BRL
USDCLP=X|USD/CLP
USDTHB=X|USD/THB
USDSAR=X|USD/SAR
USDARS=X|USD/ARS
USDVND=X|USD/VND
USDNGN=X|USD/NGN
USDPHP=X|USD/PHP
USDBDT=X|USD/BDT
USDTRY=X|USD/TRY
USDZAR=X|USD/ZAR
EURZAR=X|EUR/ZAR
GBPZAR=X|GBP/ZAR
GBPSGD=X|GBP/SGD
EURSGD=X|EUR/SGD
EURHKD=X|EUR/HKD
EURCNH=X|EUR/CNH
"""

INDICES_TXT = """
^GSPC|S&P 500
^IXIC|Nasdaq
^DJI|Dow Jones
^RUT|Russell 2000
^VIX|VIX (miedo)
^GDAXI|DAX
^FTSE|FTSE 100
^FCHI|CAC 40
^STOXX50E|Euro Stoxx 50
^N225|Nikkei 225
^HSI|Hang Seng
^BVSP|Bovespa
^MXX|IPC México
^NDX|Nasdaq 100 (US 100)
"""

BONOS_TXT = """
^IRX|Letra 13 semanas (rendimiento)
^FVX|Bono 5 años (rendimiento)
^TNX|Bono 10 años (rendimiento)
^TYX|Bono 30 años (rendimiento)
"""

TEMAS = {
    "Inteligencia artificial": ["NVDA", "MSFT", "GOOGL", "META", "AMD", "AVGO", "PLTR", "ORCL", "SMCI", "TSM", "SNOW", "APP"],
    "Semiconductores": ["NVDA", "AVGO", "AMD", "MU", "QCOM", "TXN", "INTC", "AMAT", "LRCX", "KLAC", "ADI", "MRVL", "TSM", "ASML"],
    "Ciberseguridad": ["PANW", "CRWD", "FTNT", "ZS", "NET", "OKTA"],
    "Nube y software": ["MSFT", "ORCL", "CRM", "NOW", "SNOW", "DDOG", "MDB", "TEAM", "WDAY", "ADBE", "INTU", "SHOP"],
    "Vehículos eléctricos": ["TSLA", "RIVN", "LCID", "NIO", "F", "GM"],
    "Energía limpia": ["FSLR", "ENPH", "PLUG", "NEE", "CEG"],
    "Cripto y blockchain": ["COIN", "MSTR", "HOOD", "RIOT", "MARA", "CLSK", "CIFR", "IREN", "WULF"],
    "Defensa y espacio": ["LMT", "RTX", "NOC", "GD", "BA", "RKLB", "ASTS", "LUNR", "JOBY"],
    "Biotecnología y salud": ["LLY", "VRTX", "REGN", "AMGN", "GILD", "MRNA", "ISRG", "NVO"],
    "Fintech y pagos": ["V", "MA", "PYPL", "XYZ", "SOFI", "AFRM", "HOOD", "COIN", "NU"],
    "Computación cuántica": ["IONQ", "RGTI", "QUBT"],
    "Petróleo y gas": ["XOM", "CVX", "COP", "EOG", "SLB", "OXY", "EC", "PBR", "SHEL"],
    "Latinoamérica": ["EC", "CIB", "MELI", "NU", "VALE", "PBR", "ITUB", "AMX", "FMX", "BAP", "SQM", "CX"],
}

NOMBRES_TOP = {"AAPL": "Apple", "MSFT": "Microsoft", "NVDA": "Nvidia", "GOOGL": "Alphabet", "AMZN": "Amazon",
               "META": "Meta", "TSLA": "Tesla", "AVGO": "Broadcom", "BRK-B": "Berkshire", "JPM": "JPMorgan",
               "LLY": "Eli Lilly", "V": "Visa", "WMT": "Walmart", "XOM": "Exxon", "NFLX": "Netflix", "ORCL": "Oracle"}


NOMBRES_TOP.update({"AMD": "AMD", "MU": "Micron", "QCOM": "Qualcomm", "TXN": "Texas Instruments", "INTC": "Intel",
    "AMAT": "Applied Materials", "CSCO": "Cisco", "IBM": "IBM", "ADBE": "Adobe", "CRM": "Salesforce", "NOW": "ServiceNow",
    "INTU": "Intuit", "PLTR": "Palantir", "PANW": "Palo Alto Networks", "CRWD": "CrowdStrike", "DIS": "Disney",
    "T": "AT&T", "VZ": "Verizon", "TMUS": "T-Mobile", "HD": "Home Depot", "LOW": "Lowe's", "MCD": "McDonald's",
    "SBUX": "Starbucks", "NKE": "Nike", "BKNG": "Booking", "ABNB": "Airbnb", "UBER": "Uber", "COST": "Costco",
    "PG": "Procter & Gamble", "KO": "Coca-Cola", "PEP": "PepsiCo", "PM": "Philip Morris", "BAC": "Bank of America",
    "WFC": "Wells Fargo", "C": "Citigroup", "GS": "Goldman Sachs", "MS": "Morgan Stanley", "MA": "Mastercard",
    "PYPL": "PayPal", "AXP": "American Express", "COIN": "Coinbase", "HOOD": "Robinhood", "JNJ": "Johnson & Johnson",
    "ABBV": "AbbVie", "MRK": "Merck", "PFE": "Pfizer", "UNH": "UnitedHealth", "ABT": "Abbott", "TMO": "Thermo Fisher",
    "BA": "Boeing", "CAT": "Caterpillar", "GE": "GE Aerospace", "LMT": "Lockheed Martin", "RTX": "RTX",
    "UNP": "Union Pacific", "UPS": "UPS", "CVX": "Chevron", "COP": "ConocoPhillips", "NEE": "NextEra", "LIN": "Linde",
    "FCX": "Freeport-McMoRan", "NEM": "Newmont", "TSM": "TSMC", "ASML": "ASML", "BABA": "Alibaba", "TM": "Toyota",
    "NVO": "Novo Nordisk", "MELI": "MercadoLibre", "SHOP": "Shopify", "EC": "Ecopetrol", "CIB": "Bancolombia",
    "NU": "Nubank", "PBR": "Petrobras", "VALE": "Vale", "SQM": "SQM", "AMX": "América Móvil", "SPOT": "Spotify",
    "AZN": "AstraZeneca", "SHEL": "Shell", "MSTR": "Strategy (MicroStrategy)", "RIVN": "Rivian", "SNOW": "Snowflake",
    "NET": "Cloudflare", "MDB": "MongoDB", "DDOG": "Datadog", "RBLX": "Roblox", "ROKU": "Roku", "SNAP": "Snap",
    "PINS": "Pinterest", "TGT": "Target", "F": "Ford", "GM": "General Motors", "XYZ": "Block", "APP": "AppLovin"})


# ----------------------------------------------------------------------
#  NOMBRES Y DESCRIPCIONES: nombre, descripción breve y sector de cada empresa
# ----------------------------------------------------------------------
DESCRIPCIONES = {
    "005930.KS": ("Samsung Electronics", "Teléfonos, pantallas y chips de memoria de Corea del Sur.", "Tecnología"),
    "0700.HK": ("Tencent", "WeChat, videojuegos y pagos en China.", "Comunicación"),
    "2222.SR": ("Saudi Aramco", "Mayor petrolera del mundo, de Arabia Saudita.", "Energía"),
    "A": ("Agilent Technologies", "Instrumentos de laboratorio y análisis químico.", "Salud"),
    "AAPL": ("Apple", "iPhone, Mac, iPad y servicios como App Store e iCloud.", "Tecnología"),
    "ABBV": ("AbbVie", "Farmacéutica: Humira y tratamientos inmunológicos.", "Salud"),
    "ABNB": ("Airbnb", "Alquiler de alojamiento entre particulares.", "Consumo cíclico"),
    "ABT": ("Abbott Laboratories", "Dispositivos médicos, diagnóstico y nutrición.", "Salud"),
    "ACGL": ("Arch Capital Group", "Seguros y reaseguros especializados.", "Finanzas"),
    "ACHR": ("Archer Aviation", "Aeronaves eléctricas de despegue vertical.", "Industriales"),
    "ACN": ("Accenture", "Consultoría y servicios de tecnología para grandes empresas.", "Tecnología"),
    "ADBE": ("Adobe", "Photoshop, Acrobat y software creativo.", "Tecnología"),
    "ADI": ("Analog Devices", "Chips analógicos que convierten señales del mundo real en datos digitales.", "Tecnología"),
    "ADM": ("Archer-Daniels-Midland", "Procesamiento de cultivos agrícolas y alimentos.", "Consumo básico"),
    "ADP": ("Automatic Data Processing", "Nómina y servicios de recursos humanos.", "Industriales"),
    "ADS.DE": ("Adidas", "Ropa y calzado deportivo alemán.", "Consumo cíclico"),
    "ADSK": ("Autodesk", "Software de diseño para arquitectura, ingeniería y construcción, como AutoCAD.", "Tecnología"),
    "AEE": ("Ameren", "Eléctrica y gas en Misuri e Illinois.", "Servicios públicos"),
    "AEP": ("American Electric Power", "Eléctrica y líneas de transmisión en varios estados.", "Servicios públicos"),
    "AES": ("AES Corporation", "Generación y distribución de electricidad, con mucha energía renovable.", "Servicios públicos"),
    "AFL": ("Aflac", "Seguros complementarios de salud y accidentes, con fuerte presencia en Japón.", "Finanzas"),
    "AFRM": ("Affirm", "Compra ahora, paga después: pagos a cuotas.", "Finanzas"),
    "AIG": ("American International Group", "Seguros de propiedad, accidentes y vida a nivel global.", "Finanzas"),
    "AIR.PA": ("Airbus", "Fabricante europeo de aviones comerciales.", "Industriales"),
    "AIZ": ("Assurant", "Seguros especializados: electrónica, vivienda y garantías.", "Finanzas"),
    "AJG": ("Arthur J. Gallagher", "Corretaje de seguros y gestión de riesgos.", "Finanzas"),
    "AKAM": ("Akamai Technologies", "Red de distribución de contenido y ciberseguridad web.", "Tecnología"),
    "ALB": ("Albemarle", "Litio y químicos especiales para baterías y refinación.", "Materiales"),
    "ALGN": ("Align Technology", "Ortodoncia invisible Invisalign.", "Salud"),
    "ALL": ("Allstate", "Seguros de auto y hogar.", "Finanzas"),
    "ALLE": ("Allegion", "Cerraduras y soluciones de acceso y seguridad.", "Industriales"),
    "AMAT": ("Applied Materials", "Mayor fabricante de equipos para producir chips.", "Tecnología"),
    "AMCR": ("Amcor", "Empaques plásticos y flexibles para alimentos y medicina.", "Materiales"),
    "AMD": ("AMD", "Procesadores y chips gráficos para PC, consolas y servidores.", "Tecnología"),
    "AME": ("Ametek", "Instrumentos electrónicos y equipos especializados.", "Industriales"),
    "AMGN": ("Amgen", "Biotecnológica con fármacos para cáncer, huesos e inflamación.", "Salud"),
    "AMP": ("Ameriprise Financial", "Planificación financiera y gestión de patrimonio.", "Finanzas"),
    "AMT": ("American Tower", "Torres de telecomunicaciones que alquila a las operadoras.", "Inmobiliario"),
    "AMX": ("América Móvil", "Telefonía móvil de Claro en Latinoamérica.", "Comunicación"),
    "AMZN": ("Amazon", "Comercio electrónico, nube AWS y logística.", "Consumo cíclico"),
    "ANET": ("Arista Networks", "Equipos de red de alta velocidad para grandes centros de datos.", "Tecnología"),
    "AON": ("Aon", "Corretaje de seguros y consultoría de riesgos.", "Finanzas"),
    "AOS": ("A. O. Smith", "Calentadores de agua para hogares y empresas.", "Industriales"),
    "APA": ("APA Corporation", "Exploración y producción de petróleo y gas.", "Energía"),
    "APD": ("Air Products", "Gases industriales y soluciones de hidrógeno.", "Materiales"),
    "APH": ("Amphenol", "Conectores y sensores electrónicos.", "Tecnología"),
    "APO": ("Apollo Global Management", "Gestora de inversiones alternativas y seguros de vida.", "Finanzas"),
    "APP": ("AppLovin", "Publicidad móvil y monetización de apps.", "Tecnología"),
    "APTV": ("Aptiv", "Cableado y sistemas electrónicos para automóviles.", "Consumo cíclico"),
    "ARE": ("Alexandria Real Estate", "Edificios de laboratorios para ciencias de la vida.", "Inmobiliario"),
    "ARES": ("Ares Management", "Gestora de inversiones alternativas, en especial crédito privado.", "Finanzas"),
    "ASML": ("ASML", "Máquinas de litografía para fabricar chips, de Países Bajos.", "Tecnología"),
    "ASTS": ("AST SpaceMobile", "Internet satelital directo a teléfonos celulares.", "Industriales"),
    "ATO": ("Atmos Energy", "Distribución de gas natural en el sur de EE. UU.", "Servicios públicos"),
    "AVGO": ("Broadcom", "Chips para redes y software de infraestructura.", "Tecnología"),
    "AVY": ("Avery Dennison", "Etiquetas y materiales adhesivos.", "Materiales"),
    "AWK": ("American Water Works", "Mayor empresa de agua potable regulada de EE. UU.", "Servicios públicos"),
    "AXON": ("Axon Enterprise", "Pistolas Taser y cámaras corporales para policías.", "Industriales"),
    "AXP": ("American Express", "Tarjetas de crédito premium y viajes.", "Finanzas"),
    "AZN": ("AstraZeneca", "Farmacéutica británico-sueca: oncología y vacunas.", "Salud"),
    "AZO": ("AutoZone", "Repuestos y accesorios para automóviles.", "Consumo cíclico"),
    "BA": ("Boeing", "Aviones comerciales, defensa y espacio.", "Industriales"),
    "BABA": ("Alibaba", "Comercio electrónico y nube de China.", "Consumo cíclico"),
    "BAC": ("Bank of America", "Segundo mayor banco de EE. UU.", "Finanzas"),
    "BALL": ("Ball Corporation", "Latas de aluminio para bebidas.", "Materiales"),
    "BAP": ("Credicorp", "Grupo financiero peruano con el Banco de Crédito del Perú.", "Finanzas"),
    "BAX": ("Baxter International", "Productos hospitalarios: infusión, diálisis y nutrición.", "Salud"),
    "BBAI": ("BigBear.ai", "Análisis de datos e IA para defensa y gobierno.", "Tecnología"),
    "BBVA": ("BBVA", "Banco español con fuerte presencia en México y Colombia.", "Finanzas"),
    "BBY": ("Best Buy", "Tiendas de electrónica y electrodomésticos.", "Consumo cíclico"),
    "BDX": ("Becton Dickinson", "Jeringas, agujas y equipos de diagnóstico médico.", "Salud"),
    "BE": ("Bloom Energy", "Celdas de combustible para generar electricidad en sitio.", "Industriales"),
    "BEN": ("Franklin Resources", "Gestión de fondos de inversión Franklin Templeton.", "Finanzas"),
    "BF-B": ("Brown-Forman", "Licores: Jack Daniel's y Woodford Reserve.", "Consumo básico"),
    "BG": ("Bunge Global", "Procesamiento y comercio de granos y aceites vegetales.", "Consumo básico"),
    "BHP": ("BHP Group", "Minera: cobre, hierro y carbón, de Australia.", "Materiales"),
    "BIDU": ("Baidu", "Buscador de internet de China y empresa de IA.", "Comunicación"),
    "BIIB": ("Biogen", "Biotecnológica con tratamientos neurológicos como esclerosis múltiple.", "Salud"),
    "BKNG": ("Booking Holdings", "Reservas de viaje en línea: Booking.com y Kayak.", "Consumo cíclico"),
    "BKR": ("Baker Hughes", "Equipos y servicios para la industria del petróleo y gas.", "Energía"),
    "BLK": ("BlackRock", "La mayor gestora de inversiones del mundo, dueña de los ETF iShares.", "Finanzas"),
    "BMY": ("Bristol-Myers Squibb", "Farmacéutica: oncología, inmunología y enfermedades cardiovasculares.", "Salud"),
    "BNY": ("BNY Mellon", "Banco de custodia y gestión de activos.", "Finanzas"),
    "BP": ("BP", "Petrolera y energética británica.", "Energía"),
    "BR": ("Broadridge Financial Solutions", "Tecnología de comunicaciones y votación para inversionistas.", "Industriales"),
    "BRK-B": ("Berkshire Hathaway", "Conglomerado de Warren Buffett: seguros, ferrocarril y energía.", "Finanzas"),
    "BRO": ("Brown & Brown", "Corretaje de seguros.", "Finanzas"),
    "BSX": ("Boston Scientific", "Dispositivos médicos para el corazón y procedimientos poco invasivos.", "Salud"),
    "BX": ("Blackstone", "Gestora de inversiones alternativas: capital privado e inmobiliario.", "Finanzas"),
    "BXP": ("BXP", "Edificios de oficinas de lujo en grandes ciudades.", "Inmobiliario"),
    "C": ("Citigroup", "Banco global con fuerte presencia internacional.", "Finanzas"),
    "CAH": ("Cardinal Health", "Distribución de medicamentos y suministros médicos.", "Salud"),
    "CARR": ("Carrier Global", "Aire acondicionado, calefacción y refrigeración.", "Industriales"),
    "CASY": ("Casey's", "Tiendas de conveniencia con gasolina en zonas rurales.", "Consumo básico"),
    "CAT": ("Caterpillar", "Maquinaria de construcción y minería.", "Industriales"),
    "CB": ("Chubb", "Aseguradora global de seguros de propiedad y accidentes.", "Finanzas"),
    "CBOE": ("Cboe Global Markets", "Bolsa de opciones y del índice de volatilidad VIX.", "Finanzas"),
    "CBRE": ("CBRE Group", "Servicios inmobiliarios comerciales y corretaje.", "Inmobiliario"),
    "CCI": ("Crown Castle", "Torres de celulares y fibra óptica.", "Inmobiliario"),
    "CCL": ("Carnival Corporation", "La mayor operadora de cruceros del mundo.", "Consumo cíclico"),
    "CDNS": ("Cadence Design Systems", "Software de diseño electrónico para crear chips y circuitos.", "Tecnología"),
    "CDW": ("CDW Corporation", "Revendedor de tecnología para empresas y gobierno.", "Tecnología"),
    "CEG": ("Constellation Energy", "Mayor generadora de energía nuclear de EE. UU.", "Servicios públicos"),
    "CELH": ("Celsius Holdings", "Bebidas energéticas Celsius.", "Consumo básico"),
    "CF": ("CF Industries", "Fertilizantes de nitrógeno.", "Materiales"),
    "CFG": ("Citizens Financial Group", "Banco regional de EE. UU.", "Finanzas"),
    "CHD": ("Church & Dwight", "Arm & Hammer y productos de consumo de marcas conocidas.", "Consumo básico"),
    "CHRW": ("C.H. Robinson", "Logística y corretaje de transporte de carga.", "Industriales"),
    "CHTR": ("Charter Communications", "Internet y televisión por cable bajo la marca Spectrum.", "Comunicación"),
    "CHWY": ("Chewy", "Tienda en línea de productos para mascotas.", "Consumo cíclico"),
    "CI": ("Cigna Group", "Seguros de salud y gestión de farmacia.", "Salud"),
    "CIB": ("Bancolombia", "Mayor banco de Colombia.", "Finanzas"),
    "CIEN": ("Ciena", "Equipos de redes ópticas para transmitir datos.", "Tecnología"),
    "CIFR": ("Cipher Mining", "Minería de bitcoin y centros de datos.", "Finanzas"),
    "CINF": ("Cincinnati Financial", "Seguros de propiedad y accidentes.", "Finanzas"),
    "CL": ("Colgate-Palmolive", "Pasta dental, jabones y productos de cuidado personal.", "Consumo básico"),
    "CLSK": ("CleanSpark", "Minería de bitcoin con energía limpia.", "Finanzas"),
    "CLX": ("Clorox", "Lejía y productos de limpieza para el hogar.", "Consumo básico"),
    "CMCSA": ("Comcast", "Internet por cable, televisión, NBCUniversal y parques Universal.", "Comunicación"),
    "CME": ("CME Group", "Mayor mercado de futuros y derivados del mundo.", "Finanzas"),
    "CMG": ("Chipotle Mexican Grill", "Cadena de comida rápida mexicana.", "Consumo cíclico"),
    "CMI": ("Cummins", "Motores diésel y sistemas de energía.", "Industriales"),
    "CMS": ("CMS Energy", "Eléctrica y gas en Michigan.", "Servicios públicos"),
    "CNC": ("Centene Corporation", "Seguros de salud para programas públicos como Medicaid.", "Salud"),
    "CNP": ("CenterPoint Energy", "Eléctrica y gas en Texas e Indiana.", "Servicios públicos"),
    "COF": ("Capital One Financial", "Tarjetas de crédito y banca de consumo.", "Finanzas"),
    "COHR": ("Coherent", "Láseres y componentes ópticos.", "Tecnología"),
    "COIN": ("Coinbase", "Mayor plataforma de compra de criptomonedas en EE. UU.", "Finanzas"),
    "COO": ("Cooper Companies", "Lentes de contacto y salud de la mujer.", "Salud"),
    "COP": ("ConocoPhillips", "Exploración y producción de petróleo y gas.", "Energía"),
    "COR": ("Cencora", "Distribución mayorista de medicamentos.", "Salud"),
    "COST": ("Costco Wholesale", "Almacenes de membresía con precios al por mayor.", "Consumo básico"),
    "CPAY": ("Corpay", "Pagos corporativos y tarjetas de combustible para flotas.", "Finanzas"),
    "CPRT": ("Copart", "Subastas en línea de autos siniestrados.", "Industriales"),
    "CPT": ("Camden Property Trust", "Apartamentos de alquiler en el sur y oeste de EE. UU.", "Inmobiliario"),
    "CRH": ("CRH", "Materiales de construcción: cemento, asfalto y agregados.", "Materiales"),
    "CRL": ("Charles River Laboratories", "Servicios de investigación para el desarrollo de fármacos.", "Salud"),
    "CRM": ("Salesforce", "Software de gestión de clientes en la nube.", "Tecnología"),
    "CRWD": ("CrowdStrike", "Seguridad de dispositivos en la nube.", "Tecnología"),
    "CSCO": ("Cisco Systems", "Equipos de redes, seguridad y colaboración.", "Tecnología"),
    "CSGP": ("CoStar Group", "Datos e información inmobiliaria comercial.", "Inmobiliario"),
    "CSX": ("CSX Corporation", "Ferrocarril de carga en el este de EE. UU.", "Industriales"),
    "CTAS": ("Cintas Corporation", "Uniformes y servicios de higiene para empresas.", "Industriales"),
    "CTSH": ("Cognizant Technology", "Servicios de tecnología y consultoría.", "Tecnología"),
    "CVNA": ("Carvana", "Venta de autos usados en línea.", "Consumo cíclico"),
    "CVS": ("CVS Health", "Farmacias, seguros de salud Aetna y clínicas.", "Salud"),
    "CVX": ("Chevron", "Petrolera estadounidense integrada.", "Energía"),
    "CX": ("Cemex", "Cemento y materiales de construcción de México.", "Materiales"),
    "D": ("Dominion Energy", "Eléctrica y gas en Virginia y las Carolinas.", "Servicios públicos"),
    "DAL": ("Delta Air Lines", "Aerolínea estadounidense de pasajeros y carga.", "Industriales"),
    "DASH": ("DoorDash", "Plataforma de entrega de comida a domicilio.", "Consumo cíclico"),
    "DD": ("DuPont de Nemours", "Materiales especializados para electrónica y agua.", "Industriales"),
    "DDOG": ("Datadog", "Monitoreo de aplicaciones y servidores en la nube.", "Tecnología"),
    "DE": ("Deere & Company", "Maquinaria agrícola y de construcción John Deere.", "Industriales"),
    "DECK": ("Deckers Outdoor", "Calzado: UGG y HOKA.", "Consumo cíclico"),
    "DELL": ("Dell Technologies", "Computadores, servidores y almacenamiento para empresas y consumidores.", "Tecnología"),
    "DEO": ("Diageo", "Licores: Johnnie Walker, Guinness y Smirnoff.", "Consumo básico"),
    "DG": ("Dollar General", "Tiendas de descuento en zonas rurales y pequeños pueblos de EE. UU.", "Consumo básico"),
    "DGX": ("Quest Diagnostics", "Laboratorios de análisis clínicos.", "Salud"),
    "DHI": ("D.R. Horton", "Mayor constructora de viviendas de EE. UU.", "Consumo cíclico"),
    "DHR": ("Danaher Corporation", "Instrumentos científicos, diagnóstico y biotecnología.", "Salud"),
    "DIS": ("Walt Disney", "Parques, cine, Disney+ y televisión ESPN.", "Comunicación"),
    "DKNG": ("DraftKings", "Apuestas deportivas y casino en línea.", "Consumo cíclico"),
    "DLR": ("Digital Realty", "Centros de datos.", "Inmobiliario"),
    "DLTR": ("Dollar Tree", "Tiendas de descuento con precios muy bajos.", "Consumo básico"),
    "DOC": ("Healthpeak Properties", "Inmuebles de salud: laboratorios y consultorios.", "Inmobiliario"),
    "DOCU": ("DocuSign", "Firma electrónica y gestión de acuerdos.", "Tecnología"),
    "DOV": ("Dover Corporation", "Equipos industriales diversificados.", "Industriales"),
    "DOW": ("Dow Inc.", "Químicos y plásticos para industria y consumo.", "Materiales"),
    "DPZ": ("Domino's Pizza", "Cadena mundial de pizza a domicilio.", "Consumo cíclico"),
    "DRI": ("Darden Restaurants", "Restaurantes como Olive Garden y LongHorn.", "Consumo cíclico"),
    "DTE": ("DTE Energy", "Eléctrica y gas en Michigan.", "Servicios públicos"),
    "DUK": ("Duke Energy", "Eléctrica y gas en las Carolinas y Florida.", "Servicios públicos"),
    "DVA": ("DaVita", "Centros de diálisis para enfermos de riñón.", "Salud"),
    "DVN": ("Devon Energy", "Exploración y producción de petróleo y gas.", "Energía"),
    "DXCM": ("DexCom", "Monitores continuos de glucosa para diabéticos.", "Salud"),
    "EA": ("Electronic Arts", "Videojuegos como FIFA, The Sims y Battlefield.", "Comunicación"),
    "EBAY": ("eBay", "Mercado en línea de compra y venta entre personas y empresas.", "Consumo cíclico"),
    "EC": ("Ecopetrol", "Petrolera estatal de Colombia.", "Energía"),
    "ECHO": ("EchoStar", "Comunicaciones satelitales y espectro inalámbrico.", "Comunicación"),
    "ECL": ("Ecolab", "Productos de limpieza, higiene y tratamiento de agua para empresas.", "Materiales"),
    "ED": ("Consolidated Edison", "Eléctrica y gas de la ciudad de Nueva York.", "Servicios públicos"),
    "EFX": ("Equifax", "Buró de crédito e información de consumidores.", "Industriales"),
    "EG": ("Everest Group", "Reaseguros y seguros especializados.", "Finanzas"),
    "EIX": ("Edison International", "Eléctrica del sur de California.", "Servicios públicos"),
    "EL": ("Estée Lauder", "Cosméticos y perfumes de lujo.", "Consumo básico"),
    "ELV": ("Elevance Health", "Aseguradora de salud, dueña de Anthem y Blue Cross en varios estados.", "Salud"),
    "EME": ("EMCOR Group", "Contratista de sistemas eléctricos y mecánicos.", "Industriales"),
    "EMR": ("Emerson Electric", "Automatización industrial y control de procesos.", "Industriales"),
    "ENPH": ("Enphase Energy", "Microinversores y baterías para energía solar residencial.", "Energía"),
    "EOG": ("EOG Resources", "Exploración y producción de petróleo y gas de esquisto.", "Energía"),
    "EQIX": ("Equinix", "Centros de datos neutrales que alquilan espacio e interconexión.", "Inmobiliario"),
    "EQT": ("EQT Corporation", "Productor de gas natural en los montes Apalaches.", "Energía"),
    "ERIE": ("Erie Indemnity", "Gestión de la aseguradora Erie Insurance.", "Finanzas"),
    "ES": ("Eversource Energy", "Eléctrica y gas en Nueva Inglaterra.", "Servicios públicos"),
    "ESS": ("Essex Property Trust", "Apartamentos en la costa oeste de EE. UU.", "Inmobiliario"),
    "ETN": ("Eaton Corporation", "Equipos eléctricos y gestión de energía.", "Industriales"),
    "ETR": ("Entergy", "Eléctrica en el sur de EE. UU. con energía nuclear.", "Servicios públicos"),
    "ETSY": ("Etsy", "Mercado en línea de artesanías y productos únicos.", "Consumo cíclico"),
    "EVRG": ("Evergy", "Eléctrica en Kansas y Misuri.", "Servicios públicos"),
    "EW": ("Edwards Lifesciences", "Válvulas cardíacas y monitoreo hemodinámico.", "Salud"),
    "EXC": ("Exelon", "Distribución eléctrica en el noreste y medio oeste.", "Servicios públicos"),
    "EXE": ("Expand Energy", "Mayor productora de gas natural de EE. UU.", "Energía"),
    "EXPD": ("Expeditors International", "Logística y transporte de carga global.", "Industriales"),
    "EXPE": ("Expedia Group", "Viajes en línea: Expedia, Hoteles.com y Vrbo.", "Consumo cíclico"),
    "EXR": ("Extra Space Storage", "Bodegas de autoalmacenamiento.", "Inmobiliario"),
    "F": ("Ford Motor", "Autos, camionetas y vehículos eléctricos.", "Consumo cíclico"),
    "FANG": ("Diamondback Energy", "Petróleo y gas en la cuenca Pérmica.", "Energía"),
    "FAST": ("Fastenal", "Distribución de tornillos, herramientas y suministros industriales.", "Industriales"),
    "FCX": ("Freeport-McMoRan", "Minería de cobre, oro y molibdeno.", "Materiales"),
    "FDS": ("FactSet", "Datos financieros y herramientas de análisis para inversionistas.", "Finanzas"),
    "FDX": ("FedEx Corporation", "Mensajería y paquetería internacional.", "Industriales"),
    "FDXF": ("FedEx Freight", "Transporte de carga por carretera, separada de FedEx.", "Industriales"),
    "FE": ("FirstEnergy", "Eléctrica en Ohio, Pensilvania y alrededores.", "Servicios públicos"),
    "FERG": ("Ferguson Enterprises", "Distribución de tuberías, plomería y calefacción.", "Industriales"),
    "FFIV": ("F5", "Equipos y software para entregar aplicaciones de forma segura.", "Tecnología"),
    "FICO": ("Fair Isaac Corporation", "Puntaje de crédito FICO y software de decisiones.", "Tecnología"),
    "FIS": ("Fidelity National Information Services", "Software y procesamiento de pagos para bancos.", "Finanzas"),
    "FISV": ("Fiserv", "Tecnología de pagos y software para bancos, con Clover.", "Finanzas"),
    "FITB": ("Fifth Third Bancorp", "Banco regional del medio oeste de EE. UU.", "Finanzas"),
    "FIX": ("Comfort Systems USA", "Instalación de aire acondicionado y sistemas mecánicos.", "Industriales"),
    "FLEX": ("Flex", "Manufactura electrónica por contrato.", "Tecnología"),
    "FMX": ("Fomento Económico Mexicano", "Coca-Cola FEMSA y tiendas OXXO de México.", "Consumo básico"),
    "FOXA": ("Fox Corporation", "Televisión y noticias: Fox News y Fox Sports.", "Comunicación"),
    "FRT": ("Federal Realty", "Centros comerciales de calidad en zonas de alto ingreso.", "Inmobiliario"),
    "FSLR": ("First Solar", "Paneles solares fabricados en EE. UU.", "Energía"),
    "FTNT": ("Fortinet", "Ciberseguridad: cortafuegos y protección de redes.", "Tecnología"),
    "FTV": ("Fortive", "Instrumentos industriales y software.", "Industriales"),
    "GD": ("General Dynamics", "Defensa: submarinos, tanques y aviones Gulfstream.", "Industriales"),
    "GDDY": ("GoDaddy", "Registro de dominios y alojamiento web.", "Tecnología"),
    "GE": ("GE Aerospace", "Motores de aviones comerciales y militares.", "Industriales"),
    "GEHC": ("GE Healthcare", "Equipos de imágenes médicas y diagnóstico.", "Salud"),
    "GEN": ("Gen Digital", "Software de seguridad al consumidor: Norton y Avast.", "Tecnología"),
    "GEV": ("GE Vernova", "Turbinas, redes eléctricas y equipos de energía.", "Industriales"),
    "GILD": ("Gilead Sciences", "Biotecnológica líder en tratamientos contra el VIH y la hepatitis.", "Salud"),
    "GIS": ("General Mills", "Alimentos empacados: cereales Cheerios, Häagen-Dazs y Pillsbury.", "Consumo básico"),
    "GL": ("Globe Life", "Seguros de vida y de salud.", "Finanzas"),
    "GLW": ("Corning", "Vidrio especial, como Gorilla Glass y fibra óptica.", "Tecnología"),
    "GM": ("General Motors", "Autos: Chevrolet, GMC y Cadillac.", "Consumo cíclico"),
    "GNRC": ("Generac", "Generadores eléctricos de respaldo.", "Industriales"),
    "GOOGL": ("Alphabet", "Matriz de Google: búsqueda, YouTube, Android y nube.", "Comunicación"),
    "GPC": ("Genuine Parts", "Repuestos de autos, marca NAPA, y suministros industriales.", "Consumo cíclico"),
    "GPN": ("Global Payments", "Procesamiento de pagos para comercios.", "Finanzas"),
    "GRMN": ("Garmin", "GPS, relojes deportivos y electrónica de aviación.", "Consumo cíclico"),
    "GS": ("Goldman Sachs", "Banca de inversión y gestión de patrimonio.", "Finanzas"),
    "GWW": ("W. W. Grainger", "Distribución de suministros industriales.", "Industriales"),
    "HAL": ("Halliburton", "Servicios y equipos para campos petroleros.", "Energía"),
    "HAS": ("Hasbro", "Juguetes y juegos: Monopoly, Transformers y Magic.", "Consumo cíclico"),
    "HBAN": ("Huntington Bancshares", "Banco regional del medio oeste de EE. UU.", "Finanzas"),
    "HCA": ("HCA Healthcare", "Mayor operadora de hospitales de EE. UU.", "Salud"),
    "HD": ("Home Depot", "Mayor cadena de mejoramiento del hogar.", "Consumo cíclico"),
    "HDB": ("HDFC Bank", "Mayor banco privado de la India.", "Finanzas"),
    "HIG": ("The Hartford", "Seguros de propiedad, accidentes y beneficios a empleados.", "Finanzas"),
    "HII": ("Huntington Ingalls", "Constructora de buques de guerra y submarinos.", "Industriales"),
    "HIMS": ("Hims & Hers Health", "Telemedicina y tratamientos de venta directa al consumidor.", "Salud"),
    "HLT": ("Hilton Worldwide", "Cadena global de hoteles Hilton y marcas asociadas.", "Consumo cíclico"),
    "HON": ("Honeywell Technologies", "Automatización de edificios y tecnologías industriales.", "Industriales"),
    "HONA": ("Honeywell Aerospace", "Piezas y sistemas para aviones, separada de Honeywell en 2026.", "Industriales"),
    "HOOD": ("Robinhood Markets", "Plataforma de inversión sin comisiones.", "Finanzas"),
    "HPE": ("Hewlett Packard Enterprise", "Servidores, redes y nube para empresas.", "Tecnología"),
    "HPQ": ("HP Inc.", "Computadores personales e impresoras.", "Tecnología"),
    "HRL": ("Hormel Foods", "Carnes procesadas y alimentos: Spam y Jennie-O.", "Consumo básico"),
    "HSBC": ("HSBC Holdings", "Banco internacional con sede en Londres y fuerte presencia en Asia.", "Finanzas"),
    "HSIC": ("Henry Schein", "Distribución de productos dentales y médicos.", "Salud"),
    "HST": ("Host Hotels & Resorts", "Hoteles y resorts de lujo.", "Inmobiliario"),
    "HSY": ("Hershey", "Chocolates y dulces: Hershey's y Reese's.", "Consumo básico"),
    "HUBB": ("Hubbell", "Equipos eléctricos y de servicios públicos.", "Industriales"),
    "HUBS": ("HubSpot", "Software de marketing, ventas y atención al cliente.", "Tecnología"),
    "HUM": ("Humana", "Seguros de salud, en especial Medicare Advantage.", "Salud"),
    "HWM": ("Howmet Aerospace", "Piezas de metal avanzadas para motores y aviones.", "Industriales"),
    "IBKR": ("Interactive Brokers", "Corredora de bolsa para traders profesionales.", "Finanzas"),
    "IBM": ("IBM", "Computación en la nube híbrida, consultoría e inteligencia artificial.", "Tecnología"),
    "IBN": ("ICICI Bank", "Banco privado grande de la India.", "Finanzas"),
    "ICE": ("Intercontinental Exchange", "Dueña de la Bolsa de Nueva York y otros mercados.", "Finanzas"),
    "IDXX": ("IDEXX Laboratories", "Diagnóstico y equipos para veterinarios.", "Salud"),
    "IEX": ("IDEX Corporation", "Bombas y equipos de fluidos especializados.", "Industriales"),
    "IFF": ("International Flavors & Fragrances", "Sabores y fragancias para alimentos y perfumes.", "Materiales"),
    "ILMN": ("Illumina", "Secuenciadores de ADN para genómica.", "Salud"),
    "INCY": ("Incyte", "Biotecnológica con fármacos contra cáncer e inflamación.", "Salud"),
    "INFY": ("Infosys", "Consultoría y servicios de tecnología de la India.", "Tecnología"),
    "INTC": ("Intel", "Procesadores para computadores y servidores, y fabricación de chips.", "Tecnología"),
    "INTU": ("Intuit", "TurboTax, QuickBooks y finanzas personales.", "Tecnología"),
    "INVH": ("Invitation Homes", "Casas unifamiliares en alquiler.", "Inmobiliario"),
    "IONQ": ("IonQ", "Computación cuántica con iones atrapados.", "Tecnología"),
    "IP": ("International Paper", "Papel y cartón para empaques.", "Materiales"),
    "IQV": ("IQVIA", "Datos y ensayos clínicos para la industria farmacéutica.", "Salud"),
    "IR": ("Ingersoll Rand", "Compresores y equipos industriales.", "Industriales"),
    "IREN": ("IREN", "Minería de bitcoin y centros de datos de IA.", "Finanzas"),
    "IRM": ("Iron Mountain", "Almacenamiento de documentos y centros de datos.", "Inmobiliario"),
    "ISRG": ("Intuitive Surgical", "Robots quirúrgicos da Vinci para cirugía mínimamente invasiva.", "Salud"),
    "IT": ("Gartner", "Investigación y consultoría de tecnología.", "Tecnología"),
    "ITUB": ("Itaú Unibanco", "Mayor banco privado de Brasil.", "Finanzas"),
    "ITW": ("Illinois Tool Works", "Piezas y equipos industriales diversificados.", "Industriales"),
    "IVZ": ("Invesco", "Gestora de inversiones y fondos.", "Finanzas"),
    "J": ("Jacobs Solutions", "Ingeniería, consultoría y proyectos de infraestructura.", "Industriales"),
    "JBHT": ("J.B. Hunt", "Transporte de carga intermodal y camiones.", "Industriales"),
    "JBL": ("Jabil", "Manufactura electrónica por contrato.", "Tecnología"),
    "JCI": ("Johnson Controls", "Sistemas de climatización y seguridad para edificios.", "Industriales"),
    "JD": ("JD.com", "Comercio electrónico y logística de China.", "Consumo cíclico"),
    "JKHY": ("Jack Henry & Associates", "Software bancario para bancos pequeños.", "Finanzas"),
    "JNJ": ("Johnson & Johnson", "Medicamentos y dispositivos médicos.", "Salud"),
    "JOBY": ("Joby Aviation", "Taxis aéreos eléctricos de despegue vertical.", "Industriales"),
    "JPM": ("JPMorgan Chase", "Mayor banco de EE. UU.: banca comercial y de inversión.", "Finanzas"),
    "KDP": ("Keurig Dr Pepper", "Bebidas y máquinas de café Keurig.", "Consumo básico"),
    "KEY": ("KeyCorp", "Banco regional con presencia en el este y medio oeste.", "Finanzas"),
    "KEYS": ("Keysight Technologies", "Instrumentos de medición y prueba electrónica.", "Tecnología"),
    "KHC": ("Kraft Heinz", "Alimentos empacados: Heinz, Kraft y Oscar Mayer.", "Consumo básico"),
    "KIM": ("Kimco Realty", "Centros comerciales abiertos con supermercados.", "Inmobiliario"),
    "KKR": ("KKR & Co.", "Gestora de capital privado y fondos de inversión alternativos.", "Finanzas"),
    "KLAC": ("KLA Corporation", "Equipos que inspeccionan y miden defectos durante la fabricación de chips.", "Tecnología"),
    "KMB": ("Kimberly-Clark", "Papel higiénico, pañales y pañuelos: Kleenex, Huggies.", "Consumo básico"),
    "KMI": ("Kinder Morgan", "Gasoductos y almacenamiento de gas natural.", "Energía"),
    "KO": ("Coca-Cola", "Bebidas gaseosas y no alcohólicas a nivel mundial.", "Consumo básico"),
    "KR": ("Kroger", "Una de las mayores cadenas de supermercados de EE. UU.", "Consumo básico"),
    "KVUE": ("Kenvue", "Productos de consumo: Tylenol, Listerine y Band-Aid.", "Consumo básico"),
    "L": ("Loews Corporation", "Conglomerado con seguros, hoteles y gasoductos.", "Finanzas"),
    "LCID": ("Lucid Group", "Autos eléctricos de lujo.", "Consumo cíclico"),
    "LDOS": ("Leidos", "Servicios de tecnología y defensa para el gobierno.", "Industriales"),
    "LEN": ("Lennar", "Constructora de viviendas.", "Consumo cíclico"),
    "LH": ("Labcorp", "Laboratorios de análisis clínicos y diagnóstico.", "Salud"),
    "LHX": ("L3Harris Technologies", "Defensa: comunicaciones, sensores y electrónica militar.", "Industriales"),
    "LII": ("Lennox", "Aire acondicionado y calefacción residencial.", "Industriales"),
    "LIN": ("Linde", "Mayor productora mundial de gases industriales.", "Materiales"),
    "LITE": ("Lumentum", "Láseres y componentes ópticos para redes de datos.", "Tecnología"),
    "LLY": ("Eli Lilly", "Farmacéutica con fármacos para diabetes y obesidad.", "Salud"),
    "LMT": ("Lockheed Martin", "Defensa: aviones F-35 y misiles.", "Industriales"),
    "LNT": ("Alliant Energy", "Eléctrica y gas en el medio oeste de EE. UU.", "Servicios públicos"),
    "LOW": ("Lowe's", "Cadena de ferretería y mejoras del hogar.", "Consumo cíclico"),
    "LRCX": ("Lam Research", "Máquinas para fabricar chips, en especial grabado y depósito en obleas.", "Tecnología"),
    "LULU": ("Lululemon Athletica", "Ropa deportiva y de yoga de gama alta.", "Consumo cíclico"),
    "LUNR": ("Intuitive Machines", "Módulos de aterrizaje lunar y servicios espaciales.", "Industriales"),
    "LUV": ("Southwest Airlines", "Aerolínea de bajo costo con vuelos domésticos.", "Industriales"),
    "LVS": ("Las Vegas Sands", "Casinos y resorts en Macao y Singapur.", "Consumo cíclico"),
    "LYB": ("LyondellBasell", "Plásticos y químicos.", "Materiales"),
    "LYV": ("Live Nation", "Conciertos y venta de entradas con Ticketmaster.", "Comunicación"),
    "MA": ("Mastercard", "Red global de pagos con tarjetas.", "Finanzas"),
    "MAA": ("Mid-America Apartment", "Apartamentos en el sur de EE. UU.", "Inmobiliario"),
    "MAR": ("Marriott International", "Cadena de hoteles más grande del mundo.", "Consumo cíclico"),
    "MARA": ("MARA Holdings", "Minería de bitcoin, una de las mayores.", "Finanzas"),
    "MAS": ("Masco", "Grifería y productos para el hogar.", "Industriales"),
    "MC.PA": ("LVMH", "Grupo de lujo: Louis Vuitton, Dior y Moët Hennessy.", "Consumo cíclico"),
    "MCD": ("McDonald's", "Mayor cadena mundial de comida rápida.", "Consumo cíclico"),
    "MCHP": ("Microchip Technology", "Microcontroladores y chips para sistemas industriales y de automoción.", "Tecnología"),
    "MCK": ("McKesson", "Distribución mayorista de medicamentos.", "Salud"),
    "MCO": ("Moody's Corporation", "Calificadora de riesgo crediticio y análisis financiero.", "Finanzas"),
    "MDB": ("MongoDB", "Bases de datos para aplicaciones modernas.", "Tecnología"),
    "MDLZ": ("Mondelez International", "Snacks y galletas: Oreo, Cadbury y Toblerone.", "Consumo básico"),
    "MDT": ("Medtronic", "Dispositivos médicos: marcapasos, bombas de insulina y cirugía.", "Salud"),
    "MELI": ("MercadoLibre", "Comercio electrónico y pagos de Latinoamérica.", "Consumo cíclico"),
    "MET": ("MetLife", "Seguros de vida y rentas vitalicias.", "Finanzas"),
    "META": ("Meta Platforms", "Facebook, Instagram, WhatsApp y realidad virtual.", "Comunicación"),
    "MGM": ("MGM Resorts", "Casinos y hoteles en Las Vegas.", "Consumo cíclico"),
    "MKC": ("McCormick", "Especias y condimentos.", "Consumo básico"),
    "MLM": ("Martin Marietta Materials", "Agregados de construcción: grava y piedra.", "Materiales"),
    "MMM": ("3M", "Conglomerado industrial: adhesivos, Post-it y materiales avanzados.", "Industriales"),
    "MNST": ("Monster Beverage", "Bebidas energéticas Monster.", "Consumo básico"),
    "MO": ("Altria", "Tabaco: cigarrillos Marlboro en EE. UU.", "Consumo básico"),
    "MOS": ("Mosaic", "Fertilizantes de fosfato y potasa.", "Materiales"),
    "MPC": ("Marathon Petroleum", "Mayor refinadora de petróleo de EE. UU.", "Energía"),
    "MPWR": ("Monolithic Power Systems", "Chips de gestión de energía.", "Tecnología"),
    "MRK": ("Merck & Co.", "Farmacéutica: Keytruda y vacunas.", "Salud"),
    "MRNA": ("Moderna", "Medicamentos y vacunas basados en ARN mensajero.", "Salud"),
    "MRSH": ("Marsh McLennan", "Corretaje de seguros y consultoría de riesgos.", "Finanzas"),
    "MRVL": ("Marvell Technology", "Chips para redes, centros de datos y almacenamiento.", "Tecnología"),
    "MS": ("Morgan Stanley", "Banca de inversión y gestión de patrimonio.", "Finanzas"),
    "MSCI": ("MSCI", "Índices bursátiles y análisis de riesgo.", "Finanzas"),
    "MSFT": ("Microsoft", "Windows, Office, nube Azure e inteligencia artificial.", "Tecnología"),
    "MSI": ("Motorola Solutions", "Radios y tecnología de seguridad pública.", "Tecnología"),
    "MSTR": ("Strategy", "Software, y mayor tenedora corporativa de bitcoin.", "Finanzas"),
    "MTB": ("M&T Bank", "Banco regional del noreste de EE. UU.", "Finanzas"),
    "MTD": ("Mettler-Toledo", "Balanzas y equipos de precisión para laboratorios.", "Salud"),
    "MU": ("Micron Technology", "Memorias DRAM y almacenamiento flash.", "Tecnología"),
    "MUFG": ("Mitsubishi UFJ Financial", "Mayor grupo bancario de Japón.", "Finanzas"),
    "NCLH": ("Norwegian Cruise Line", "Cruceros de pasajeros.", "Consumo cíclico"),
    "NDAQ": ("Nasdaq", "Bolsa de valores y tecnología de mercados.", "Finanzas"),
    "NDSN": ("Nordson", "Equipos de precisión para aplicar adhesivos y recubrimientos.", "Industriales"),
    "NEE": ("NextEra Energy", "Mayor generadora de energía eólica y solar de EE. UU.", "Servicios públicos"),
    "NEM": ("Newmont", "Mayor minera de oro del mundo.", "Materiales"),
    "NESN.SW": ("Nestlé", "Alimentos y bebidas: Nescafé, KitKat y Nespresso.", "Consumo básico"),
    "NET": ("Cloudflare", "Seguridad y velocidad para sitios web.", "Tecnología"),
    "NFLX": ("Netflix", "Plataforma de streaming de series y películas.", "Comunicación"),
    "NI": ("NiSource", "Gas y electricidad en el medio oeste.", "Servicios públicos"),
    "NIO": ("NIO", "Autos eléctricos chinos de gama alta.", "Consumo cíclico"),
    "NKE": ("Nike", "Calzado y ropa deportiva.", "Consumo cíclico"),
    "NOC": ("Northrop Grumman", "Defensa y aeroespacio: bombardero B-21 y sistemas espaciales.", "Industriales"),
    "NOW": ("ServiceNow", "Software de flujos de trabajo y automatización para empresas.", "Tecnología"),
    "NRG": ("NRG Energy", "Generación y venta de electricidad.", "Servicios públicos"),
    "NSC": ("Norfolk Southern", "Ferrocarril de carga en el este de EE. UU.", "Industriales"),
    "NTAP": ("NetApp", "Almacenamiento y gestión de datos.", "Tecnología"),
    "NTRS": ("Northern Trust", "Custodia de activos y banca privada.", "Finanzas"),
    "NU": ("Nu Holdings", "Nubank: banco digital de Latinoamérica.", "Finanzas"),
    "NUE": ("Nucor Corporation", "Mayor productora de acero de EE. UU., con reciclaje de chatarra.", "Materiales"),
    "NVDA": ("Nvidia", "Chips gráficos y de inteligencia artificial, líder del sector.", "Tecnología"),
    "NVO": ("Novo Nordisk", "Farmacéutica danesa: insulina y fármacos para obesidad.", "Salud"),
    "NVR": ("NVR", "Constructora de viviendas.", "Consumo cíclico"),
    "NVS": ("Novartis", "Farmacéutica suiza de medicamentos innovadores.", "Salud"),
    "NWSA": ("News Corporation", "Medios: Wall Street Journal, The Times y HarperCollins.", "Comunicación"),
    "NXPI": ("NXP Semiconductors", "Chips para automóviles, seguridad y dispositivos conectados.", "Tecnología"),
    "O": ("Realty Income", "Inmobiliaria que paga dividendos mensuales, con locales alquilados.", "Inmobiliario"),
    "ODFL": ("Old Dominion Freight Line", "Transporte de carga por carretera.", "Industriales"),
    "OKE": ("Oneok", "Transporte y procesamiento de gas natural y líquidos.", "Energía"),
    "OKTA": ("Okta", "Gestión de identidad y acceso: inicio de sesión único para empresas.", "Tecnología"),
    "OMC": ("Omnicom", "Publicidad y marketing global.", "Comunicación"),
    "ON": ("ON Semiconductor", "Chips para automóviles y energía.", "Tecnología"),
    "ORCL": ("Oracle", "Software y bases de datos empresariales, y nube.", "Tecnología"),
    "ORLY": ("O'Reilly Automotive", "Repuestos y accesorios para automóviles.", "Consumo cíclico"),
    "OTIS": ("Otis Worldwide", "Ascensores y escaleras mecánicas.", "Industriales"),
    "OXY": ("Occidental Petroleum", "Petróleo y gas, con captura de carbono; Berkshire es su gran accionista.", "Energía"),
    "P": ("Everpure", "Tecnología de almacenamiento y datos, que salió de Pure Storage.", "Tecnología"),
    "PANW": ("Palo Alto Networks", "Ciberseguridad empresarial y cortafuegos.", "Tecnología"),
    "PAYX": ("Paychex", "Nómina y recursos humanos para pequeñas empresas.", "Industriales"),
    "PBR": ("Petrobras", "Petrolera estatal de Brasil.", "Energía"),
    "PCAR": ("PACCAR", "Camiones Kenworth y Peterbilt.", "Industriales"),
    "PCG": ("PG&E", "Eléctrica y gas del norte de California.", "Servicios públicos"),
    "PDD": ("PDD Holdings", "Temu y Pinduoduo, comercio electrónico.", "Consumo cíclico"),
    "PEG": ("Public Service Enterprise Group", "Eléctrica y gas de Nueva Jersey.", "Servicios públicos"),
    "PEP": ("PepsiCo", "Bebidas y snacks: Pepsi, Lay's y Gatorade.", "Consumo básico"),
    "PFE": ("Pfizer", "Farmacéutica y vacunas, incluida la de COVID-19.", "Salud"),
    "PFG": ("Principal Financial", "Pensiones, seguros y gestión de activos.", "Finanzas"),
    "PG": ("Procter & Gamble", "Marcas de consumo: Pampers, Gillette y Tide.", "Consumo básico"),
    "PGR": ("Progressive Corporation", "Seguros de automóvil, con venta directa y en línea.", "Finanzas"),
    "PH": ("Parker-Hannifin", "Sistemas hidráulicos y de control de movimiento.", "Industriales"),
    "PHM": ("PulteGroup", "Constructora de viviendas.", "Consumo cíclico"),
    "PINS": ("Pinterest", "Red social de imágenes e inspiración.", "Comunicación"),
    "PKG": ("Packaging Corporation of America", "Cajas de cartón corrugado.", "Materiales"),
    "PLD": ("Prologis", "Bodegas y centros logísticos, el mayor propietario del mundo.", "Inmobiliario"),
    "PLTR": ("Palantir Technologies", "Análisis de datos e inteligencia artificial para gobiernos y empresas.", "Tecnología"),
    "PLUG": ("Plug Power", "Celdas de combustible e hidrógeno.", "Energía"),
    "PM": ("Philip Morris International", "Tabaco y productos sin humo, fuera de EE. UU.", "Consumo básico"),
    "PNC": ("PNC Financial Services", "Banco regional con banca personal, empresarial y gestión de patrimonio.", "Finanzas"),
    "PNR": ("Pentair", "Tratamiento y bombeo de agua.", "Industriales"),
    "PNW": ("Pinnacle West", "Eléctrica de Arizona.", "Servicios públicos"),
    "PODD": ("Insulet", "Bomba de insulina Omnipod sin tubos.", "Salud"),
    "PPG": ("PPG Industries", "Pinturas y recubrimientos industriales.", "Materiales"),
    "PPL": ("PPL Corporation", "Eléctrica en Pensilvania y Kentucky.", "Servicios públicos"),
    "PRU": ("Prudential Financial", "Seguros de vida y gestión de inversiones.", "Finanzas"),
    "PSA": ("Public Storage", "Bodegas de autoalmacenamiento para alquilar.", "Inmobiliario"),
    "PSX": ("Phillips 66", "Refinación de petróleo, químicos y gasolineras.", "Energía"),
    "PTC": ("PTC", "Software de diseño industrial y gestión de productos.", "Tecnología"),
    "PWR": ("Quanta Services", "Construcción de líneas eléctricas y redes de energía.", "Industriales"),
    "PYPL": ("PayPal", "Pagos digitales y billetera Venmo.", "Finanzas"),
    "Q": ("Qnity Electronics", "Materiales para fabricar chips, que salió de DuPont.", "Tecnología"),
    "QCOM": ("Qualcomm", "Chips Snapdragon para teléfonos y patentes de conectividad móvil.", "Tecnología"),
    "QUBT": ("Quantum Computing Inc.", "Tecnología cuántica y fotónica.", "Tecnología"),
    "RBLX": ("Roblox", "Plataforma de juegos creados por usuarios.", "Tecnología"),
    "RCL": ("Royal Caribbean Group", "Cruceros de pasajeros.", "Consumo cíclico"),
    "RDDT": ("Reddit", "Red social de foros y comunidades.", "Comunicación"),
    "REG": ("Regency Centers", "Centros comerciales con supermercados.", "Inmobiliario"),
    "REGN": ("Regeneron Pharmaceuticals", "Biotecnológica con fármacos para la vista, el asma y el cáncer.", "Salud"),
    "RELIANCE.NS": ("Reliance Industries", "Conglomerado indio: petróleo, telecomunicaciones y comercio.", "Energía"),
    "RF": ("Regions Financial", "Banco regional del sur de EE. UU.", "Finanzas"),
    "RGTI": ("Rigetti Computing", "Computación cuántica con chips superconductores.", "Tecnología"),
    "RIO": ("Rio Tinto", "Minera de hierro, aluminio y cobre.", "Materiales"),
    "RIOT": ("Riot Platforms", "Minería de bitcoin.", "Finanzas"),
    "RIVN": ("Rivian", "Camionetas y furgonetas eléctricas.", "Consumo cíclico"),
    "RJF": ("Raymond James", "Corretaje y gestión patrimonial.", "Finanzas"),
    "RKLB": ("Rocket Lab", "Lanzamiento de cohetes pequeños y fabricación de satélites.", "Industriales"),
    "RL": ("Ralph Lauren", "Ropa y accesorios de moda de gama alta.", "Consumo cíclico"),
    "RMD": ("ResMed", "Equipos para tratar la apnea del sueño.", "Salud"),
    "ROK": ("Rockwell Automation", "Automatización industrial.", "Industriales"),
    "ROKU": ("Roku", "Plataforma de streaming y televisores inteligentes.", "Comunicación"),
    "ROL": ("Rollins", "Control de plagas Orkin.", "Industriales"),
    "ROP": ("Roper Technologies", "Software especializado y tecnología industrial.", "Tecnología"),
    "ROST": ("Ross Stores", "Cadena de tiendas de ropa y hogar a precios de descuento.", "Consumo cíclico"),
    "RSG": ("Republic Services", "Recolección y reciclaje de residuos.", "Industriales"),
    "RTX": ("RTX Corporation", "Defensa y aeroespacio: Raytheon, Pratt & Whitney y Collins.", "Industriales"),
    "RVTY": ("Revvity", "Diagnóstico e instrumentos para ciencias de la vida.", "Salud"),
    "RY": ("Royal Bank of Canada", "Mayor banco de Canadá.", "Finanzas"),
    "SAN": ("Banco Santander", "Banco español con gran presencia en Latinoamérica.", "Finanzas"),
    "SAP": ("SAP", "Software empresarial alemán para gestión de empresas.", "Tecnología"),
    "SBAC": ("SBA Communications", "Torres de comunicaciones celulares.", "Inmobiliario"),
    "SBUX": ("Starbucks", "Mayor cadena mundial de cafeterías.", "Consumo cíclico"),
    "SCHW": ("Charles Schwab", "Corredora de bolsa y plataforma de inversión para particulares.", "Finanzas"),
    "SHEL": ("Shell", "Petrolera y de gas británica.", "Energía"),
    "SHOP": ("Shopify", "Plataforma para crear tiendas en línea.", "Tecnología"),
    "SHW": ("Sherwin-Williams", "Pinturas y recubrimientos.", "Materiales"),
    "SJM": ("J.M. Smucker", "Alimentos de marca: café Folgers, Jif y Smucker's.", "Consumo básico"),
    "SKYD": ("Skydance Corporation", "Cine, televisión y streaming: Paramount, CBS y Warner Bros. tras la fusión; antes cotizaba como PSKY.", "Comunicación"),
    "SLB": ("Schlumberger", "Mayor empresa de servicios petroleros del mundo.", "Energía"),
    "SMCI": ("Super Micro Computer", "Servidores de alto rendimiento para inteligencia artificial.", "Tecnología"),
    "SNA": ("Snap-on", "Herramientas profesionales para mecánicos.", "Industriales"),
    "SNAP": ("Snap", "Snapchat y gafas de realidad aumentada.", "Comunicación"),
    "SNDK": ("Sandisk", "Memorias flash y almacenamiento.", "Tecnología"),
    "SNOW": ("Snowflake", "Almacenamiento y análisis de datos en la nube.", "Tecnología"),
    "SNPS": ("Synopsys", "Software para diseñar chips y verificar su funcionamiento.", "Tecnología"),
    "SNY": ("Sanofi", "Farmacéutica francesa: vacunas y medicamentos.", "Salud"),
    "SO": ("Southern Company", "Eléctrica con servicio en el sureste de EE. UU.", "Servicios públicos"),
    "SOFI": ("SoFi Technologies", "Banca digital, préstamos e inversión en una sola app.", "Finanzas"),
    "SOLV": ("Solventum", "Productos médicos y de salud, separada de 3M.", "Salud"),
    "SONY": ("Sony Group", "Electrónica, PlayStation, cine y música de Japón.", "Consumo cíclico"),
    "SOUN": ("SoundHound AI", "Inteligencia artificial de voz para autos y restaurantes.", "Tecnología"),
    "SPCX": ("SpaceX", "Cohetes reutilizables, satélites Starlink y exploración espacial; salió a bolsa en junio de 2026.", "Industriales"),
    "SPG": ("Simon Property Group", "Mayor dueña de centros comerciales de EE. UU.", "Inmobiliario"),
    "SPGI": ("S&P Global", "Calificaciones crediticias, datos e índices bursátiles como el S&P 500.", "Finanzas"),
    "SPOT": ("Spotify", "Plataforma de música y pódcast en streaming.", "Comunicación"),
    "SQM": ("SQM", "Litio y fertilizantes especiales de Chile.", "Materiales"),
    "SRE": ("Sempra", "Eléctrica y gas en California y energía en México.", "Servicios públicos"),
    "STE": ("Steris", "Esterilización y equipos para hospitales.", "Salud"),
    "STLD": ("Steel Dynamics", "Productora de acero.", "Materiales"),
    "STT": ("State Street", "Custodia de activos y gestión de inversiones.", "Finanzas"),
    "STX": ("Seagate Technology", "Discos duros y almacenamiento de datos.", "Tecnología"),
    "STZ": ("Constellation Brands", "Cervezas Corona y Modelo, vinos y licores.", "Consumo básico"),
    "SW": ("Smurfit WestRock", "Empaques de cartón y papel.", "Materiales"),
    "SWK": ("Stanley Black & Decker", "Herramientas eléctricas y manuales.", "Industriales"),
    "SWKS": ("Skyworks Solutions", "Chips de radiofrecuencia para teléfonos.", "Tecnología"),
    "SYF": ("Synchrony Financial", "Tarjetas de crédito de tiendas y consumo.", "Finanzas"),
    "SYK": ("Stryker Corporation", "Prótesis ortopédicas y equipos quirúrgicos.", "Salud"),
    "SYY": ("Sysco", "Distribuidor de alimentos a restaurantes.", "Consumo básico"),
    "T": ("AT&T", "Telefonía móvil, internet y fibra en EE. UU.", "Comunicación"),
    "TD": ("Toronto-Dominion Bank", "Banco canadiense con presencia en EE. UU.", "Finanzas"),
    "TDG": ("TransDigm Group", "Piezas especializadas para aviones.", "Industriales"),
    "TDY": ("Teledyne", "Sensores, cámaras y equipos de imagen.", "Tecnología"),
    "TEAM": ("Atlassian", "Software de trabajo en equipo: Jira y Confluence.", "Tecnología"),
    "TECH": ("Bio-Techne", "Reactivos e instrumentos para investigación biológica.", "Salud"),
    "TEL": ("TE Connectivity", "Conectores y sensores electrónicos.", "Tecnología"),
    "TER": ("Teradyne", "Equipos de prueba de chips y robots colaborativos.", "Tecnología"),
    "TFC": ("Truist Financial", "Banco regional grande del sureste de EE. UU.", "Finanzas"),
    "TGT": ("Target Corporation", "Cadena de tiendas de descuento generales.", "Consumo básico"),
    "TJX": ("TJX Companies", "Tiendas de ropa y hogar a descuento: TJ Maxx, Marshalls y HomeGoods.", "Consumo cíclico"),
    "TKO": ("TKO Group", "Deportes de espectáculo: UFC y WWE.", "Comunicación"),
    "TM": ("Toyota", "Mayor fabricante de autos del mundo, de Japón.", "Consumo cíclico"),
    "TMO": ("Thermo Fisher Scientific", "Equipos e insumos para laboratorios científicos.", "Salud"),
    "TMUS": ("T-Mobile US", "Operadora móvil de EE. UU.", "Comunicación"),
    "TPL": ("Texas Pacific Land", "Terrenos y regalías en la cuenca Pérmica de Texas.", "Energía"),
    "TPR": ("Tapestry", "Moda de lujo accesible: Coach y Kate Spade.", "Consumo cíclico"),
    "TRGP": ("Targa Resources", "Gas natural: transporte y procesamiento.", "Energía"),
    "TRMB": ("Trimble", "GPS y tecnología para construcción y agricultura.", "Tecnología"),
    "TROW": ("T. Rowe Price", "Gestora de fondos de inversión y jubilación.", "Finanzas"),
    "TRV": ("Travelers Companies", "Seguros de propiedad y accidentes.", "Finanzas"),
    "TSCO": ("Tractor Supply", "Tiendas rurales de mascotas, ganado y jardinería.", "Consumo cíclico"),
    "TSLA": ("Tesla", "Autos eléctricos, baterías y energía solar.", "Consumo cíclico"),
    "TSM": ("TSMC", "Mayor fabricante de chips por contrato, de Taiwán.", "Tecnología"),
    "TSN": ("Tyson Foods", "Procesadora de pollo, res y cerdo.", "Consumo básico"),
    "TT": ("Trane Technologies", "Aire acondicionado y calefacción.", "Industriales"),
    "TTE": ("TotalEnergies", "Petrolera y energética francesa.", "Energía"),
    "TTWO": ("Take-Two Interactive", "Videojuegos como Grand Theft Auto y NBA 2K.", "Comunicación"),
    "TWLO": ("Twilio", "Plataforma para enviar mensajes, llamadas y verificaciones desde apps.", "Tecnología"),
    "TXN": ("Texas Instruments", "Chips analógicos y procesadores integrados.", "Tecnología"),
    "TXT": ("Textron", "Aviones Cessna, helicópteros Bell y vehículos.", "Industriales"),
    "TYL": ("Tyler Technologies", "Software para gobiernos locales.", "Tecnología"),
    "U": ("Unity Software", "Motor de videojuegos y herramientas de publicidad en apps.", "Tecnología"),
    "UAL": ("United Airlines", "Aerolínea estadounidense de pasajeros y carga.", "Industriales"),
    "UBER": ("Uber Technologies", "Transporte de pasajeros y entrega de comida.", "Industriales"),
    "UDR": ("UDR", "Apartamentos de alquiler.", "Inmobiliario"),
    "UHS": ("Universal Health Services", "Hospitales y centros de salud mental.", "Salud"),
    "UL": ("Unilever", "Productos de consumo: Dove, Axe y Hellmann's.", "Consumo básico"),
    "ULTA": ("Ulta Beauty", "Cadena de tiendas de belleza y cosméticos.", "Consumo cíclico"),
    "UNH": ("UnitedHealth Group", "Mayor aseguradora de salud de EE. UU., con Optum.", "Salud"),
    "UNP": ("Union Pacific", "Mayor ferrocarril de carga de EE. UU.", "Industriales"),
    "UPS": ("United Parcel Service", "Mensajería y paquetería global.", "Industriales"),
    "UPST": ("Upstart", "Préstamos evaluados con inteligencia artificial.", "Finanzas"),
    "URI": ("United Rentals", "Alquiler de equipos de construcción.", "Industriales"),
    "USB": ("U.S. Bancorp", "Banco regional grande de EE. UU. con banca minorista y pagos.", "Finanzas"),
    "V": ("Visa", "Red global de pagos con tarjetas.", "Finanzas"),
    "VALE": ("Vale", "Minera brasileña: mineral de hierro y níquel.", "Materiales"),
    "VEEV": ("Veeva Systems", "Software en la nube para la industria farmacéutica.", "Salud"),
    "VICI": ("VICI Properties", "Dueña de inmuebles de casinos en Las Vegas.", "Inmobiliario"),
    "VLO": ("Valero Energy", "Refinadora independiente de petróleo y biocombustibles.", "Energía"),
    "VLTO": ("Veralto", "Tratamiento de agua y control de calidad.", "Industriales"),
    "VMC": ("Vulcan Materials", "Mayor productora de agregados de construcción.", "Materiales"),
    "VMRK": ("Vivmark Residential", "Apartamentos de alquiler, fusión de Equity Residential y AvalonBay en 2026.", "Inmobiliario"),
    "VOW3.DE": ("Volkswagen", "Fabricante alemán de autos: VW, Audi y Porsche.", "Consumo cíclico"),
    "VRSK": ("Verisk Analytics", "Datos y análisis para el sector de seguros.", "Industriales"),
    "VRSN": ("VeriSign", "Registro de dominios .com y .net.", "Tecnología"),
    "VRT": ("Vertiv", "Refrigeración y energía para centros de datos.", "Industriales"),
    "VRTX": ("Vertex Pharmaceuticals", "Biotecnológica especializada en fibrosis quística.", "Salud"),
    "VST": ("Vistra Corp.", "Generación eléctrica con gas, nuclear y solar.", "Servicios públicos"),
    "VTR": ("Ventas", "Inmuebles de salud: residencias y hospitales.", "Inmobiliario"),
    "VTRS": ("Viatris", "Medicamentos genéricos y de marca.", "Salud"),
    "VYLR": ("Vylor", "Semillas y genética agrícola para cultivos; se separó de Corteva en octubre de 2026.", "Consumo básico"),
    "VZ": ("Verizon", "Mayor operadora móvil y de internet de EE. UU.", "Comunicación"),
    "WAB": ("Wabtec", "Locomotoras y equipos ferroviarios.", "Industriales"),
    "WAT": ("Waters Corporation", "Instrumentos de análisis químico.", "Salud"),
    "WBD": ("Warner Bros. Discovery", "HBO, Max y Warner Bros.; se fusionó en Skydance (SKYD) en octubre de 2026.", "Comunicación"),
    "WDAY": ("Workday", "Software en la nube para recursos humanos y finanzas de empresas.", "Tecnología"),
    "WDC": ("Western Digital", "Discos duros y almacenamiento de datos.", "Tecnología"),
    "WEC": ("WEC Energy Group", "Eléctrica y gas en Wisconsin.", "Servicios públicos"),
    "WELL": ("Welltower", "Inmuebles de salud: residencias para adultos mayores.", "Inmobiliario"),
    "WFC": ("Wells Fargo", "Banco de EE. UU. con banca minorista e hipotecas.", "Finanzas"),
    "WM": ("Waste Management", "Recolección y gestión de residuos.", "Industriales"),
    "WMB": ("Williams Companies", "Gasoductos y procesamiento de gas natural.", "Energía"),
    "WMT": ("Walmart", "Mayor cadena de supermercados y tiendas de descuento del mundo.", "Consumo básico"),
    "WRB": ("W. R. Berkley", "Seguros de propiedad y accidentes.", "Finanzas"),
    "WSM": ("Williams-Sonoma", "Muebles y artículos para el hogar.", "Consumo cíclico"),
    "WST": ("West Pharmaceutical", "Tapones y sistemas de envase para inyectables.", "Salud"),
    "WTW": ("Willis Towers Watson", "Corretaje de seguros y consultoría de recursos humanos.", "Finanzas"),
    "WULF": ("TeraWulf", "Minería de bitcoin con energía de bajo carbono.", "Finanzas"),
    "WY": ("Weyerhaeuser", "Terrenos forestales y productos de madera.", "Inmobiliario"),
    "WYNN": ("Wynn Resorts", "Casinos y resorts de lujo.", "Consumo cíclico"),
    "XEL": ("Xcel Energy", "Eléctrica y gas en el medio oeste.", "Servicios públicos"),
    "XOM": ("Exxon Mobil", "Petrolera estadounidense integrada.", "Energía"),
    "XYL": ("Xylem", "Tecnología de agua y tratamiento.", "Industriales"),
    "XYZ": ("Block", "Square, Cash App y herramientas de pagos.", "Finanzas"),
    "YPF": ("YPF", "Petrolera argentina.", "Energía"),
    "YUM": ("Yum! Brands", "Dueña de KFC, Taco Bell y Pizza Hut.", "Consumo cíclico"),
    "ZBH": ("Zimmer Biomet", "Prótesis de cadera y rodilla.", "Salud"),
    "ZBRA": ("Zebra Technologies", "Escáneres de códigos de barras y etiquetas.", "Tecnología"),
    "ZS": ("Zscaler", "Seguridad en la nube: acceso seguro a internet para empresas.", "Tecnología"),
    "ZTS": ("Zoetis", "Medicamentos y vacunas para animales.", "Salud"),
    "ALAB": ("Astera Labs", "Chips de conectividad para infraestructura de inteligencia artificial.", "Tecnología"),
    "ALNY": ("Alnylam Pharmaceuticals", "Medicamentos de ARN de interferencia que silencian genes causantes de enfermedades.", "Salud"),
    "ARM": ("Arm Holdings", "Diseña la arquitectura de procesadores que usan casi todos los celulares.", "Tecnología"),
    "CCEP": ("Coca-Cola Europacific Partners", "Embotella y distribuye bebidas Coca-Cola en Europa y Asia-Pacífico.", "Consumo básico"),
    "CRWV": ("CoreWeave", "Nube especializada que alquila potencia de GPU para inteligencia artificial.", "Tecnología"),
    "FER": ("Ferrovial", "Construye y opera autopistas, aeropuertos y otras infraestructuras.", "Industriales"),
    "NBIS": ("Nebius Group", "Centros de datos y nube para inteligencia artificial.", "Tecnología"),
    "TRI": ("Thomson Reuters", "Información y software para abogados, contadores y empresas; agencia Reuters.", "Tecnología"),
}

for _t, (_n, _d, _s) in DESCRIPCIONES.items():
    NOMBRES_TOP.setdefault(_t, _n)


def _parse_acciones(txt):
    out, sector = [], None
    for ln in txt.strip().splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if ln.startswith("#"):
            sector = ln[1:].strip()
            continue
        t, ind, pais, cap, marca = [x.strip() for x in ln.split("|")]
        out.append({"t": t, "sector": sector, "industria": ind, "pais": pais or "EE.UU.",
                    "cap": float(cap), "marca": marca})
    return out


def _parse_tabla(txt, campos):
    out = []
    for ln in txt.strip().splitlines():
        p = [x.strip() for x in ln.split("|")]
        if len(p) == len(campos):
            d = dict(zip(campos, p))
            if "peso" in d:
                d["peso"] = float(d["peso"])
            out.append(d)
    return out


ACCIONES = _parse_acciones(ACCIONES_TXT)
ETFS = _parse_tabla(ETFS_TXT, ["t", "nombre", "grupo", "peso"])
CRIPTOS = _parse_tabla(CRIPTO_TXT, ["t", "nombre", "grupo", "peso"])
FUTUROS = _parse_tabla(FUTUROS_TXT, ["t", "nombre", "grupo", "peso"])
FOREX = _parse_tabla(FOREX_TXT, ["t", "nombre"])
INDICES = _parse_tabla(INDICES_TXT, ["t", "nombre"])
BONOS = _parse_tabla(BONOS_TXT, ["t", "nombre"])
_POR_TICKER = {a["t"]: a for a in ACCIONES}

# Lo que aparece en la lista del gráfico
MERCADOS = {
    "Índices": [(x["t"], x["nombre"]) for x in INDICES],
    "Acciones": [(a["t"], NOMBRES_TOP.get(a["t"], a["t"])) for a in sorted(ACCIONES, key=lambda a: -a["cap"]) if a["marca"] == "S"][:40],
    "Cripto": [(x["t"], x["nombre"]) for x in CRIPTOS],
    "Futuros": [(x["t"], x["nombre"]) for x in FUTUROS],
    "Forex": [(x["t"], x["nombre"]) for x in FOREX],
    "Renta fija": [(x["t"], x["nombre"]) for x in BONOS] + [("TLT", "ETF bonos largo plazo"), ("IEF", "ETF bonos 7-10 años")],
    "ETF": [(x["t"], x["nombre"]) for x in ETFS],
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
    "M1": ("1m", "5d", 1), "M2": ("2m", "5d", 1), "M5": ("5m", "1mo", 1),
    "M15": ("15m", "60d", 1), "M30": ("30m", "60d", 1), "H1": ("60m", "1y", 1),
    "H4": ("60m", "1y", 4), "D1": ("1d", "10y", 1), "S1": ("1wk", "10y", 1),
    "MES": ("1mo", "10y", 1),
}
LIM = {"M1": 8000, "M2": 6000, "M5": 7000, "M15": 6000, "M30": 3000, "H1": 7000, "H4": 2000, "D1": 2700, "S1": 600, "MES": 150}
INTRADIA = {"M1", "M2", "M5", "M15", "M30", "H1", "H4"}
_cache = {}


def _cacheado(clave, segundos, fn):
    ahora = time.time()
    if clave in _cache and ahora - _cache[clave][0] < segundos:
        return _cache[clave][1]
    valor = fn()
    _cache[clave] = (ahora, valor)
    return valor


def _pedir_yahoo(simbolo, intervalo, rango):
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


# ---- históricos guardados (respaldo cuando la fuente en línea no responde) ----
DIR_HIST = os.path.join(AQUI, "historicos")
_respaldo = {}  # nombre -> hora en que se usó el respaldo


def ruta_historico(nombre, intervalo="1d"):
    base = "".join(ch if ch.isalnum() or ch in "-._=^" else "_" for ch in nombre)
    return os.path.join(DIR_HIST, base + ("" if intervalo == "1d" else "__" + intervalo) + ".csv")


def leer_historico(nombre, intervalo="1d"):
    with open(ruta_historico(nombre, intervalo)) as f:
        return [l.split(",") for l in f.read().split()[1:]]


def _dias_rango(rango):
    """'5d' -> 5, '1mo' -> 31, '10y' -> 3660, 'max' -> None (todo)."""
    import re
    m = re.fullmatch(r"(\d+)(d|mo|y)", rango or "")
    return int(m.group(1)) * {"d": 1, "mo": 31, "y": 366}[m.group(2)] if m else None


def velas_guardadas(simbolo, intervalo, rango, error):
    if not os.path.exists(ruta_historico(simbolo, intervalo)):
        raise error
    todas = leer_historico(simbolo, intervalo)
    dias = _dias_rango(rango)
    filas = [f for f in todas if dias is None or int(f[0]) >= int(todas[-1][0]) - dias * 86400] or todas[-1:]
    _respaldo[simbolo] = (time.time(), int(filas[-1][0]))
    return [dict(zip(("time", "open", "high", "low", "close", "volume"), [int(f[0])] + [float(x) for x in f[1:]])) for f in filas]


def pedir_yahoo(simbolo, intervalo, rango):
    try:
        v = _pedir_yahoo(simbolo, intervalo, rango)
        _respaldo.pop(simbolo, None)
        return v
    except Exception as e:
        return velas_guardadas(simbolo, intervalo, rango, e)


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
        if intervalo == "1d":  # Yahoo a veces repite el día en curso
            limpio = []
            for x in v:
                if limpio and x["time"] - limpio[-1]["time"] < 72000:
                    limpio.pop()
                limpio.append(x)
            v = limpio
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


@app.route("/mercados")
def mercados_clasico():
    return send_from_directory(AQUI, "index.html")


@app.route("/")
def inicio():
    return send_from_directory(AQUI, "atlas.html")


@app.route("/api/estado")
def api_estado():
    usados = [d for t, d in list(_respaldo.values()) if time.time() - t < 600]
    return jsonify({"respaldo": len(usados), "hasta": min(usados) if usados else None})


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
        todas = {tf: velas(simbolo, tf)}
        for t in ("M5", "M15", "H1"):
            try:
                todas[t] = velas(simbolo, t)
            except Exception:
                todas[t] = []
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
                        "velas": v[-LIM.get(tf, 400):], "intradia": tf in INTRADIA, "desde": v[0]["time"], "n_total": len(v),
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



# ======================================================================
#  CARGA EN SEGUNDO PLANO (mapa y visor): se piden muchos activos a la vez
# ======================================================================
_pool = ThreadPoolExecutor(max_workers=8)
_lock = threading.Lock()
_vuelo = set()
FALLO = object()


def _lanzar(clave, ttl, fn):
    it = _cache.get(clave)
    if it:
        vigencia = 30 if it[1] is FALLO else ttl
        if time.time() - it[0] < vigencia:
            return
    with _lock:
        if clave in _vuelo:
            return
        _vuelo.add(clave)

    def tarea():
        try:
            val = fn()
        except Exception:
            val = FALLO
        _cache[clave] = (time.time(), val)
        with _lock:
            _vuelo.discard(clave)

    _pool.submit(tarea)


def _leer(clave):
    """(valor, listo). listo = ya hay dato o falló hace poco."""
    it = _cache.get(clave)
    if not it:
        return None, False
    if it[1] is FALLO:
        return None, (time.time() - it[0] < 30)
    return it[1], True


def _esperar(claves, segundos=8):
    limite = time.time() + segundos
    while time.time() < limite:
        if all(_leer(c)[1] for c in claves):
            break
        time.sleep(0.3)


# ---- sesión de Yahoo (para capitalización, P/E, etc.; es opcional) ----
_ses = {"op": None, "crumb": None, "t": 0, "fallo_hasta": 0}


def sesion_yahoo():
    if _ses["crumb"] and time.time() - _ses["t"] < 1800:
        return _ses["op"], _ses["crumb"]
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    op.addheaders = [("User-Agent", "Mozilla/5.0")]
    try:
        op.open("https://fc.yahoo.com", timeout=6)
    except Exception:
        pass
    crumb = op.open("https://query1.finance.yahoo.com/v1/test/getcrumb", timeout=6).read().decode()
    if not crumb or "<" in crumb:
        raise ValueError("sin crumb")
    _ses.update({"op": op, "crumb": crumb, "t": time.time()})
    return op, crumb


def _quote_trozo(trozo):
    op, crumb = sesion_yahoo()
    url = ("https://query1.finance.yahoo.com/v7/finance/quote?symbols="
           + urllib.parse.quote(",".join(trozo)) + "&crumb=" + urllib.parse.quote(crumb))
    with op.open(url, timeout=15) as r:
        datos = json.loads(r.read().decode("utf-8"))
    salida = {}
    for q in datos["quoteResponse"]["result"]:
        dy = q.get("trailingAnnualDividendYield")
        salida[q["symbol"]] = {
            "cap": q.get("marketCap"), "pe": q.get("trailingPE"), "eps": q.get("epsTrailingTwelveMonths"),
            "dy": dy * 100 if dy is not None else q.get("dividendYield"),
            "post": q.get("postMarketChangePercent"), "precio": q.get("regularMarketPrice"), "cambio": q.get("regularMarketChangePercent"), "nombre": q.get("longName") or q.get("shortName"),
        }
    return salida


def _quote_trozo_seguro(trozo):
    try:
        return _quote_trozo(trozo)
    except Exception:
        _ses["crumb"] = None
        _ses["fallo_hasta"] = time.time() + 120
        raise


def quote_lote(simbolos, espera=4):
    """Datos extra (cap., P/E...). Se piden en segundo plano y no bloquean más de unos segundos."""
    if time.time() < _ses["fallo_hasta"]:
        return {}
    simbolos = list(simbolos)
    claves = []
    for i in range(0, len(simbolos), 80):
        trozo = simbolos[i:i + 80]
        clave = ("q", ",".join(trozo))
        claves.append(clave)
        _lanzar(clave, 600, lambda t=trozo: _quote_trozo_seguro(t))
    limite = time.time() + espera
    while time.time() < limite and not all(_leer(c)[1] for c in claves):
        time.sleep(0.2)
    res = {}
    for c in claves:
        v, _ = _leer(c)
        if v:
            res.update(v)
    return res


# ---- datos por activo ----
def _pedir_yahoo_meta(simbolo, intervalo, rango):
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
    return res.get("meta", {}), velas


def pedir_yahoo_meta(simbolo, intervalo, rango):
    try:
        r = _pedir_yahoo_meta(simbolo, intervalo, rango)
        _respaldo.pop(simbolo, None)
        return r
    except Exception as e:
        return {}, velas_guardadas(simbolo, intervalo, rango, e)


def _rsi_simple(c, n=14):
    if len(c) <= n:
        return None
    g = p = 0
    for i in range(1, n + 1):
        d = c[i] - c[i - 1]
        g += max(d, 0)
        p += max(-d, 0)
    g, p = g / n, p / n
    for i in range(n + 1, len(c)):
        d = c[i] - c[i - 1]
        g = (g * (n - 1) + max(d, 0)) / n
        p = (p * (n - 1) + max(-d, 0)) / n
    return 100.0 if p == 0 else 100 - 100 / (1 + g / p)


def calcular_ficha(simbolo):
    meta, v = pedir_yahoo_meta(simbolo, "1d", "1y")
    if len(v) < 2:
        raise ValueError("sin datos")
    c = [x["close"] for x in v]
    precio = c[-1]

    def var(n):
        return (precio / c[-1 - n] - 1) * 100 if len(c) > n and c[-1 - n] else None

    anio = time.gmtime(v[-1]["time"]).tm_year
    base = None
    for x in v:
        if time.gmtime(x["time"]).tm_year < anio:
            base = x["close"]
    base = base or c[0]
    h52 = meta.get("fiftyTwoWeekHigh") or max(x["high"] for x in v)
    l52 = meta.get("fiftyTwoWeekLow") or min(x["low"] for x in v)
    vols = [x["volume"] for x in v[-63:] if x["volume"]]
    sma50 = sum(c[-50:]) / 50 if len(c) >= 50 else None
    sma200 = sum(c[-200:]) / 200 if len(c) >= 200 else None
    if sma50 and sma200:
        tend = "Alcista" if precio > sma200 and sma50 > sma200 else "Bajista" if precio < sma200 and sma50 < sma200 else "Mixta"
    else:
        tend = None
    rets = [(c[i] / c[i - 1] - 1) for i in range(max(1, len(c) - 60), len(c)) if c[i - 1]]
    return {
        "precio": precio, "c1d": var(1), "c1w": var(5), "c1m": var(21), "c3m": var(63), "c6m": var(126),
        "cytd": (precio / base - 1) * 100, "c1y": (precio / c[0] - 1) * 100 if c[0] else None,
        "h52": h52, "l52": l52, "dmax": (precio / h52 - 1) * 100 if h52 else None,
        "rsi": _rsi_simple(c), "tend": tend,
        "volat": statistics.pstdev(rets) * math.sqrt(252) * 100 if len(rets) > 5 else None,
        "vol": meta.get("regularMarketVolume") or v[-1]["volume"] or None,
        "volprom": sum(vols) / len(vols) if vols else None,
        "nombre": meta.get("longName") or meta.get("shortName"), "moneda": meta.get("currency"),
        "bolsa": meta.get("fullExchangeName") or meta.get("exchangeName"),
        "spark": [round(x, 6) for x in c[-130:]], "_c": c,
    }


def calcular_intra(simbolo):
    _, v = pedir_yahoo_meta(simbolo, "1m", "1d")
    if len(v) < 5:
        _, v = pedir_yahoo_meta(simbolo, "1m", "5d")
    return [(x["time"], x["close"]) for x in v]


def cambio_intra(serie, minutos):
    if not serie or len(serie) < 2:
        return None
    ref = serie[-1][0] - minutos * 60
    base = None
    for t, c in serie:
        if t <= ref:
            base = c
        else:
            break
    if base is None:
        base = serie[0][1]
    return (serie[-1][1] / base - 1) * 100 if base else None


INTRA = {"1m": 1, "2m": 2, "3m": 3, "5m": 5, "10m": 10, "15m": 15, "30m": 30, "1h": 60, "2h": 120, "4h": 240,
         "6h": 360, "8h": 480, "12h": 720}
DIAS = {"1d": 1, "2d": 2, "3d": 3, "1w": 5, "2w": 10, "1mes": 21, "3mes": 63, "6mes": 126, "9mes": 189,
        "1y": 252, "2y": 504, "3y": 756, "5y": 1260, "9y": 2268}

NDX100 = set("AAPL MSFT NVDA AMZN META GOOGL AVGO TSLA COST NFLX TMUS ASML PEP CSCO ADBE AMD LIN QCOM INTU TXN AMGN ISRG BKNG HON AMAT ADI MU LRCX KLAC SNPS CDNS PANW CRWD FTNT MRVL NXPI MCHP ADSK WDAY TEAM DDOG ABNB MAR SBUX GILD VRTX REGN MDLZ KDP MNST CMCSA CHTR EA TTWO PDD MELI APP PLTR ZS CEG AEP CSX ROST".split())
DOW30 = set("AAPL AMGN AXP BA CAT CRM CSCO CVX DIS GS HD HON IBM JNJ JPM KO MCD MMM MRK MSFT NKE NVDA PG SHW UNH V VZ WMT AMZN".split())


def parse_periodo(p):
    """('min', n) | ('dias', n) | ('ytd', 0) | ('post', 0). Acepta 'c:<n>:<m|h|d|w|M|a>' (personalizado)."""
    if p in ("post", "ytd"):
        return (p, 0)
    if p in INTRA:
        return ("min", INTRA[p])
    if p in DIAS:
        return ("dias", DIAS[p])
    if p.startswith("c:"):
        try:
            _, n, u = p.split(":")
            n = max(1, min(int(float(n)), 100000))
            if u in ("m", "h"):
                mins = n * (60 if u == "h" else 1)
                return ("min", mins) if mins <= 7200 else ("dias", max(1, -(-mins // 1440)))
            return ("dias", min(n * {"d": 1, "w": 5, "M": 21, "a": 252}[u], 2268))
        except Exception:
            pass
    return ("dias", 1)


def calcular_intra5(simbolo):
    _, v = pedir_yahoo_meta(simbolo, "1m", "5d")
    return [(x["time"], x["close"]) for x in v]


def calcular_hist10(simbolo):
    _, v = pedir_yahoo_meta(simbolo, "1d", "10y")
    return [x["close"] for x in v]


CLAVES_TTL = {"intra": (45, calcular_intra), "intra5": (120, calcular_intra5),
              "ficha": (300, calcular_ficha), "hist10": (3600, calcular_hist10)}


def clave_periodo(s, periodo):
    tipo, n = parse_periodo(periodo)
    if tipo == "post":
        return None
    if tipo == "min":
        return (s, "intra" if n <= 240 else "intra5")
    if tipo == "ytd":
        return (s, "ficha")
    return (s, "ficha" if n <= 250 else "hist10")


def lanzar_clave(clave):
    ttl, fn = CLAVES_TTL[clave[1]]
    _lanzar(clave, ttl, lambda s=clave[0]: fn(s))


def cambio_y_precio(s, periodo, q):
    """(cambio %, precio, listo) para el periodo pedido."""
    tipo, n = parse_periodo(periodo)
    if tipo == "post":
        return (q.get(s) or {}).get("post"), None, True
    clave = clave_periodo(s, periodo)
    val, listo = _leer(clave)
    if not val:
        return None, None, listo
    if clave[1] in ("intra", "intra5"):
        return cambio_intra(val, n), val[-1][1], listo
    if clave[1] == "ficha":
        if tipo == "ytd":
            return val.get("cytd"), val.get("precio"), listo
        c = val["_c"]
    else:
        c = val
    if len(c) < 2:
        return None, None, listo
    base = c[-1 - n] if len(c) > n else c[0]
    return ((c[-1] / base - 1) * 100 if base else None), c[-1], listo


# Dow 30 vigente (Alphabet reemplazó a Verizon el 2026-06-29); faltaba Travelers.
if not any(a["t"] == "TRV" for a in ACCIONES):
    ACCIONES.append(dict(next(a for a in ACCIONES if a["t"] == "PGR"), t="TRV", cap=85))
DOW30 = set("AAPL AMGN AMZN AXP BA CAT CRM CSCO CVX DIS GOOGL GS HD HON IBM JNJ JPM KO MCD MMM MRK MSFT NKE NVDA PG SHW TRV UNH V WMT".split())


# ======================================================================
#  COMPOSICIÓN VERIFICADA DE ÍNDICES (listas de Wikipedia consultadas el 2026-12-13)
#  S&P 500 y Nasdaq-100 solo con sus miembros reales; se excluyen las segundas clases
#  de acciones (GOOG, FOX, NWS) para no repetir la empresa en el mapa.
# ======================================================================
_SECT = {"T": "Tecnología", "F": "Finanzas", "C": "Consumo cíclico", "S": "Salud", "I": "Industriales",
         "E": "Energía", "B": "Consumo básico", "K": "Comunicación", "M": "Materiales",
         "R": "Inmobiliario", "U": "Servicios públicos"}
_SP500_TXT = "MMM:I AOS:I ABT:S ABBV:S ACN:T ADBE:T AMD:T AES:U AFL:F A:S APD:M ABNB:C AKAM:T ALB:M ARE:R ALGN:S ALLE:I LNT:U ALL:F GOOGL:K MO:B AMZN:C AMCR:M AEE:U AEP:U AXP:F AIG:F AMT:R AWK:U AMP:F AME:I AMGN:S APH:T ADI:T AON:F APA:E APO:F AAPL:T AMAT:T APP:K APTV:C ACGL:F ADM:B ARES:F ANET:T AJG:F AIZ:F T:K ATO:U ADSK:T ADP:I AZO:C AVY:M AXON:I BKR:E BALL:M BAC:F BAX:S BDX:S BRK-B:F BBY:C TECH:S BIIB:S BLK:F BX:F XYZ:F BE:I BNY:F BA:I BKNG:C BSX:S BMY:S AVGO:T BR:I BRO:F BF-B:B BG:B BXP:R CHRW:I CDNS:T CPT:R COF:F CAH:S CCL:C CARR:I CVNA:C CASY:B CAT:I CBOE:F CBRE:R CDW:T COR:S CNC:S CNP:U CF:M CRL:S SCHW:F CHTR:K CVX:E CMG:C CB:F CHD:B CIEN:T CI:S CINF:F CTAS:I CSCO:T C:F CFG:F CLX:B CME:F CMS:U KO:B CTSH:T COHR:T COIN:F CL:B CMCSA:K FIX:I COP:E ED:U STZ:B CEG:U COO:S CPRT:I GLW:T CPAY:F CSGP:R COST:B CRH:M CRWD:T CCI:R CSX:I CMI:I CVS:S DHR:S DRI:C DDOG:T DVA:S DECK:C DE:I DELL:T DAL:I DVN:E DXCM:S FANG:E DLR:R DG:B DLTR:B D:U DPZ:C DASH:C DOV:I DOW:M DHI:C DTE:U DUK:U DD:I ETN:I EBAY:C ECHO:K ECL:M EIX:U EW:S ELV:S EME:I EMR:I ETR:U EOG:E EQT:E EFX:I EQIX:R ERIE:F ESS:R EL:B EG:F EVRG:U P:T ES:U EXC:U EXE:E EXPE:C EXPD:I EXR:R XOM:E FFIV:T FDS:F FICO:T FAST:I FRT:R FDX:I FDXF:I FERG:I FIS:F FITB:F FSLR:T FE:U FISV:F FLEX:T F:C FTNT:T FTV:I FOXA:K BEN:F FCX:M GRMN:C IT:T GE:I GEHC:S GEV:I GEN:T GNRC:I GD:I GIS:B GM:C GPC:C GILD:S GPN:F GL:F GDDY:T GS:F HAL:E HIG:F HAS:C HCA:S DOC:R HSIC:S HSY:B HPE:T HLT:C HD:C HONA:I HON:I HRL:B HST:R HWM:I HPQ:T HUBB:I HUM:S HBAN:F HII:I IBM:T IEX:I IDXX:S ITW:I ILMN:S INCY:S IR:I PODD:S INTC:T IBKR:F ICE:F IFF:M IP:M INTU:T ISRG:S IVZ:F INVH:R IQV:S IRM:R JBHT:I JBL:T JKHY:F J:I JNJ:S JCI:I JPM:F KVUE:B KDP:B KEY:F KEYS:T KMB:B KIM:R KMI:E KKR:F KLAC:T KHC:B KR:B LHX:I LH:S LRCX:T LVS:C LDOS:I LEN:C LII:I LLY:S LIN:M LYV:K LMT:I L:F LOW:C LULU:C LITE:T LYB:M MTB:F MPC:E MAR:C MRSH:F MLM:M MRVL:T MAS:I MA:F MKC:B MCD:C MCK:S MDT:S MRK:S META:K MET:F MTD:S MGM:C MCHP:T MU:T MSFT:T MAA:R MRNA:S MDLZ:B MPWR:T MNST:B MCO:F MS:F MOS:M MSI:T MSCI:F NDAQ:F NTAP:T NFLX:K NEM:M NWSA:K NEE:U NKE:C NI:U NDSN:I NSC:I NTRS:F NOC:I NCLH:C NRG:U NUE:M NVDA:T NVR:C NXPI:T ORLY:C OXY:E ODFL:I OMC:K ON:T OKE:E ORCL:T OTIS:I PCAR:I PKG:M PLTR:T PANW:T PH:I PAYX:I PYPL:F PNR:I PEP:B PFE:S PCG:U PM:B PSX:E PNW:U PNC:F PPG:M PPL:U PFG:F PG:B PGR:F PLD:R PRU:F PTC:T PEG:U PSA:R PHM:C Q:T QCOM:T PWR:I DGX:S RL:C RJF:F RDDT:K O:R REG:R REGN:S RF:F RSG:I RMD:S RVTY:S HOOD:F ROK:I ROL:I ROP:T ROST:C RCL:C RTX:I SPGI:F CRM:T SNDK:T SBAC:R SLB:E STX:T SRE:U NOW:T SHW:M SPG:R SKYD:K SWKS:T SJM:B SW:M SNA:I SOLV:S SO:U LUV:I SWK:I SBUX:C STT:F STLD:M STE:S SYK:S SMCI:T SYF:F SNPS:T SYY:B TMUS:K TROW:F TTWO:K TPR:C TRGP:E TGT:B TEL:T TDY:T TER:T TSLA:C TXN:T TPL:E TXT:I TMO:S TJX:C TKO:K TSCO:C TT:I TDG:I TRV:F TRMB:T TFC:F TWLO:T TYL:T TSN:B USB:F UBER:I UDR:R ULTA:C UNP:I UAL:I UPS:I URI:I UNH:S UHS:S VLO:E VEEV:S VTR:R VLTO:I VRSN:T VRSK:I VZ:K VRTX:S VRT:I VTRS:S VICI:R V:F VST:U VMRK:R VMC:M VYLR:B WRB:F GWW:I WAB:I WMT:B DIS:K WM:I WAT:S WEC:U WFC:F WELL:R WST:S WDC:T WY:R WSM:C WMB:E WTW:F WDAY:T WYNN:C XEL:U XYL:I YUM:C ZBRA:T ZBH:S ZTS:S"
_NDX_NUEVOS = {"ALNY": ("Salud", "EE.UU."), "ARM": ("Tecnología", "Reino Unido"), "ALAB": ("Tecnología", "EE.UU."),
               "CCEP": ("Consumo básico", "Reino Unido"), "CRWV": ("Tecnología", "EE.UU."),
               "FER": ("Industriales", "España"), "NBIS": ("Tecnología", "Países Bajos"),
               "RKLB": ("Industriales", "EE.UU."), "TRI": ("Tecnología", "Canadá"), "WBD": ("Comunicación", "EE.UU."),
               "SPCX": ("Comunicación", "EE.UU."), "MSTR": ("Tecnología", "EE.UU.")}
NDX100 = set("ADBE AMD ABNB ALNY GOOGL AMZN AEP AMGN ADI AAPL AMAT APP ARM ASML ALAB ADSK ADP AXON BKR BKNG AVGO CDNS CTAS CSCO CCEP CMCSA CEG CPRT CRWV COST CRWD CSX DDOG DXCM FANG DASH EA EXC FAST FER FTNT GEHC GILD HON IDXX INTC INTU ISRG KDP KLAC KHC LRCX LIN LITE MAR MRVL MELI META MCHP MU MSFT MSTR MDLZ MPWR MNST NBIS NFLX NVDA NXPI ORLY ODFL PCAR PLTR PANW PAYX PYPL PDD PEP QCOM REGN RKLB ROP ROST SNDK STX SHOP SBUX SNPS TMUS TTWO TER TSLA TXN TRI VRTX WMT WBD WDC WDAY XEL SPCX".split())
SP500 = set()


def _aplicar_indices():
    por = {a["t"]: a for a in ACCIONES}
    for par in _SP500_TXT.split():
        t, c = par.rsplit(":", 1)
        SP500.add(t)
        a = por.get(t)
        if a is None:
            a = {"t": t, "sector": _SECT[c], "industria": _SECT[c], "pais": "EE.UU.", "cap": 15.0, "marca": "S"}
            ACCIONES.append(a)
            por[t] = a
        else:
            a["marca"] = "S"
    for a in ACCIONES:  # lo que estaba marcado S&P pero ya no pertenece
        if a["marca"] == "S" and a["t"] not in SP500:
            a["marca"] = "R" if a["pais"] == "EE.UU." else "W"
    for t in NDX100:
        if t not in por:
            sec, pais = _NDX_NUEVOS.get(t, ("Tecnología", "EE.UU."))
            a = {"t": t, "sector": sec, "industria": sec, "pais": pais, "cap": 15.0, "marca": "N"}
            ACCIONES.append(a)
            por[t] = a
    _POR_TICKER.update(por)


_aplicar_indices()


def universo_mapa(tipo):
    A = ACCIONES

    def fila_a(a, grupo=None):
        return {"t": a["t"], "grupo": grupo or a["sector"], "sector": a["sector"], "industria": a["industria"],
                "pais": a["pais"], "cap": a["cap"]}

    def fila_t(x):
        return {"t": x["t"], "grupo": x["grupo"], "sector": x["grupo"], "industria": "", "pais": "",
                "cap": x["peso"], "nombre": x["nombre"]}

    if tipo == "sp500":
        return [fila_a(a) for a in A if a["marca"] == "S"], False
    if tipo == "ndx100":
        return [fila_a(a) for a in A if a["t"] in NDX100], False
    if tipo == "dow30":
        return [fila_a(a) for a in A if a["t"] in DOW30], False
    if tipo == "r1000":
        return filas_rus("r1000") or [fila_a(a) for a in A if a["marca"] in ("S", "R")], False
    if tipo == "r2000":
        return filas_rus("r2000") or [fila_a(a) for a in A if a["marca"] == "R2"], False
    if tipo == "todas":
        return [fila_a(a) for a in A], False
    if tipo == "mundo":
        top = sorted([a for a in A if a["marca"] in ("S", "W")], key=lambda a: -a["cap"])[:160]
        return [fila_a(a) for a in top], False
    if tipo == "mcap":
        top = sorted(A, key=lambda a: -a["cap"])[:100]
        return [fila_a(a, "Mayor capitalización") for a in top], True
    if tipo == "etfs":
        return [fila_t(x) for x in ETFS], False
    if tipo == "cripto":
        return [fila_t(x) for x in CRIPTOS], False
    if tipo == "futuros":
        return [fila_t(x) for x in FUTUROS], False
    if tipo == "temas":
        filas = []
        for tema, lista in TEMAS.items():
            for t in lista:
                a = _POR_TICKER.get(t)
                if a:
                    filas.append(fila_a(a, tema))
        return filas, False
    if tipo.startswith("g_"):
        return [fila_a(a) for a in A], True
    return [], False


def _cubeta_cap(cap_mm):
    return ("Mega (más de 200 mil M)" if cap_mm >= 200 else "Grande (10 a 200 mil M)" if cap_mm >= 10
            else "Mediana (2 a 10 mil M)" if cap_mm >= 2 else "Pequeña (menos de 2 mil M)")


@app.route("/api/mapa")
def api_mapa():
    tipo = request.args.get("tipo", "sp500")
    periodo = request.args.get("periodo", "1d")
    filas, plano = universo_mapa(tipo)
    simbolos = list(dict.fromkeys(f["t"] for f in filas))
    claves = []
    for s in simbolos:
        c = clave_periodo(s, periodo)
        if c:
            lanzar_clave(c)
            claves.append(c)
    q = quote_lote(simbolos) if (tipo != "futuros" and (periodo == "post" or tipo != "cripto")) else {}
    nota = "Yahoo no entregó datos de fuera de horario ahora mismo." if (periodo == "post" and not q) else ""
    _esperar(claves)
    datos, pend = [], 0
    for f in filas:
        s = f["t"]
        cambio, precio, listo = cambio_y_precio(s, periodo, q)
        if not listo:
            pend += 1
        cap_mm = (0 if "." in s else ((q.get(s) or {}).get("cap") or 0) / 1e9) or f["cap"]  # otras bolsas: moneda local
        datos.append({"t": s, "etq": s.replace("-USD", "").replace("=F", ""), "grupo": f["grupo"],
                      "nombre": f.get("nombre") or NOMBRES_TOP.get(s) or s,
                      "sector": f["sector"], "industria": f["industria"], "pais": f["pais"],
                      "peso": cap_mm, "cambio": cambio, "precio": precio})
    if tipo.startswith("g_"):
        campo = {"g_sectores": "sector", "g_industrias": "industria", "g_paises": "pais"}.get(tipo)
        grupos = {}
        for d in datos:
            g = _cubeta_cap(d["peso"]) if tipo == "g_cap" else d[campo]
            grupos.setdefault(g, []).append(d)
        datos = []
        for g, lst in grupos.items():
            con = [d for d in lst if d["cambio"] is not None]
            tot = sum(d["peso"] for d in con)
            datos.append({"t": g, "etq": g, "es_grupo": True, "n": len(lst), "peso": sum(d["peso"] for d in lst),
                          "cambio": sum(d["cambio"] * d["peso"] for d in con) / tot if tot else None})
    return jsonify({"datos": datos, "plano": plano, "pendientes": pend, "total": len(filas), "nota": nota})


DESC_OTROS = {'SPY': 'Fondo que replica las 500 grandes empresas del S&P 500 (State Street).', 'VOO': 'Replica el S&P 500, de Vanguard, con costos muy bajos.', 'IVV': 'Replica el S&P 500, de iShares (BlackRock).', 'VTI': 'Todo el mercado de acciones de EE.UU., grandes y pequeñas.', 'QQQ': 'Las 100 mayores empresas no financieras del Nasdaq; mucho peso tecnológico.', 'IWM': 'Unas 2.000 empresas pequeñas de EE.UU.', 'DIA': 'Las 30 empresas del Dow Jones.', 'XLK': 'Empresas tecnológicas del S&P 500.', 'XLF': 'Bancos, seguros y servicios financieros del S&P 500.', 'XLV': 'Farmacéuticas, aseguradoras y equipos médicos del S&P 500.', 'XLE': 'Petroleras y gasíferas del S&P 500.', 'XLY': 'Autos, comercio y ocio del S&P 500.', 'XLC': 'Internet, medios y telecomunicaciones del S&P 500.', 'XLI': 'Fabricantes, defensa y transporte del S&P 500.', 'XLU': 'Eléctricas, gas y agua del S&P 500.', 'XLP': 'Alimentos, bebidas y productos del hogar del S&P 500.', 'XLRE': 'Inmobiliarias cotizadas del S&P 500.', 'XLB': 'Químicas, mineras y empaques del S&P 500.', 'VNQ': 'Fideicomisos inmobiliarios (REIT) de EE.UU., de Vanguard.', 'SMH': 'Grandes fabricantes de chips y sus equipos (VanEck).', 'ARKK': 'Fondo activo de empresas de innovación disruptiva; muy volátil.', 'EFA': 'Acciones de países desarrollados fuera de EE.UU. y Canadá.', 'VWO': 'Acciones de mercados emergentes (Vanguard).', 'EEM': 'Grandes y medianas empresas de mercados emergentes.', 'EWZ': 'Principales acciones de Brasil.', 'EWW': 'Principales acciones de México.', 'GLD': 'Fondo respaldado por oro físico.', 'SLV': 'Fondo respaldado por plata física.', 'USO': 'Sigue el petróleo mediante contratos de futuros.', 'TLT': 'Bonos del Tesoro a más de 20 años; muy sensible a las tasas.', 'IEF': 'Bonos del Tesoro de 7 a 10 años.', 'SHY': 'Bonos del Tesoro de 1 a 3 años; bajo riesgo de tasa.', 'BND': 'Amplia canasta de bonos de EE.UU.', 'LQD': 'Bonos de empresas con buena calificación.', 'HYG': 'Bonos de empresas de mayor riesgo y mayor interés.', 'IBIT': 'Fondo de bitcoin de BlackRock.', 'GDX': 'Empresas mineras de oro.', 'XME': 'Empresas de metales y minería de EE.UU.', 'JNUG': 'Mineras de oro pequeñas con apalancamiento x2 diario; riesgo muy alto.', 'XOP': 'Empresas de exploración y producción de petróleo y gas.', 'IEMG': 'Canasta amplia de mercados emergentes, incluye pequeñas.', 'FXI': 'Grandes empresas chinas cotizadas en Hong Kong.', 'URTH': 'Acciones de países desarrollados del mundo.', 'IYR': 'Sector inmobiliario de EE.UU.', 'SQQQ': 'Gana cuando cae el Nasdaq 100 (x3 diario); riesgo muy alto.', 'ETHA': 'Fondo de ether de BlackRock.', 'BTC-USD': 'Primera y mayor criptomoneda, con oferta máxima de 21 millones.', 'ETH-USD': 'Red líder de contratos inteligentes y aplicaciones descentralizadas.', 'XRP-USD': 'Activo del XRP Ledger, orientado a pagos internacionales.', 'BNB-USD': 'Token de BNB Chain y del ecosistema de Binance.', 'SOL-USD': 'Cadena de bloques rápida y de bajas comisiones.', 'DOGE-USD': 'Moneda nacida como broma; muy especulativa.', 'ADA-USD': 'Moneda de Cardano, red con desarrollo basado en investigación.', 'TRX-USD': 'Red TRON, muy usada para mover monedas estables.', 'LINK-USD': 'Lleva datos del mundo real a los contratos inteligentes.', 'AVAX-USD': 'Plataforma de contratos inteligentes con redes propias.', 'DOT-USD': 'Conecta distintas cadenas de bloques entre sí.', 'LTC-USD': 'Derivada de Bitcoin, con bloques más rápidos.', 'BCH-USD': 'Separada de Bitcoin para tener bloques más grandes.', 'SHIB-USD': 'Token meme en Ethereum; muy especulativo.', 'XLM-USD': 'Red Stellar para pagos y remesas de bajo costo.', 'HBAR-USD': 'Red Hedera, gobernada por un consejo de empresas.', 'XMR-USD': 'Criptomoneda enfocada en la privacidad.', 'NEAR-USD': 'Red de contratos inteligentes pensada para escalar.', 'AAVE-USD': 'Protocolo para prestar y pedir prestado cripto.', 'ETC-USD': 'Cadena original de Ethereum tras la división de 2016.', 'ATOM-USD': 'Ecosistema para conectar cadenas de bloques.', 'FIL-USD': 'Almacenamiento descentralizado de archivos.', 'ALGO-USD': 'Red de contratos inteligentes enfocada en eficiencia.', 'DASH-USD': 'Moneda para pagos, con opciones de privacidad.', 'GC=F': 'Contrato a futuro: Oro, refugio en momentos de incertidumbre.', 'SI=F': 'Contrato a futuro: Plata, metal precioso e industrial.', 'HG=F': 'Contrato a futuro: Cobre, termómetro de la industria.', 'PL=F': 'Contrato a futuro: Platino, usado en autos y joyería.', 'CL=F': 'Contrato a futuro: Petróleo de referencia en EE.UU.', 'BZ=F': 'Contrato a futuro: Petróleo de referencia internacional.', 'NG=F': 'Contrato a futuro: Gas natural de EE.UU.', 'ZC=F': 'Contrato a futuro: Maíz.', 'ZS=F': 'Contrato a futuro: Soya.', 'ZW=F': 'Contrato a futuro: Trigo.', 'KC=F': 'Contrato a futuro: Café arábica.', 'SB=F': 'Contrato a futuro: Azúcar.', 'CC=F': 'Contrato a futuro: Cacao.', 'ZN=F': 'Contrato a futuro: Bono del Tesoro a 10 años.', 'ZB=F': 'Contrato a futuro: Bono del Tesoro a 30 años.', 'ES=F': 'Futuro sobre el índice S&P 500, contrato reducido.', 'NQ=F': 'Futuro sobre el Nasdaq 100.', 'YM=F': 'Futuro sobre el Dow Jones.', 'RTY=F': 'Futuro sobre el Russell 2000.', '^GSPC': '500 grandes empresas de EE.UU.', '^IXIC': 'Todas las acciones del Nasdaq, con mucha tecnología.', '^DJI': '30 empresas emblemáticas de EE.UU.', '^RUT': 'Empresas pequeñas de EE.UU.', '^VIX': 'Volatilidad esperada del S&P 500; sube con el miedo.', '^GDAXI': '40 grandes empresas de Alemania.', '^FTSE': '100 grandes empresas de la bolsa de Londres.', '^FCHI': '40 grandes empresas de Francia.', '^STOXX50E': '50 líderes de la zona euro.', '^N225': '225 grandes empresas de Japón.', '^HSI': 'Principales empresas de Hong Kong y China.', '^BVSP': 'Principal índice de Brasil.', '^MXX': 'Principal índice de México.', '^NDX': '100 mayores empresas no financieras del Nasdaq.', '^IRX': 'Interés de la deuda de EE.UU. a 13 semanas.', '^FVX': 'Interés del bono del Tesoro a 5 años.', '^TNX': 'Interés del bono del Tesoro a 10 años.', '^TYX': 'Interés del bono del Tesoro a 30 años.'}
_MONEDAS = {'EUR': 'euro', 'USD': 'dólar estadounidense', 'GBP': 'libra esterlina', 'JPY': 'yen japonés', 'COP': 'peso colombiano', 'AUD': 'dólar australiano', 'CAD': 'dólar canadiense', 'CHF': 'franco suizo', 'NZD': 'dólar neozelandés', 'MXN': 'peso mexicano', 'BRL': 'real brasileño', 'CLP': 'peso chileno', 'THB': 'baht tailandés', 'SAR': 'riyal saudí', 'ARS': 'peso argentino', 'VND': 'dong vietnamita', 'NGN': 'naira nigeriana', 'PHP': 'peso filipino', 'BDT': 'taka bangladesí', 'TRY': 'lira turca', 'ZAR': 'rand sudafricano', 'SGD': 'dólar de Singapur', 'HKD': 'dólar de Hong Kong', 'CNH': 'yuan chino (fuera de China)'}
for _p in FOREX_TXT.split():
    if "|" in _p and "/" in _p:
        _a, _b = _p.split("|")[1].split("/")
        DESC_OTROS[_p.split("|")[0]] = f"Precio de 1 {_MONEDAS[_a]} expresado en {_MONEDAS[_b]}."


MAS_INFO = {'AAPL': 'Gana sobre todo con el iPhone; sus servicios aportan ingresos recurrentes. Riesgos: dependencia de China y regulación de la App Store.', 'MSFT': 'Ingresos por suscripciones de software y por la nube Azure. Invierte mucho en IA, lo que exige fuerte gasto en centros de datos.', 'NVDA': 'Sus GPU son la base del entrenamiento de IA; los centros de datos son su principal negocio. Sensible a controles de exportación y al gasto de sus grandes clientes.', 'GOOGL': 'Vive principalmente de la publicidad en Google y YouTube; la nube crece. Riesgos: demandas antimonopolio y competencia de asistentes de IA.', 'AMZN': 'El comercio electrónico da volumen y AWS buena parte de las ganancias; la publicidad es otra fuente en crecimiento.', 'META': 'Casi todo su ingreso es publicidad en Facebook e Instagram. Invierte fuerte en IA y realidad virtual.', 'AVGO': 'Diseña chips a la medida para IA y vende software empresarial, incluido VMware.', 'TSLA': 'Vende autos eléctricos y sistemas de almacenamiento; su valoración depende también de la conducción autónoma y la robótica.', 'TSM': 'Fabrica los chips que diseñan Apple, Nvidia o AMD. Su principal riesgo es la tensión entre China y Taiwán.', 'ASML': 'Único proveedor de litografía ultravioleta extrema, indispensable para los chips más avanzados.', 'AMD': 'Compite con Intel en procesadores y con Nvidia en chips gráficos y de IA.', 'ORCL': 'Sus bases de datos son el negocio tradicional; la nube para IA impulsa el crecimiento, con alto endeudamiento.', 'NFLX': 'Ingresos por suscripciones y, cada vez más, por publicidad.', 'JPM': 'Gana por intereses, banca de inversión y administración de patrimonio. Sensible a tasas y morosidad.', 'BRK-B': 'Posee aseguradoras, ferrocarril, energía y una gran cartera de acciones; no suele pagar dividendo.', 'V': 'No presta dinero: cobra por cada transacción que pasa por su red.', 'MA': 'Igual que Visa, cobra por transacciones y servicios; no asume el crédito del tarjetahabiente.', 'LLY': 'Su crecimiento viene de los medicamentos para diabetes y obesidad (Mounjaro y Zepbound).', 'NVO': 'Fabrica Ozempic y Wegovy; compite directamente con Eli Lilly.', 'UNH': 'Combina seguros médicos con Optum, que presta servicios de salud. Sensible a costos médicos y regulación.', 'JNJ': 'Se enfoca en medicamentos y tecnología médica tras separar su negocio de consumo.', 'WMT': 'Gran volumen con márgenes bajos; crece en comercio electrónico y publicidad. Suele resistir bien las recesiones.', 'COST': 'La cuota de membresía es una parte clave de sus ganancias.', 'KO': 'Vende concentrado a embotelladores; es conocida por su dividendo creciente.', 'XOM': 'Produce, refina y vende petróleo, gas y químicos; sus resultados siguen el precio del crudo.', 'EC': 'Controlada por el Estado colombiano; depende del precio del petróleo, el dólar y la política nacional. Es dueña mayoritaria de ISA.', 'CIB': 'Matriz de Bancolombia (Grupo Cibest), con presencia en Centroamérica; sensible a las tasas y la economía colombiana.', 'MELI': 'Une tienda en línea, envíos y Mercado Pago; opera en Argentina, Brasil, México y Colombia, entre otros.', 'NU': 'Banco sin sucursales en Brasil, México y Colombia; crece con tarjetas, cuentas y crédito.', 'BA': 'Atraviesa una recuperación tras problemas de calidad y seguridad en el 737 MAX.', 'DIS': 'Sus parques aportan buena parte de las ganancias; el streaming complementa cine y televisión.', 'INTC': 'Intenta recuperar competitividad y fabricar chips para terceros.', 'PLTR': 'Vende plataformas de datos e IA; cotiza con valoración muy exigente y alta volatilidad.', 'BTC-USD': 'Se emite por minería y su emisión se reduce a la mitad cada cuatro años aproximadamente. Muy volátil.', 'ETH-USD': 'Se asegura por participación (staking); su moneda paga las comisiones de la red.'}


def ampliar(x):
    """Segundo párrafo de la ficha: texto propio si existe y contexto según los datos de la app."""
    t, p = x["t"], []
    if t in MAS_INFO:
        p.append(MAS_INFO[t])
    if x["tipo"] == "acciones":
        if x.get("industria") and x["industria"] != x.get("sector"):
            p.append(f"Industria: {x['industria']}.")
        if x.get("pais") and x["pais"] != "EE.UU.":
            p.append(f"País de origen: {x['pais']}.")
        indices = [n for n, grupo in (("S&P 500", SP500), ("Nasdaq-100", NDX100), ("Dow Jones", DOW30)) if t in grupo]
        if indices:
            p.append("Hace parte de: " + ", ".join(indices) + ".")
        temas = [n for n, lista in TEMAS.items() if t in lista]
        if temas:
            p.append("Temas relacionados: " + ", ".join(temas) + ".")
    else:
        p.append({"etf": "Es un ETF: se compra como una acción y reúne varios activos; cobra una comisión anual.",
                  "cripto": "Cotiza 24/7 y es muy volátil.",
                  "futuros": "Los futuros tienen vencimiento y apalancamiento: las pérdidas pueden crecer rápido.",
                  "forex": "El par sube cuando la primera moneda se fortalece frente a la segunda.",
                  "indices": "Es un indicador de referencia: no se compra directamente, sino con fondos o derivados.",
                  "bonos": "El dato es el rendimiento en %: cuando sube, el precio de los bonos baja."}[x["tipo"]])
    return " ".join(p)


# ---- visor de activos (como un screener) ----
def universo_visor(tipo):
    todos = []
    for a in ACCIONES:
        todos.append({"t": a["t"], "tipo": "acciones", "nombre": NOMBRES_TOP.get(a["t"]), "descripcion": (DESCRIPCIONES.get(a["t"]) or ("", "", ""))[1], "sector": a["sector"],
                      "industria": a["industria"], "pais": a["pais"], "cap_aprox": a["cap"]})
    for x in ETFS:
        todos.append({"t": x["t"], "tipo": "etf", "nombre": x["nombre"], "sector": x["grupo"], "cap_aprox": x["peso"]})
    for x in CRIPTOS:
        todos.append({"t": x["t"], "tipo": "cripto", "nombre": x["nombre"], "sector": x["grupo"], "cap_aprox": x["peso"]})
    for x in FUTUROS:
        todos.append({"t": x["t"], "tipo": "futuros", "nombre": x["nombre"], "sector": x["grupo"]})
    for x in FOREX:
        todos.append({"t": x["t"], "tipo": "forex", "nombre": x["nombre"]})
    for x in INDICES:
        todos.append({"t": x["t"], "tipo": "indices", "nombre": x["nombre"]})
    for x in BONOS:
        todos.append({"t": x["t"], "tipo": "bonos", "nombre": x["nombre"]})
    por_tipo = {"forex": "Divisas", "indices": "Índices", "bonos": "Renta fija"}
    for x in todos:
        x.setdefault("sector", por_tipo.get(x["tipo"]))
        if not x.get("descripcion"):
            x["descripcion"] = DESC_OTROS.get(x["t"], "")
    for x in todos:
        x["ampliacion"] = ampliar(x)
    return todos if tipo == "todos" else [x for x in todos if x["tipo"] == tipo]


@app.route("/api/info")
def api_info():
    s = request.args.get("simbolo", "")
    b = next((x for x in universo_visor("todos") if x["t"] == s), {})
    if not b.get("descripcion"):
        p = perfil(s)
        b = {**b, "nombre": b.get("nombre") or p["nombre"], "sector": b.get("sector") or p["sector"], "descripcion": p["descripcion"]}
    return jsonify({k: b.get(k) or "" for k in ("nombre", "sector", "descripcion", "ampliacion")})


@app.route("/api/catalogo")
def api_catalogo():
    return jsonify([{"t": b["t"], "nombre": b.get("nombre") or b["t"], "tipo": b["tipo"]} for b in universo_visor("todos")])


@app.route("/api/visor")
def api_visor():
    tipo = request.args.get("tipo", "todos")
    periodo = request.args.get("periodo", "1d")
    base = universo_visor(tipo)
    claves = []
    for b in base:
        for c in {(b["t"], "ficha"), clave_periodo(b["t"], periodo)}:
            if c:
                lanzar_clave(c)
                claves.append(c)
    q = quote_lote([b["t"] for b in base if b["tipo"] in ("acciones", "etf", "cripto")])
    _esperar(claves)
    datos, pend = [], 0
    for b in base:
        val, listo = _leer((b["t"], "ficha"))
        cp, _, listo2 = cambio_y_precio(b["t"], periodo, q)
        if not (listo and listo2):
            pend += 1
        f = dict(val) if val else {}
        f.pop("spark", None)
        f.pop("_c", None)
        ex = q.get(b["t"]) or {}
        fila = dict(b)
        fila.update(f)
        fila["cp"] = cp
        fila["nombre"] = ex.get("nombre") or f.get("nombre") or b.get("nombre") or b["t"]
        fila["cap"] = ex.get("cap") or (b.get("cap_aprox") * 1e9 if b.get("cap_aprox") else None)
        fila["cap_estimada"] = not ex.get("cap")
        fila["pe"], fila["eps"], fila["dy"] = ex.get("pe"), ex.get("eps"), ex.get("dy")
        datos.append(fila)
    return jsonify({"datos": datos, "pendientes": pend, "total": len(base)})


@app.route("/api/ficha")
def api_ficha():
    s = request.args.get("simbolo", "")
    try:
        f = _cacheado((s, "ficha_sync"), 120, lambda: calcular_ficha(s))
    except Exception as e:
        return jsonify({"error": f"No se pudo traer la ficha: {e}"})
    base = next((b for b in universo_visor("todos") if b["t"] == s), {"t": s})
    ex = quote_lote([s]).get(s) or {}
    f = dict(f)
    f.pop("_c", None)
    f.update({"t": s, "tipo": base.get("tipo"), "sector": base.get("sector"), "industria": base.get("industria"),
              "pais": base.get("pais"), "cap": ex.get("cap") or (base.get("cap_aprox") * 1e9 if base.get("cap_aprox") else None),
              "cap_estimada": not ex.get("cap"), "pe": ex.get("pe"), "eps": ex.get("eps"), "dy": ex.get("dy")})
    f["nombre"] = ex.get("nombre") or f.get("nombre") or base.get("nombre") or s
    f["descripcion"] = base.get("descripcion") or ""
    f["ampliacion"] = base.get("ampliacion") or ""
    return jsonify(f)


# ---- economía por sectores ----
ECO = [
    ("Tasas y bonos de EE.UU.", [("^IRX", "Letra a 13 semanas (rendimiento)"), ("^FVX", "Bono a 5 años (rendimiento)"),
                                 ("^TNX", "Bono a 10 años (rendimiento)"), ("^TYX", "Bono a 30 años (rendimiento)"),
                                 ("TLT", "ETF bonos largo plazo"), ("HYG", "ETF bonos de alto rendimiento")]),
    ("Divisas", [("DX-Y.NYB", "Índice del dólar (DXY)"), ("EURUSD=X", "EUR/USD"), ("GBPUSD=X", "GBP/USD"),
                 ("USDJPY=X", "USD/JPY"), ("USDCOP=X", "Dólar en pesos colombianos"), ("USDMXN=X", "USD/MXN"),
                 ("USDBRL=X", "USD/BRL")]),
    ("Energía", [("CL=F", "Petróleo WTI"), ("BZ=F", "Petróleo Brent"), ("NG=F", "Gas natural")]),
    ("Metales", [("GC=F", "Oro"), ("SI=F", "Plata"), ("HG=F", "Cobre"), ("PL=F", "Platino")]),
    ("Agrícolas", [("ZC=F", "Maíz"), ("ZS=F", "Soya"), ("ZW=F", "Trigo"), ("KC=F", "Café"), ("SB=F", "Azúcar"),
                   ("CC=F", "Cacao")]),
    ("Bolsas del mundo", [("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow Jones"), ("^RUT", "Russell 2000"),
                          ("^GDAXI", "DAX (Alemania)"), ("^FTSE", "FTSE 100 (Reino Unido)"), ("^N225", "Nikkei (Japón)"),
                          ("^HSI", "Hang Seng (Hong Kong)"), ("^BVSP", "Bovespa (Brasil)"), ("^MXX", "IPC (México)")]),
    ("Sectores de la economía de EE.UU.", [("XLK", "Tecnología"), ("XLF", "Finanzas"), ("XLV", "Salud"),
                                           ("XLE", "Energía"), ("XLY", "Consumo cíclico"), ("XLP", "Consumo básico"),
                                           ("XLI", "Industriales"), ("XLU", "Servicios públicos"),
                                           ("XLB", "Materiales"), ("XLRE", "Inmobiliario"), ("XLC", "Comunicación")]),
    ("Latinoamérica", [("USDCOP=X", "Dólar en pesos colombianos"), ("EC", "Ecopetrol"), ("CIB", "Bancolombia"),
                       ("EWZ", "ETF Brasil"), ("EWW", "ETF México"), ("^BVSP", "Bovespa"), ("^MXX", "IPC México")]),
    ("Riesgo y refugio", [("^VIX", "Índice del miedo (VIX)"), ("GC=F", "Oro"), ("BTC-USD", "Bitcoin"),
                          ("TLT", "Bonos del Tesoro largo plazo")]),
]

# (serie FRED, nombre, modo, pasos para variación anual, unidad)
FRED = [
    ("Inflación", [("CPIAUCSL", "Precios al consumidor (IPC)", "yoy", 12, "% anual"),
                   ("CPILFESL", "IPC subyacente (sin comida ni energía)", "yoy", 12, "% anual"),
                   ("PCEPI", "Inflación PCE (la que mira la Fed)", "yoy", 12, "% anual")]),
    ("Empleo", [("UNRATE", "Tasa de desempleo", "nivel", 0, "%"),
                ("PAYEMS", "Empleos creados en el mes (miles)", "cambio", 0, "miles"),
                ("ICSA", "Solicitudes semanales de subsidio", "nivel", 0, "")]),
    ("Tasas y política monetaria", [("FEDFUNDS", "Tasa de la Reserva Federal", "nivel", 0, "%"),
                                    ("DGS2", "Bono a 2 años", "nivel", 0, "%"),
                                    ("DGS10", "Bono a 10 años", "nivel", 0, "%"),
                                    ("T10Y2Y", "Curva de tasas 10 años menos 2 años", "nivel", 0, "pts"),
                                    ("MORTGAGE30US", "Hipoteca a 30 años", "nivel", 0, "%")]),
    ("Crecimiento", [("GDPC1", "PIB real de EE.UU.", "yoy", 4, "% anual"),
                     ("INDPRO", "Producción industrial", "yoy", 12, "% anual")]),
    ("Consumo y vivienda", [("RSAFS", "Ventas minoristas", "yoy", 12, "% anual"),
                            ("UMCSENT", "Confianza del consumidor (Michigan)", "nivel", 0, "índice"),
                            ("HOUST", "Inicio de viviendas (miles)", "nivel", 0, "miles")]),
    ("Dinero", [("M2SL", "Oferta monetaria M2", "yoy", 12, "% anual")]),
]


def _calcular_fred(serie):
    url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + urllib.parse.quote(serie)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        txt = r.read().decode("utf-8")
    datos = []
    for ln in txt.strip().splitlines()[1:]:
        p = ln.split(",")
        if len(p) >= 2 and p[1] not in (".", ""):
            datos.append((p[0], float(p[1])))
    if len(datos) < 3:
        raise ValueError("sin datos")
    return datos[-40:]


def calcular_fred(serie):
    try:
        return _calcular_fred(serie)
    except Exception:
        return [(f, float(v)) for f, v in leer_historico("fred_" + serie)[-40:]]


def fila_fred(spec, d):
    _, nombre, modo, paso, unidad = spec
    f, v = d[-1]
    if modo == "yoy":
        if len(d) <= paso + 1:
            return None
        valor = (d[-1][1] / d[-1 - paso][1] - 1) * 100
        previo = (d[-2][1] / d[-2 - paso][1] - 1) * 100
    elif modo == "cambio":
        valor, previo = d[-1][1] - d[-2][1], d[-2][1] - d[-3][1]
    else:
        valor, previo = d[-1][1], d[-2][1]
    return {"nombre": nombre, "valor": valor, "previo": previo, "unidad": unidad, "fecha": f}


@app.route("/api/economia")
def api_economia():
    simbolos = list(dict.fromkeys(s for _, lst in ECO for s, _ in lst))
    for s in simbolos:
        lanzar_clave((s, "ficha"))
    for _, lst in FRED:
        for spec in lst:
            _lanzar((spec[0], "fred"), 21600, lambda sid=spec[0]: calcular_fred(sid))
    claves = [(s, "ficha") for s in simbolos] + [(spec[0], "fred") for _, lst in FRED for spec in lst]
    _esperar(claves, 9)
    pend = sum(1 for c in claves if not _leer(c)[1])
    mercados = []
    for sec, lst in ECO:
        filas = []
        for s, nombre in lst:
            v, _ = _leer((s, "ficha"))
            filas.append({"t": s, "nombre": nombre, "precio": v and v["precio"], "c1d": v and v["c1d"],
                          "c1w": v and v["c1w"], "c1m": v and v["c1m"], "cytd": v and v["cytd"]})
        mercados.append({"sector": sec, "filas": filas})
    macro = []
    for sec, lst in FRED:
        filas = []
        for spec in lst:
            d, _ = _leer((spec[0], "fred"))
            if d:
                f = fila_fred(spec, d)
                if f:
                    filas.append(f)
        if filas:
            macro.append({"sector": sec, "filas": filas})
    return jsonify({"mercados": mercados, "macro": macro, "pendientes": pend})



# ======================================================================
#  BROKER: IQ Option (datos de sus páginas públicas, consultadas el 2026-12-08)
#  La lista completa vive dentro de su plataforma (se carga con JavaScript y exige
#  la app), así que aquí van los activos que SÍ se leen en sus páginas públicas.
# ======================================================================
IQ_FUENTES = [
    ("ETFs", "https://iqoption.com/es/etfs"), ("Acciones", "https://iqoption.com/es/stocks"),
    ("Forex", "https://iqoption.com/es/forex"), ("Cripto", "https://iqoption.com/es/crypto"),
    ("Lista completa (dentro de la plataforma)", "https://iqoption.com/es/assets"),
]
IQ_CATEGORIAS = {
    "Forex": {"cantidad": "más de 45 pares", "horario": "24 horas, de lunes a viernes",
              "lev": "hasta ×5000 en EUR/USD; ×500 en exóticos; ×200 en USD/BRL y USD/MXN",
              "spread": "desde 0,6 pips en EUR/USD"},
    "Acciones": {"cantidad": "más de 330 CFDs", "horario": "Lun–Vie 16:30–23:00 (UTC+3) en acciones de EE.UU.; algunas OTC fuera de horario",
                 "lev": "hasta ×20", "spread": "desde 0,2 en acciones seleccionadas"},
    "Cripto": {"cantidad": "más de 60 CFDs (más de 80 en margen)", "horario": "24/7, incluye fines de semana",
               "lev": "BTC ×20 (futuros perpetuos ×1000); ETH ×5 (×500); SOL ×5 (×200); DOGE ×150",
               "spread": "BTC 36,01 · ETH 4,01 · SOL 0,45 · XRP 0,0101 (a la fecha de consulta)"},
    "ETFs": {"cantidad": "más de 29 CFDs", "horario": "Lun–Vie 16:30–23:00 (UTC+3)", "lev": "hasta ×20",
             "spread": "desde 0,05; SPY 0,41"},
    "Materias primas": {"cantidad": "más de 18", "horario": "", "lev": "", "spread": ""},
    "Índices": {"cantidad": "más de 22", "horario": "", "lev": "", "spread": ""},
}
IQ_GENERAL = ["Depósito mínimo $10 y operación mínima $1", "Cuenta demo gratis con $10.000 virtuales",
              "Sin comisión: el costo va en el spread; las posiciones que pasan la noche pagan swap",
              "Fines de semana: algunos activos se ofrecen como OTC, con precio fijado por el broker (no existe en Yahoo)",
              "No está disponible para residentes de EE.UU., Canadá, UE/EEE, Reino Unido ni Australia",
              "Son CFDs con apalancamiento: las pérdidas pueden superar rápido lo que arriesgas"]
BROKER_IQ = {}


def _iq(t, nombre, cat, lev=None, otc=False, fuente="página pública"):
    BROKER_IQ[t] = {"n": nombre, "cat": cat, "lev": lev, "otc": otc, "fuente": fuente}


for _t, _n in [("AAPL", "Apple"), ("MELI", "MercadoLibre"), ("YPF", "YPF"), ("TSLA", "Tesla"), ("SPCX", "SpaceX")]:
    _iq(_t, _n, "Acciones", 20)
for _t, _n in [("NVDA", "NVIDIA"), ("AMZN", "Amazon"), ("META", "Meta"), ("BABA", "Alibaba"), ("TSM", "Taiwan Semiconductor"),
               ("SONY", "Sony"), ("BIDU", "Baidu"), ("SAN", "Santander"), ("VOW3.DE", "Volkswagen"),
               ("ADS.DE", "Adidas"), ("AIR.PA", "Airbus")]:
    _iq(_t, _n, "Acciones", 20, fuente="mencionado en su página de acciones")
_iq("V", "VISA", "Acciones", None, True, "lista de opciones binarias (OTC)")
for _t, _n in [("SPY", "S&P 500 ETF"), ("QQQ", "QQQ Trust"), ("GDX", "Gold Miners ETF"), ("IEMG", "Core MSCI Emerging Markets"),
               ("DIA", "Dow Jones ETF"), ("IWM", "Russell 2000 ETF"), ("XLK", "Technology Select Sector"), ("ARKK", "ARK Innovation"),
               ("XLE", "Energy Select Sector"), ("XME", "Metals & Mining"), ("JNUG", "Gold Miners Junior x2"), ("EEM", "Emerging Markets"),
               ("EWW", "México"), ("FXI", "China"), ("IYR", "Real Estate")]:
    _iq(_t, _n, "ETFs", 20)
for _t, _n in [("SQQQ", "UltraPro Short QQQ"), ("XLY", "Consumer Discretionary"), ("TLT", "Bonos Tesoro 20+ años"),
               ("XOP", "Oil & Gas Exploration"), ("IEF", "Bonos Tesoro 7-10 años")]:
    _iq(_t, _n, "ETFs", 20, fuente="lista de ETFs / guías de IQ Option")
_iq("XLU", "Utilities SPDR", "ETFs", None, True, "lista de opciones binarias (OTC)")
for _t, _n, _l in [("EURUSD=X", "EUR/USD", 5000), ("USDTHB=X", "USD/THB", 500), ("USDBRL=X", "USD/BRL", 200), ("USDMXN=X", "USD/MXN", 200),
                   ("USDSAR=X", "USD/SAR", None), ("USDARS=X", "USD/ARS", None), ("USDNGN=X", "USD/NGN", None), ("USDPHP=X", "USD/PHP", None),
                   ("USDBDT=X", "USD/BDT", None), ("USDCOP=X", "USD/COP", None), ("EURZAR=X", "EUR/ZAR", 500), ("GBPZAR=X", "GBP/ZAR", 500),
                   ("GBPSGD=X", "GBP/SGD", 500), ("EURSGD=X", "EUR/SGD", 500), ("EURHKD=X", "EUR/HKD", 500), ("EURCNH=X", "EUR/CNH", None)]:
    _iq(_t, _n, "Forex", _l)
for _t, _n, _l in [("USDZAR=X", "USD/ZAR", 500), ("USDVND=X", "USD/VND", None), ("USDTRY=X", "USD/TRY", None)]:
    _iq(_t, _n, "Forex", _l, True)
for _t, _n in [("GBPUSD=X", "GBP/USD"), ("USDJPY=X", "USD/JPY"), ("USDCHF=X", "USD/CHF")]:
    _iq(_t, _n, "Forex", None, False, "pares principales (su página de forex)")
for _t, _n, _l in [("BTC-USD", "Bitcoin", 20), ("ETH-USD", "Ethereum", 5), ("SOL-USD", "Solana", 5), ("XRP-USD", "Ripple", 5), ("DOGE-USD", "Dogecoin", 150)]:
    _iq(_t, _n, "Cripto", _l)
for _t, _n in [("LTC-USD", "Litecoin"), ("DASH-USD", "Dash")]:
    _iq(_t, _n, "Cripto", None, False, "mencionado en notas de prensa de IQ Option")
_iq("GC=F", "Oro (Gold)", "Materias primas", None, False, "sitio de IQ Option")
_iq("CL=F", "Petróleo crudo", "Materias primas", None, False, "sitio de IQ Option")
_iq("^NDX", "US 100", "Índices", None, False, "página de inicio de IQ Option")


@app.route("/api/broker/iq")
def api_broker_iq():
    en_app = {b["t"] for b in universo_visor("todos")}
    return jsonify({"nombre": "IQ Option", "url": "https://iqoption.com/es/assets", "fecha": "2026-12-08",
                    "fuentes": IQ_FUENTES, "categorias": IQ_CATEGORIAS, "general": IQ_GENERAL,
                    "activos": {t: v for t, v in BROKER_IQ.items() if t in en_app},
                    "sin_equivalente": [t for t in BROKER_IQ if t not in en_app]})



# ======================================================================
#  CALENDARIO ECONÓMICO (feed público de Forex Factory / Fair Economy)
#  Si el feed no responde, se muestran fechas programadas de bancos centrales y el empleo de EE.UU.
# ======================================================================
import datetime as _dt

CAL_URLS = ["https://nfs.faireconomy.media/ff_calendar_lastweek.json",
            "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
            "https://nfs.faireconomy.media/ff_calendar_nextweek.json"]
_cal = {"t": 0, "datos": None, "fuente": ""}
IMPACTO = {"high": "alto", "medium": "medio", "low": "bajo", "holiday": "festivo"}
FOMC_2026 = [(2026, 1, 28), (2026, 3, 18), (2026, 4, 29), (2026, 6, 17), (2026, 7, 29), (2026, 9, 16), (2026, 10, 28), (2026, 12, 9)]
# 2027 (calendarios publicados por la Fed y el BCE; consultados el 2026-12-10)
FOMC_2027 = [(2027, 1, 27), (2027, 3, 17), (2027, 4, 28), (2027, 6, 9), (2027, 7, 28), (2027, 9, 15), (2027, 11, 17)]
BCE_2027 = [(2027, 2, 4), (2027, 3, 18), (2027, 4, 29), (2027, 6, 10), (2027, 7, 22), (2027, 9, 9), (2027, 10, 28), (2027, 12, 16)]
BCE_2026 = [(2026, 2, 5), (2026, 3, 19), (2026, 4, 30), (2026, 6, 11), (2026, 7, 23), (2026, 9, 10), (2026, 10, 29), (2026, 12, 17)]


def _ultimo_domingo(y, m):
    d = _dt.date(y, m + 1, 1) - _dt.timedelta(days=1) if m < 12 else _dt.date(y, 12, 31)
    return d - _dt.timedelta(days=(d.weekday() + 1) % 7)


def _n_domingo(y, m, n):
    d = _dt.date(y, m, 1)
    d += _dt.timedelta(days=(6 - d.weekday()) % 7)
    return d + _dt.timedelta(days=7 * (n - 1))


def _offset_us(f):
    return -4 if _n_domingo(f.year, 3, 2) <= f < _n_domingo(f.year, 11, 1) else -5


def _offset_ue(f):
    return 2 if _ultimo_domingo(f.year, 3) <= f < _ultimo_domingo(f.year, 10) else 1


def _epoch(f, h, mi, off):
    return int((_dt.datetime(f.year, f.month, f.day, h, mi) - _dt.timedelta(hours=off)).replace(tzinfo=_dt.timezone.utc).timestamp())


def calendario_programado():
    ahora = _dt.datetime.now(_dt.timezone.utc).date()
    desde, hasta = ahora - _dt.timedelta(days=10), ahora + _dt.timedelta(days=75)
    ev = []
    for y, m, d in FOMC_2026 + FOMC_2027:
        f = _dt.date(y, m, d)
        if desde <= f <= hasta:
            ev.append({"titulo": "FOMC Federal Funds Rate", "pais": "USD", "t": _epoch(f, 14, 0, _offset_us(f)), "impacto": "alto", "previo": "", "pronostico": ""})
    for y, m, d in BCE_2026 + BCE_2027:
        f = _dt.date(y, m, d)
        if desde <= f <= hasta:
            ev.append({"titulo": "ECB Main Refinancing Rate", "pais": "EUR", "t": _epoch(f, 14, 15, _offset_ue(f)), "impacto": "alto", "previo": "", "pronostico": ""})
    for k in range(3):
        y, m = (ahora.year + (ahora.month - 1 + k) // 12, (ahora.month - 1 + k) % 12 + 1)
        f = _dt.date(y, m, 1)
        f += _dt.timedelta(days=(4 - f.weekday()) % 7)
        if f.month == 1 and f.day <= 2:
            f += _dt.timedelta(days=7)
        if desde <= f <= hasta:
            ev.append({"titulo": "Non-Farm Employment Change (fecha aproximada)", "pais": "USD", "t": _epoch(f, 8, 30, _offset_us(f)), "impacto": "alto", "previo": "", "pronostico": ""})
    return ev


def _bajar_calendario():
    ev = []
    for url in CAL_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=12) as r:
                datos = json.loads(r.read().decode("utf-8"))
        except Exception:
            continue
        for e in datos if isinstance(datos, list) else []:
            try:
                f = _dt.datetime.fromisoformat(str(e["date"]).replace("Z", "+00:00"))
                if f.tzinfo is None:
                    f = f.replace(tzinfo=_dt.timezone.utc)
                ev.append({"titulo": e.get("title", ""), "pais": e.get("country", ""), "t": int(f.timestamp()),
                           "impacto": IMPACTO.get(str(e.get("impact", "")).lower(), "bajo"),
                           "previo": e.get("previous") or "", "pronostico": e.get("forecast") or ""})
            except Exception:
                continue
    vistos, unico = set(), []
    for e in ev:
        k = (e["titulo"], e["pais"], e["t"])
        if k not in vistos:
            vistos.add(k)
            unico.append(e)
    return unico


@app.route("/api/calendario")
def api_calendario():
    if _cal["datos"] is None or time.time() - _cal["t"] > 1800:
        ev = _bajar_calendario()
        if ev:
            _cal.update({"t": time.time(), "datos": sorted(ev, key=lambda x: x["t"]), "fuente": "Forex Factory (feed público)"})
        elif _cal["datos"] is None:
            _cal.update({"t": time.time() - 1500, "datos": sorted(calendario_programado(), key=lambda x: x["t"]),
                         "fuente": "Fechas programadas (aproximadas): el feed del calendario no respondió"})
    eventos = [dict(e, tema=tema_de(e["titulo"])) for e in _cal["datos"]]
    temas = {t: analisis_de(t) for t in {e["tema"] for e in eventos}}
    return jsonify({"eventos": eventos, "temas": temas, "fuente": _cal["fuente"], "actualizado": int(_cal["t"])})


# ======================================================================
#  NOTICIAS (RSS públicos) y BOT DE TELEGRAM
# ======================================================================
import email.utils
import html as _html
import re
import xml.etree.ElementTree as ET

# (fuente, categoría, es de pago, url)
FEEDS = [
    ("Reserva Federal", "Bancos centrales", False, "https://www.federalreserve.gov/feeds/press_all.xml"),
    ("Banco Central Europeo", "Bancos centrales", False, "https://www.ecb.europa.eu/rss/press.html"),
    ("CNBC Economía", "Economía", False, "https://www.cnbc.com/id/20910258/device/rss/rss.html"),
    ("CNBC", "Mercados", False, "https://www.cnbc.com/id/100003114/device/rss/rss.html"),
    ("Investing.com", "Mercados", False, "https://es.investing.com/rss/news.rss"),
    ("Yahoo Finance", "Mercados", False, "https://finance.yahoo.com/news/rssindex"),
    ("MarketWatch", "Mercados", True, "https://feeds.content.dowjones.io/public/rss/mw_topstories"),
    ("Wall Street Journal", "Mercados", True, "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain"),
    ("Cointelegraph", "Cripto", False, "https://cointelegraph.com/rss"),
]
_news = {"t": 0, "items": [], "fallidas": []}
_news_lock = threading.Lock()


def _limpio(s):
    return " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())


def _fecha(s):
    s = (s or "").strip()
    for leer in (email.utils.parsedate_to_datetime, lambda x: _dt.datetime.fromisoformat(x.replace("Z", "+00:00"))):
        try:
            f = leer(s)
            return int((f if f.tzinfo else f.replace(tzinfo=_dt.timezone.utc)).timestamp())
        except Exception:
            pass
    return 0


def _leer_feed(feed):
    fuente, cat, pago, url = feed
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            raiz = ET.fromstring(r.read().strip())
        res = []
        for it in [e for e in raiz.iter() if e.tag.split("}")[-1] in ("item", "entry")][:25]:
            d = {}
            for h in it:
                d.setdefault(h.tag.split("}")[-1], (h.text or "").strip() or h.get("href", ""))
            titulo, link = _limpio(d.get("title")), d.get("link", "")
            if titulo and link.startswith("http"):
                res.append({"titulo": titulo, "fuente": fuente, "cat": cat, "pago": pago, "url": link,
                            "resumen": "" if pago else _limpio(d.get("description") or d.get("summary"))[:280],
                            "t": _fecha(d.get("pubDate") or d.get("published") or d.get("updated") or d.get("date"))})
        return fuente, res
    except Exception:
        return fuente, []


def noticias():
    with _news_lock:
        if time.time() - _news["t"] > 60:
            with ThreadPoolExecutor(6) as ex:
                res = list(ex.map(_leer_feed, FEEDS))
            items = sorted((n for _, l in res for n in l), key=lambda n: -n["t"])[:150]
            _news.update({"t": time.time(), "items": items, "fallidas": [f for f, l in res if not l]})
        return _news


_trad, _trad_cola = {}, set()
_trad_pool = ThreadPoolExecutor(4)
_trad_pausa = 0


def _traducir(n):
    """Título y resumen al español (servicio público de Google, sin clave)."""
    global _trad_pausa
    try:
        if n["url"] not in _trad and time.time() >= _trad_pausa:
            q = urllib.parse.urlencode({"client": "gtx", "sl": "auto", "tl": "es", "dt": "t",
                                        "q": n["titulo"] + "\n" + n["resumen"]})
            with urllib.request.urlopen("https://translate.googleapis.com/translate_a/single?" + q, timeout=8) as r:
                texto = "".join(x[0] for x in json.loads(r.read().decode("utf-8"))[0])
            titulo, _, resumen = texto.partition("\n")
            _trad[n["url"]] = {"titulo": titulo.strip(), "resumen": resumen.strip()}
    except Exception:
        _trad_pausa = time.time() + 120
    finally:
        _trad_cola.discard(n["url"])
    return dict(n, **_trad.get(n["url"], {}))


@app.route("/api/noticias")
def api_noticias():
    d = noticias()
    lista, pendientes = [], 0
    for n in d["items"]:
        if n["fuente"] != "Investing.com" and n["url"] not in _trad and time.time() >= _trad_pausa:
            pendientes += 1
            if n["url"] not in _trad_cola:
                _trad_cola.add(n["url"])
                _trad_pool.submit(_traducir, n)
        lista.append(dict(n, **_trad.get(n["url"], {})))
    return jsonify({"noticias": lista, "fallidas": d["fallidas"], "actualizado": int(d["t"]),
                    "pendientes": pendientes, "sin_traductor": time.time() < _trad_pausa})


TG_USUARIO = "maorozo"
TG_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
_ruta_token = os.path.join(AQUI, "token.txt")
if not TG_TOKEN and os.path.exists(_ruta_token):
    with open(_ruta_token) as _f:
        TG_TOKEN = _f.read().strip()
_ruta_chat = os.path.join(AQUI, "chat_id.txt")


def _tg(metodo, **datos):
    url = "https://api.telegram.org/bot%s/%s" % (TG_TOKEN, metodo)
    with urllib.request.urlopen(url, urllib.parse.urlencode(datos).encode(), timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def _chat_id():
    if os.path.exists(_ruta_chat):
        with open(_ruta_chat) as f:
            return f.read().strip()
    for u in _tg("getUpdates").get("result", []):
        chat = u.get("message", {}).get("chat", {})
        if chat.get("type") == "private" and chat.get("username", "").lower() == TG_USUARIO:
            with open(_ruta_chat, "w") as f:
                f.write(str(chat["id"]))
            _tg("sendMessage", chat_id=chat["id"], text="✅ Bot conectado. Te enviaré noticias y eventos de alto impacto.")
            return str(chat["id"])
    return ""


def _bot():
    vistas, avisados, primera = set(), set(), True
    while True:
        try:
            chat = _chat_id()
            if chat:
                nuevas = [n for n in noticias()["items"] if n["url"] not in vistas]
                if not primera:
                    for n in [n for n in nuevas if n["cat"] in ("Bancos centrales", "Economía")][:5]:
                        vistas.add(n["url"])
                        n = _traducir(n)
                        _tg("sendMessage", chat_id=chat, text="📰 %s\n%s%s\n%s" % (
                            n["titulo"], n["fuente"], " (de pago)" if n["pago"] else "", n["url"]))
                vistas.update(n["url"] for n in nuevas)
                primera = primera and not vistas
                with app.app_context():
                    eventos = api_calendario().get_json()["eventos"]
                for e in eventos:
                    k = (e["titulo"], e["t"])
                    if e["impacto"] == "alto" and 0 < e["t"] - time.time() <= 900 and k not in avisados:
                        _tg("sendMessage", chat_id=chat, text="⏰ En %d min: %s (%s)\nPronóstico: %s · Previo: %s" % (
                            (e["t"] - time.time()) // 60, e["titulo"], e["pais"], e["pronostico"] or "-", e["previo"] or "-"))
                        avisados.add(k)
        except Exception as ex:
            print("Bot de Telegram:", type(ex).__name__)
        time.sleep(60)


if TG_TOKEN and not os.environ.get("SIN_BOT"):
    threading.Thread(target=_bot, daemon=True).start()


# ======================================================================
#  FINVIZ (https://finviz.com/stock?t=AAPL&p=d): ficha por acción/ETF y rendimiento por grupos
#  Se consulta solo bajo demanda, con pausa entre pedidos y caché de 1 hora (uso ligero).
#  Si Finviz bloquea o cambia su página, la app sigue funcionando sin estos datos.
# ======================================================================
FV_URLS = ["https://finviz.com/quote.ashx?t=%s&p=d", "https://finviz.com/stock?t=%s&p=d"]
_fv = {"lock": threading.Lock(), "ultimo": 0.0}
_fv_cache = {}


def _fv_bajar(url):
    with _fv["lock"]:
        espera = 1.5 - (time.time() - _fv["ultimo"])
        if espera > 0:
            time.sleep(espera)
        _fv["ultimo"] = time.time()
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
        "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return r.read().decode("utf-8", "replace")


def _fv_num(s):
    if s is None:
        return None
    s = s.strip().replace(",", "")
    m = re.match(r"^(-?\d+(?:\.\d+)?)\s*([%KMBT]?)$", s)
    if not m:
        return None
    v, u = float(m.group(1)), m.group(2)
    return v * {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}.get(u, 1)


def fv_parsear(html):
    # Finviz hoy reparte los datos en varias tablas (js-snapshot-table); antes era una sola (snapshot-table2).
    tablas = re.findall(r"<table[^>]*snapshot[^>]*>(.*?)</table>", html, re.S | re.I)
    if not tablas:
        raise ValueError("sin tabla")
    campos = {}
    for t in tablas:
        tds = re.findall(r"<td([^>]*)>(.*?)</td>", t, re.S)
        if any("-cp" in a for a, _ in tds):  # las etiquetas llevan la clase snapshot-td2-cp
            etiqueta = None
            for a, c in tds:
                if "-cp" in a:
                    etiqueta = _limpio(c)
                elif etiqueta is not None:
                    campos.setdefault(etiqueta, _limpio(c))
                    etiqueta = None
        else:  # sin clases: etiqueta y valor alternados, tabla por tabla
            celdas = [_limpio(c) for _, c in tds]
            for desfase in (0, 1):  # por si hay una celda extra al inicio
                for i in range(desfase, len(celdas) - 1, 2):
                    campos.setdefault(celdas[i], celdas[i + 1])
    if len(campos) < 10:
        raise ValueError("tabla incompleta")

    def g(*ks):
        for k in ks:
            if campos.get(k) not in (None, "", "-"):
                return campos[k]
        return None

    def n(*ks):
        return _fv_num(g(*ks))

    d = {"pe": n("P/E"), "pe_fwd": n("Forward P/E"), "peg": n("PEG"), "ps": n("P/S"), "pb": n("P/B"),
         "eps": n("EPS (ttm)"), "eps_sig": n("EPS next Y"), "objetivo": n("Target Price"), "recom": n("Recom"),
         "precio": n("Price"), "rsi": n("RSI (14)"), "sma20": n("SMA20"), "sma50": n("SMA50"), "sma200": n("SMA200"),
         "beta": n("Beta"), "atr": n("ATR (14)", "ATR"), "short": n("Short Float", "Short Float / Ratio"),
         "roe": n("ROE"), "roa": n("ROA"), "margen": n("Profit Margin"), "deuda": n("Debt/Eq"),
         "insiders": n("Insider Own"), "inst": n("Inst Own"), "vol_rel": n("Rel Volume"),
         "dividendo": g("Dividend TTM", "Dividend", "Dividend %"), "resultados": g("Earnings"), "cap": g("Market Cap"),
         "max52": g("52W High"), "min52": g("52W Low"),
         "rend": {"Semana": n("Perf Week"), "Mes": n("Perf Month"), "Trimestre": n("Perf Quarter"),
                  "Semestre": n("Perf Half Y"), "Año": n("Perf Year"), "En el año": n("Perf YTD")}}
    perfil = re.findall(r"f=(?:sec|ind|geo)_[^\"'>]*[\"'][^>]*>([^<]+)<", html)
    d["perfil"] = [_limpio(p) for p in perfil[:3]]
    zona = html.find("news-table")
    noticias_fv = []
    if zona >= 0:
        for href, txt in re.findall(r"<a[^>]+href=\"(https?://[^\"]+)\"[^>]*>(.*?)</a>", html[zona:html.find("</table>", zona)], re.S):
            t = _limpio(txt)
            if t:
                noticias_fv.append({"titulo": t, "url": href, "fuente": urllib.parse.urlparse(href).netloc.replace("www.", "")})
    d["noticias"] = noticias_fv[:10]
    for n in d["noticias"][:6]:  # título en español (el original se conserva)
        n["titulo_es"] = _traducir({"url": n["url"], "titulo": n["titulo"], "resumen": ""}).get("titulo", "")
    d["n_campos"] = sum(1 for k, v in d.items() if k not in ("rend", "perfil", "noticias") and v is not None) \
        + sum(1 for v in d["rend"].values() if v is not None)
    if d["n_campos"] < 5:  # la página llegó pero no se reconocieron los datos
        raise ValueError("Finviz cambió el formato de su tabla. Etiquetas vistas: " + ", ".join(list(campos)[:8]))
    return d


def finviz_ficha(simbolo):
    s = simbolo.upper()
    if "." in s or s.startswith("^") or s.endswith(("=X", "=F", "-USD")):
        raise ValueError("Finviz solo cubre acciones y ETF que cotizan en EE.UU.")
    hit, ahora = _fv_cache.get(s), time.time()
    if hit and ahora - hit[0] < (3600 if hit[1] else 600):
        if hit[1]:
            return hit[1]
        raise ValueError(hit[2])
    ultimo = None
    for u in FV_URLS:
        try:
            d = fv_parsear(_fv_bajar(u % urllib.parse.quote(s)))
            d.update({"t": s, "url": FV_URLS[0] % s})
            _fv_cache[s] = (ahora, d, "")
            return d
        except Exception as e:
            ultimo = e
    msg = "Finviz no respondió (suele bloquear consultas automáticas, o cambió su página). Intenta más tarde; el resto de la app funciona igual."
    _fv_cache[s] = (ahora, None, msg)
    raise ValueError(msg + " [" + type(ultimo).__name__ + "]")


@app.route("/api/finviz")
def api_finviz():
    try:
        return jsonify(finviz_ficha(request.args.get("simbolo", "")))
    except Exception as e:
        return jsonify({"error": str(e)})


def fv_grupos(g):
    html = _fv_bajar("https://finviz.com/groups.ashx?g=%s&v=140&o=name" % urllib.parse.quote(g))
    tabla = [[_limpio(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", f, re.S)] for f in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S)]
    tabla = [f for f in tabla if len(f) >= 8]
    enc = next((f for f in tabla if "Name" in f and "Perf Week" in f), None)
    if not enc:
        raise ValueError("sin tabla")
    out = []
    for f in tabla[tabla.index(enc) + 1:]:
        d = dict(zip(enc, f))
        if d.get("Name"):
            out.append({"nombre": d["Name"], "sem": _fv_num(d.get("Perf Week")), "mes": _fv_num(d.get("Perf Month")),
                        "tri": _fv_num(d.get("Perf Quarter")), "sem6": _fv_num(d.get("Perf Half Y")),
                        "anio": _fv_num(d.get("Perf Year")), "ytd": _fv_num(d.get("Perf YTD"))})
    if not out:
        raise ValueError("sin filas")
    return out


@app.route("/api/finviz/grupos")
def api_finviz_grupos():
    g = request.args.get("g", "sector")
    if g not in ("sector", "industry", "country"):
        g = "sector"
    try:
        return jsonify({"grupos": _cacheado(("fvg", g), 3600, lambda: fv_grupos(g))})
    except Exception as e:
        return jsonify({"error": "Finviz no entregó los grupos ahora (" + type(e).__name__ + "). Reintenta más tarde."})


# ======================================================================
#  ANÁLISIS DE IMPACTO DE EVENTOS ECONÓMICOS (reglas generales por tipo de dato)
#  Son lecturas habituales de cómo reacciona el mercado, no predicciones ni consejos.
# ======================================================================
def _regla(pat, tema, que, t_may, gana, pierde, e_gana, e_pierde, t_men):
    return {"pat": re.compile(pat, re.I), "tema": tema, "que": que,
            "si_mayor": {"txt": t_may, "gana": gana, "pierde": pierde, "emp_gana": e_gana, "emp_pierde": e_pierde},
            "si_menor": {"txt": t_men, "gana": pierde, "pierde": gana, "emp_gana": e_pierde, "emp_pierde": e_gana}}


_CREC = ["Tecnología de crecimiento", "Inmobiliario (REIT)", "Cripto", "Pequeñas empresas", "Servicios públicos"]
_CRECE = ["TSLA", "PLTR", "COIN", "PLD", "O", "IWM"]
_BANC = ["Bancos", "Seguros"]
_BANCE = ["JPM", "BAC", "WFC", "SCHW", "PGR"]
_CICL = ["Consumo cíclico", "Industriales", "Bancos", "Transporte"]
_CICLE = ["CAT", "DE", "HD", "UNP", "JPM", "UBER"]
_DEF = ["Salud", "Consumo básico", "Servicios públicos", "Oro y bonos"]
_DEFE = ["JNJ", "PG", "KO", "NEE", "GLD", "TLT"]

REGLAS = [
    _regla(r"Federal Funds Rate|FOMC|Fed Chair|Warsh|Powell", "fed", "Decisión y mensaje de la Reserva Federal",
           "Si la Fed sube tasas o suena más dura: el dinero se encarece, el dólar suele subir y las acciones de crecimiento sufren.",
           _BANC, _CREC, _BANCE, _CRECE,
           "Si la Fed baja tasas o suena más suave: alivio para el crédito y las acciones de crecimiento; los bancos ganan menos margen."),
    _regla(r"\bCPI\b|PCE|\bPPI\b|Inflation", "inflacion", "Inflación (precios)",
           "Inflación más alta de lo esperado: la Fed se endurece. Ganan activos ligados a precios; pierden tecnología, consumo cíclico y bonos largos.",
           ["Energía", "Materias primas", "Oro y mineras"], ["Tecnología de crecimiento", "Consumo cíclico", "Bonos largos", "Inmobiliario (REIT)"],
           ["XOM", "CVX", "NEM", "FCX"], ["AMZN", "TSLA", "NKE", "HD", "TLT"],
           "Inflación más baja de lo esperado: menos presión sobre la Fed; suben tecnología, inmobiliario y bonos; energía y oro pierden atractivo."),
    _regla(r"Non-Farm|Employment Change|ADP|JOLTS|Payroll", "empleo", "Empleo (creación de puestos)",
           "Más empleo del esperado: economía fuerte, pero también más tasas. Favorece a cíclicos y bancos; presiona a bonos, oro y tecnología de crecimiento.",
           _CICL, ["Bonos largos", "Oro", "Tecnología de crecimiento"], _CICLE, ["TLT", "GLD", "PLTR"],
           "Menos empleo del esperado: miedo a desaceleración. Se refugian en defensivos y bonos; sufren los cíclicos, bancos y transporte."),
    _regla(r"Unemployment|Jobless|Claims", "desempleo", "Desempleo y subsidios",
           "Más desempleo / más solicitudes: mercado laboral más débil. Favorece a defensivos y bonos; perjudica a consumo cíclico y bancos.",
           _DEF, ["Consumo cíclico", "Bancos", "Transporte"], _DEFE, ["HD", "NKE", "JPM", "UBER"],
           "Menos desempleo / menos solicitudes: mercado laboral firme. Favorece a consumo y bancos; los bonos y el oro pierden atractivo."),
    _regla(r"\bGDP\b", "pib", "Crecimiento de la economía (PIB)",
           "PIB mayor: economía fuerte. Favorece a cíclicos, industriales, materias primas y al dólar.",
           _CICL + ["Materias primas"], ["Bonos largos", "Defensivos"], _CICLE + ["FCX"], ["TLT", "JNJ"],
           "PIB menor: temor a recesión. Se favorecen defensivos y bonos; sufren cíclicos y materias primas."),
    _regla(r"Retail Sales|Consumer Spending|Core Retail", "consumo", "Ventas minoristas y consumo",
           "Ventas mayores: consumidor fuerte. Favorece a minoristas, restaurantes, comercio electrónico y viajes.",
           ["Minoristas", "Restaurantes", "Comercio electrónico", "Viajes"], ["Bonos largos"], ["WMT", "COST", "AMZN", "MCD", "BKNG"], ["TLT"],
           "Ventas menores: consumidor débil. Presiona a minoristas y consumo cíclico; favorece a consumo básico y descuento."),
    _regla(r"\bISM\b|\bPMI\b|Manufacturing|Industrial Production|Empire State|Philly Fed", "actividad", "Actividad de fábricas y servicios (PMI)",
           "PMI mayor (sobre 50 = expansión): favorece a industriales, maquinaria, materiales y semiconductores.",
           ["Industriales", "Materiales", "Semiconductores"], ["Bonos largos"], ["CAT", "DE", "FCX", "NUE", "AMAT"], ["TLT"],
           "PMI menor (bajo 50 = contracción): presiona a industriales y materiales; favorece a defensivos y bonos."),
    _regla(r"Consumer Confidence|Consumer Sentiment|Michigan", "confianza", "Confianza del consumidor",
           "Más confianza: más disposición a gastar. Favorece a consumo cíclico, viajes y minoristas.",
           ["Consumo cíclico", "Viajes", "Minoristas"], ["Defensivos"], ["AMZN", "HD", "ABNB", "MAR", "TGT"], ["PG", "KO"],
           "Menos confianza: el consumidor se retrae. Presiona a consumo cíclico y viajes."),
    _regla(r"Housing|Home Sales|Building Permits|Mortgage|Existing Home|New Home", "vivienda", "Vivienda e hipotecas",
           "Más actividad inmobiliaria: favorece a constructoras, mejoras del hogar y bancos hipotecarios.",
           ["Constructoras", "Mejoras del hogar", "Bancos"], [], ["HD", "LOW", "WFC", "SHW"], [],
           "Menos actividad inmobiliaria: presiona a constructoras, mejoras del hogar y materiales."),
    _regla(r"Crude Oil|Oil Inventor|OPEC|Natural Gas|\bEIA\b", "petroleo", "Inventarios y oferta de petróleo y gas",
           "Inventarios mayores (más oferta): baja el petróleo; presiona a productoras y servicios petroleros; favorece a aerolíneas y transporte.",
           ["Aerolíneas", "Transporte", "Consumo"], ["Energía", "Servicios petroleros"], ["DAL", "UPS", "FDX"], ["XOM", "COP", "OXY", "SLB", "EC"],
           "Inventarios menores (menos oferta): sube el petróleo; favorece a productoras y servicios petroleros (también a Ecopetrol); presiona a aerolíneas y transporte."),
    _regla(r"\bECB\b|Eurozone|German|Euro Area|French|Italian|Spanish", "europa", "Banco Central Europeo y Eurozona",
           "Dato o tono europeo más duro: el euro se fortalece. Favorece a bancos europeos; presiona a exportadores europeos y a empresas de EE.UU. con deuda en euros.",
           ["Bancos europeos", "Euro"], ["Exportadores europeos", "Lujo"], ["SAN", "BBVA", "HSBC"], ["MC.PA", "AIR.PA", "VOW3.DE"],
           "Dato o tono europeo más suave: el euro se debilita. Favorece a exportadores europeos y lujo; presiona a bancos europeos."),
    _regla(r"\bBOJ\b|Japan|\bYen\b", "japon", "Banco de Japón y Japón",
           "Más duro de lo esperado: el yen se fortalece y se deshacen operaciones apalancadas (carry trade): suele afectar a acciones globales y cripto.",
           ["Yen", "Bancos japoneses"], ["Cripto", "Tecnología global"], ["MUFG"], ["COIN", "NVDA", "MSTR"],
           "Más suave de lo esperado: el yen se debilita; favorece a exportadores japoneses y reduce presión sobre el carry trade."),
    _regla(r"\bBOE\b|Bank Rate|\bMPC\b|Gilt|\bUK\b|\bU\.K\.", "uk", "Banco de Inglaterra y Reino Unido",
           "Más duro: la libra se fortalece. Favorece a bancos británicos; presiona a exportadores.",
           ["Bancos británicos", "Libra"], ["Exportadores británicos"], ["HSBC"], ["UL", "AZN", "SHEL"],
           "Más suave: la libra se debilita. Favorece a exportadores británicos."),
    _regla(r"China|Caixin|\bPBOC\b|Yuan|Chinese", "china", "China",
           "Dato chino más fuerte: favorece a materias primas, mineras y empresas con ventas en China.",
           ["Materias primas", "Minería", "Lujo", "Semiconductores"], [], ["FCX", "BHP", "RIO", "VALE", "BABA", "NVDA"], [],
           "Dato chino más débil: presiona a cobre, hierro, mineras y empresas muy expuestas a China."),
    _regla(r"Trade Balance|Tariff|Import|Export", "comercio", "Comercio exterior y aranceles",
           "Déficit comercial mayor / más aranceles: presiona a importadores y minoristas; favorece a productores locales.",
           ["Productores locales", "Acero"], ["Minoristas importadores", "Automotrices"], ["NUE"], ["WMT", "TGT", "NKE", "F", "GM"],
           "Déficit menor / menos aranceles: alivio para importadores y minoristas."),
]
_GENERICA = {"tema": "otro", "que": "Dato económico",
             "si_mayor": {"txt": "Sin regla específica: mira la reacción de bonos, dólar y futuros del S&P 500 en los primeros minutos; esa reacción dice si el mercado lo leyó como «fuerte» (sube dólar y rendimientos) o «débil».", "gana": [], "pierde": [], "emp_gana": [], "emp_pierde": []},
             "si_menor": {"txt": "Lectura contraria a la anterior.", "gana": [], "pierde": [], "emp_gana": [], "emp_pierde": []}}


def tema_de(titulo):
    for r in REGLAS:
        if r["pat"].search(titulo or ""):
            return r["tema"]
    return "otro"


def analisis_de(tema):
    for r in REGLAS:
        if r["tema"] == tema:
            return {k: v for k, v in r.items() if k != "pat"}
    return _GENERICA


# Hechos recientes (consultados el 2026-12-11 en Reserva Federal, BLS vía Fox Business, CNN y Morningstar)
CONSULTA_RECIENTES = "2026-12-14"
RECIENTES = [
    {'fecha': '2026-12-14', 'titulo': 'Wall Street cierra en rojo tras un inicio positivo', 'pais': 'USD', 'impacto': 'alto', 'resultado': 'S&P 500 −1,15 % (6.984,58) · Nasdaq −1,18 % · Dow −1,01 % · VIX +5,85 %', 'contexto': 'Pesan el temor a tasas altas por más tiempo y las dudas sobre la inversión en IA.', 'analisis': {'txt': 'Más miedo en el mercado: suele salir dinero de crecimiento hacia refugios.', 'gana': ['Consumo básico', 'Oro'], 'pierde': ['Tecnología de crecimiento', 'Bancos'], 'emp_gana': ['PG', 'KO', 'GLD'], 'emp_pierde': ['JPM', 'NVDA', 'ORCL']}},
    {'fecha': '2026-12-14', 'titulo': 'Los bancos arrastran al mercado', 'pais': 'USD', 'impacto': 'alto', 'resultado': 'JPMorgan queda casi 19 % por debajo de su récord de agosto', 'contexto': 'Preocupa que las tasas altas frenen la economía.', 'analisis': {'txt': 'Si la economía se enfría, bajan los préstamos y sube la morosidad.', 'gana': ['Servicios públicos'], 'pierde': ['Bancos'], 'emp_gana': ['NEE', 'SO'], 'emp_pierde': ['JPM', 'BAC', 'WFC', 'C']}},
    {'fecha': '2026-12-14', 'titulo': 'Boeing: nuevo tropiezo con el motor del 777X', 'pais': 'USD', 'impacto': 'medio', 'resultado': 'La acción cae cerca de 4 %', 'contexto': 'Las primeras entregas podrían estar en riesgo.', 'analisis': {'txt': 'Los retrasos aplazan ingresos y afectan a proveedores.', 'gana': [], 'pierde': ['Industriales'], 'emp_gana': ['AIR.PA'], 'emp_pierde': ['BA', 'GE']}},
    {'fecha': '2026-12-14', 'titulo': 'Bristol Myers: decepciona un ensayo clínico', 'pais': 'USD', 'impacto': 'medio', 'resultado': 'La acción se desploma 9,9 %', 'contexto': 'Resultados flojos de milvexian, un fármaco contra el derrame cerebral.', 'analisis': {'txt': 'Cuando falla un ensayo, el mercado recorta las ventas futuras esperadas.', 'gana': [], 'pierde': ['Salud'], 'emp_gana': [], 'emp_pierde': ['BMY']}},
    {'fecha': '2026-12-14', 'titulo': 'Petróleo: ataques a petroleros y menor demanda prevista', 'pais': 'USD', 'impacto': 'medio', 'resultado': 'WTI +0,32 % (77,45 USD)', 'contexto': 'Ataques hutíes empujan al alza; la OPEP recortó su pronóstico de demanda.', 'analisis': {'txt': 'Fuerzas opuestas: el riesgo de suministro sube el precio y la menor demanda lo frena.', 'gana': ['Energía'], 'pierde': ['Aerolíneas'], 'emp_gana': ['XOM', 'CVX', 'EC'], 'emp_pierde': ['DAL']}},
    {"fecha": "2026-12-10", "titulo": "Caída de Wall Street: tasas más altas y dudas sobre la IA", "pais": "USD", "impacto": "alto",
     "resultado": "Dow −1.587 puntos (≈ −3,1 %), su peor día en cinco semanas",
     "contexto": "Tras el alza de la Fed y con inflación aún alta, los inversores temen más subidas de tasas en 2027 y dudan de que la inversión en IA rinda. La salud también pesó, y el CEO de Nvidia estaba citado a una audiencia a puerta cerrada en el Congreso.",
     "analisis": {"txt": "Tasas altas + dudas de IA golpean a lo que cotiza a múltiplos altos. Se favorece el dinero que busca refugio.",
                  "gana": ["Consumo básico", "Servicios públicos", "Oro", "Dólar"], "pierde": ["Semiconductores", "Software", "Tecnología de crecimiento", "Salud", "Cripto"],
                  "emp_gana": ["PG", "KO", "WMT", "GLD"], "emp_pierde": ["NVDA", "AVGO", "AMD", "PLTR", "ORCL", "UNH"]}},
    {"fecha": "2026-12-10", "titulo": "IPC de noviembre (inflación de EE.UU.)", "pais": "USD", "impacto": "alto",
     "resultado": "Mensual −0,1 % · anual 3,7 % · subyacente +0,2 % mensual y 2,9 % anual (en línea con lo esperado). Energía −4,6 % en el mes (+13,9 % anual); gasolina −8,6 % en el mes.",
     "contexto": "La baja del mes vino de la gasolina; la inflación sigue muy por encima de la meta del 2 % y el mercado ve probable otra subida en enero.",
     "analisis": {"txt": "Dato «sin sorpresa» pero alto: mantiene viva la idea de tasas altas por más tiempo. La caída de la gasolina alivia al consumidor, pero resta ingresos a las petroleras.",
                  "gana": ["Aerolíneas", "Transporte", "Consumo (por gasolina más barata)", "Bancos"], "pierde": ["Energía", "Tecnología de crecimiento", "Inmobiliario (REIT)", "Bonos largos"],
                  "emp_gana": ["DAL", "UPS", "FDX", "JPM"], "emp_pierde": ["XOM", "CVX", "COP", "PLD", "TLT"]}},
    {"fecha": "2026-12-09", "titulo": "Decisión de tasas de la Reserva Federal (FOMC)", "pais": "USD", "impacto": "alto",
     "resultado": "Sube 0,25 pts a 4,00–4,25 % (voto 12-0). Proyecciones: tasa mediana 4,6 % a fines de 2027 (dos alzas más); PIB 2026 2,9 %; PCE subyacente 2026 3,3 %.",
     "contexto": "Segunda alza del año, a pesar de las presiones públicas de Trump para recortar. El presidente de la Fed es Kevin Warsh. Próxima reunión: 27 de enero de 2027.",
     "analisis": {"txt": "Política más restrictiva por más tiempo: encarece el crédito, sostiene al dólar y reduce el valor de las acciones con ganancias lejanas. Los bancos ganan margen, pero el crédito se frena.",
                  "gana": ["Bancos", "Seguros", "Dólar"], "pierde": ["Tecnología de crecimiento", "Inmobiliario (REIT)", "Servicios públicos", "Cripto", "Pequeñas empresas", "Emergentes (USD/COP al alza)"],
                  "emp_gana": ["JPM", "BAC", "WFC", "SCHW", "PGR"], "emp_pierde": ["TSLA", "PLTR", "COIN", "PLD", "O", "IWM", "EC", "CIB"]}},
    {"fecha": "2026-12-04", "titulo": "Informe de empleo de noviembre (NFP)", "pais": "USD", "impacto": "alto",
     "resultado": "Los empleos cayeron en 6.000, muy por debajo de lo previsto (según Morningstar).",
     "contexto": "Un mercado laboral débil choca con una Fed que sube tasas por la inflación: riesgo de «estanflación» y de que la Fed termine frenando la economía.",
     "analisis": {"txt": "Empleo débil con tasas al alza aumenta el temor a desaceleración. Se favorecen defensivos y bonos; sufren cíclicos y consumo.",
                  "gana": ["Salud (defensivo)", "Consumo básico", "Servicios públicos", "Bonos"], "pierde": ["Consumo cíclico", "Transporte", "Bancos regionales", "Pequeñas empresas"],
                  "emp_gana": ["JNJ", "PG", "KO", "NEE", "TLT"], "emp_pierde": ["HD", "NKE", "UBER", "IWM"]}},
    {"fecha": "2026-11-05", "titulo": "Venta masiva de acciones de IA", "pais": "USD", "impacto": "alto",
     "resultado": "S&P 500 −4,3 % y Nasdaq −5,5 % en el día (zona de corrección).",
     "contexto": "Golpe a las empresas ligadas a centros de datos; borró lo ganado tras las elecciones de medio mandato. Desde entonces la IA sigue siendo el principal foco de nerviosismo.",
     "analisis": {"txt": "Muestra la dependencia del mercado de unas pocas empresas de IA: cuando se duda de su rentabilidad, arrastran a todo el índice.",
                  "gana": ["Defensivos", "Oro"], "pierde": ["Semiconductores", "Equipos de centros de datos", "Software", "Eléctricas ligadas a IA"],
                  "emp_gana": ["GLD", "PG", "KO"], "emp_pierde": ["NVDA", "AVGO", "SMCI", "ANET", "VST", "CEG"]}},
]


@app.route("/api/recientes")
def api_recientes():
    return jsonify({"consultado": CONSULTA_RECIENTES, "eventos": RECIENTES,
                    "fuentes": ["Reserva Federal (federalreserve.gov)", "BLS vía Fox Business", "CNN", "Morningstar", "Yahoo Finance", "Associated Press", "StockMarketWatch"]})


# ---- App instalable (PWA): manifiesto, service worker e iconos ----
import struct
import zlib
from flask import Response

_iconos = {}


def icono_png(n):
    if n in _iconos:
        return _iconos[n]
    fondo, verde, rojo, ambar = (9, 11, 16), (46, 204, 143), (239, 91, 107), (245, 165, 36)
    filas = [bytearray(bytes(fondo) * n) for _ in range(n)]
    k = n / 512.0

    def rect(x0, y0, x1, y1, col):
        a, b = int(x0 * k), int(x1 * k)
        for y in range(int(y0 * k), int(y1 * k)):
            filas[y][a * 3:b * 3] = bytes(col) * (b - a)

    rect(144, 170, 156, 350, verde); rect(118, 220, 182, 320, verde)
    rect(250, 120, 262, 390, rojo);  rect(224, 170, 288, 290, rojo)
    rect(356, 100, 368, 330, verde); rect(330, 150, 394, 250, verde)
    rect(104, 410, 408, 424, ambar)
    crudo = b"".join(b"\x00" + bytes(f) for f in filas)

    def trozo(tipo, datos):
        c = struct.pack(">I", len(datos)) + tipo + datos
        return c + struct.pack(">I", zlib.crc32(tipo + datos) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0))
           + trozo(b"IDAT", zlib.compress(crudo, 9)) + trozo(b"IEND", b""))
    _iconos[n] = png
    return png


@app.route("/icon-<int:n>.png")
def api_icono(n):
    n = 192 if n < 300 else 512
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"toro-{n}.png"), "rb") as f:
        png = f.read()
    return Response(png, mimetype="image/png", headers={"Cache-Control": "public, max-age=86400"})


@app.route("/toro-arte.jpg")
def api_toro():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "toro-arte.jpg"), "rb") as f:
        return Response(f.read(), mimetype="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})


@app.route("/manifest.webmanifest")
def api_manifest():
    datos = {
        "name": "Atlas", "short_name": "Atlas", "lang": "es", "start_url": "/", "scope": "/",
        "display": "standalone", "orientation": "portrait", "background_color": "#090b10", "theme_color": "#090b10",
        "icons": [
            {"src": "/icon-192.png?v=toro4", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "/icon-512.png?v=toro4", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "/icon-512.png?v=toro4", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    return Response(json.dumps(datos), mimetype="application/manifest+json")


SW_JS = """const CACHE = "mercados-v1";
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.add("/"))); self.skipWaiting(); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))); self.clients.claim(); });
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || u.pathname.startsWith("/api/")) return;
  e.respondWith(fetch(e.request).then(r => { const cp = r.clone(); caches.open(CACHE).then(c => c.put(e.request, cp)); return r; })
    .catch(() => caches.match(e.request).then(m => m || caches.match("/"))));
});
"""


@app.route("/sw.js")
def api_sw():
    return Response(SW_JS, mimetype="application/javascript", headers={"Cache-Control": "no-cache"})


# ---- mejoras: sectores, materias primas y resultados por bolsa ----
for _x in FUTUROS: DESC_OTROS.setdefault(_x["t"], "Contrato a futuro: %s." % _x["nombre"])

@app.route("/api/sectores")
def api_sectores():
    s = {}
    for x in sorted(ACCIONES, key=lambda x: -x["cap"]):
        s.setdefault(x["sector"], []).append({"t": x["t"], "n": NOMBRES_TOP.get(x["t"], x["t"]), "i": x["industria"]})
    m = [{"t": x["t"], "n": x["nombre"], "g": x["grupo"]} for x in FUTUROS if x["grupo"] not in ("Índices", "Bonos")]
    return jsonify({"sectores": s, "materias": m})

BOLSA_ACT = {k: v.split() for k, v in {
 "Tokio": "^N225 7203.T 6758.T 9984.T 8306.T", "Shanghái": "000001.SS 600519.SS 601398.SS", "Hong Kong": "^HSI 0700.HK 9988.HK 1299.HK",
 "Seúl": "^KS11 005930.KS 000660.KS", "Taipéi": "^TWII 2330.TW 2317.TW", "Mumbai": "^NSEI RELIANCE.NS TCS.NS HDFCBANK.NS",
 "Singapur": "^STI D05.SI O39.SI", "Sídney": "^AXJO BHP.AX CBA.AX CSL.AX", "Londres": "^FTSE SHEL.L AZN.L HSBA.L BP.L",
 "Fráncfurt": "^GDAXI SAP.DE SIE.DE VOW3.DE ADS.DE", "París": "^FCHI MC.PA AIR.PA TTE.PA", "Madrid": "^IBEX SAN.MC BBVA.MC ITX.MC",
 "Zúrich": "^SSMI NESN.SW NOVN.SW ROG.SW", "Nueva York": "^GSPC ^IXIC NVDA AAPL MSFT AMZN GOOGL META TSLA AVGO JPM XOM LLY",
 "Toronto": "^GSPTSE RY.TO TD.TO SHOP.TO", "Ciudad de México": "^MXX WALMEX.MX GMEXICOB.MX CEMEXCPO.MX",
 "Bogotá": "ECOPETROL.CL PFCIBEST.CL ISA.CL GEB.CL", "Santiago": "^IPSA SQM-B.SN FALABELLA.SN", "São Paulo": "^BVSP PETR4.SA VALE3.SA ITUB4.SA"}.items()}

def _mov(t):
    try:
        v = pedir_yahoo(t, "1d", "3mo")
        u, p, prev = v[-1], v[-2], v[-22:-1]
        med = lambda l: sum(l) / len(l) if l else 0
        rango = lambda x: (x["high"] - x["low"]) / x["close"]
        vm, rm = med([x["volume"] for x in prev]), med([rango(x) for x in prev])
        return {"t": t, "n": SES.get(t, t), "precio": u["close"], "cambio": (u["close"] / p["close"] - 1) * 100, "fecha": u["time"],
                "vol": u["volume"] / vm if vm else None, "volat": rango(u) / rm if rm else None}
    except Exception:
        return None

@app.route("/api/sesion")
def api_sesion():
    c = request.args.get("c", "")
    def f():
        with ThreadPoolExecutor(6) as ex:
            return [r for r in ex.map(_mov, BOLSA_ACT.get(c, [])) if r]
    return jsonify(_cacheado(("ses", c), 300, f))

# ---- Russell completo, ficha de empresa y nombres por bolsa ----
import csv
SES = {}
for _l in """Tokio:^N225=Nikkei 225,7203.T=Toyota,6758.T=Sony,9984.T=SoftBank,8306.T=Mitsubishi UFJ,6861.T=Keyence,7974.T=Nintendo,8035.T=Tokyo Electron,9983.T=Fast Retailing
Shanghái:000001.SS=Índice de Shanghái,600519.SS=Kweichow Moutai,601398.SS=ICBC,601288.SS=Banco Agrícola de China,601857.SS=PetroChina,600036.SS=China Merchants Bank
Hong Kong:^HSI=Hang Seng,0700.HK=Tencent,9988.HK=Alibaba,1299.HK=AIA,3690.HK=Meituan,0939.HK=China Construction Bank,1810.HK=Xiaomi
Seúl:^KS11=KOSPI,005930.KS=Samsung Electronics,000660.KS=SK Hynix,005380.KS=Hyundai Motor,373220.KS=LG Energy Solution,035420.KS=Naver
Taipéi:^TWII=Índice de Taiwán,2330.TW=TSMC,2317.TW=Foxconn (Hon Hai),2454.TW=MediaTek,2308.TW=Delta Electronics
Mumbai:^NSEI=Nifty 50,RELIANCE.NS=Reliance,TCS.NS=Tata Consultancy,HDFCBANK.NS=HDFC Bank,INFY.NS=Infosys,ICICIBANK.NS=ICICI Bank
Singapur:^STI=Straits Times,D05.SI=DBS,O39.SI=OCBC,U11.SI=UOB,Z74.SI=Singtel
Sídney:^AXJO=ASX 200,BHP.AX=BHP,CBA.AX=Commonwealth Bank,CSL.AX=CSL,NAB.AX=National Australia Bank,WES.AX=Wesfarmers
Londres:^FTSE=FTSE 100,SHEL.L=Shell,AZN.L=AstraZeneca,HSBA.L=HSBC,BP.L=BP,ULVR.L=Unilever,RIO.L=Rio Tinto,GSK.L=GSK
Fráncfurt:^GDAXI=DAX,SAP.DE=SAP,SIE.DE=Siemens,VOW3.DE=Volkswagen,ADS.DE=Adidas,ALV.DE=Allianz,DTE.DE=Deutsche Telekom,BMW.DE=BMW
París:^FCHI=CAC 40,MC.PA=LVMH,AIR.PA=Airbus,TTE.PA=TotalEnergies,OR.PA=L’Oréal,SAN.PA=Sanofi,RMS.PA=Hermès
Madrid:^IBEX=IBEX 35,SAN.MC=Santander,BBVA.MC=BBVA,ITX.MC=Inditex,IBE.MC=Iberdrola,TEF.MC=Telefónica,REP.MC=Repsol
Zúrich:^SSMI=SMI,NESN.SW=Nestlé,NOVN.SW=Novartis,ROG.SW=Roche,UBSG.SW=UBS,ZURN.SW=Zurich Insurance
Nueva York:^GSPC=S&P 500,^IXIC=Nasdaq,NVDA=Nvidia,AAPL=Apple,MSFT=Microsoft,AMZN=Amazon,GOOGL=Alphabet,META=Meta,TSLA=Tesla,AVGO=Broadcom,JPM=JPMorgan,XOM=Exxon Mobil,LLY=Eli Lilly
Toronto:^GSPTSE=S&P/TSX,RY.TO=Royal Bank of Canada,TD.TO=TD Bank,SHOP.TO=Shopify,ENB.TO=Enbridge,CNR.TO=Canadian National,BN.TO=Brookfield
Ciudad de México:^MXX=IPC México,WALMEX.MX=Walmart de México,GMEXICOB.MX=Grupo México,CEMEXCPO.MX=Cemex,GFNORTEO.MX=Banorte,AMXB.MX=América Móvil,FEMSAUBD.MX=Femsa
Bogotá:ECOPETROL.CL=Ecopetrol,PFCIBEST.CL=Grupo Cibest (preferencial),CIBEST.CL=Grupo Cibest,ISA.CL=ISA,GEB.CL=Grupo Energía Bogotá,PFGRUPSURA.CL=Grupo Sura (preferencial),GRUPOARGOS.CL=Grupo Argos,CEMARGOS.CL=Cementos Argos,CELSIA.CL=Celsia,PFAVAL.CL=Grupo Aval (preferencial)
Santiago:^IPSA=IPSA,SQM-B.SN=SQM,FALABELLA.SN=Falabella,CHILE.SN=Banco de Chile,COPEC.SN=Empresas Copec,CENCOSUD.SN=Cencosud
São Paulo:^BVSP=Bovespa,PETR4.SA=Petrobras,VALE3.SA=Vale,ITUB4.SA=Itaú,BBDC4.SA=Bradesco,ABEV3.SA=Ambev,WEGE3.SA=WEG""".splitlines():
    _c, _l2 = _l.split(":", 1)
    _p = [x.split("=", 1) for x in _l2.split(",")]
    SES.update(dict(_p))
    BOLSA_ACT[_c] = [t for t, _ in _p]

RUS = {"r1000": [], "r2000": []}
try:
    with open(os.path.join(AQUI, "russell.csv"), encoding="utf-8") as _f:
        for _i, _t, _n, _s, _v in csv.reader(_f):
            RUS[_i].append({"t": _t, "n": _n, "s": _s, "v": float(_v)})
except OSError:
    pass
for _l3 in RUS.values():
    _l3.sort(key=lambda x: -x["v"])
RUS_INFO = {x["t"]: x for l in RUS.values() for x in l}

def filas_rus(i):
    # mapa de calor: las 200 de mayor peso, para no saturar el servidor gratis
    total = sum(x["v"] for x in RUS[i]) or 1
    escala = (70700 if i == "r1000" else 3500) / total
    return [{"t": x["t"], "grupo": x["s"], "sector": x["s"], "industria": "", "pais": "EE.UU.",
             "cap": x["v"] * escala, "nombre": x["n"]} for x in RUS[i][:200]]

@app.route("/api/russell")
def api_russell():
    base = RUS.get(request.args.get("i"), RUS["r1000"])
    q = quote_lote([x["t"] for x in base], espera=9)
    l = [{**x, **{k: (q.get(x["t"]) or {}).get(k) for k in ("precio", "cambio", "cap")}} for x in base]
    s, b, o = request.args.get("s", ""), request.args.get("q", "").lower(), request.args.get("o", "cap")
    l = [x for x in l if (not s or x["s"] == s) and (not b or b in x["t"].lower() or b in x["n"].lower())]
    con = [x for x in l if x["cambio"] is not None]
    g = {}
    for x in con:
        g.setdefault(x["s"], []).append(x["cambio"])
    claves = {"cap": lambda x: -(x["cap"] or x["v"]), "sube": lambda x: -(x["cambio"] if x["cambio"] is not None else -1e9),
              "baja": lambda x: x["cambio"] if x["cambio"] is not None else 1e9, "nombre": lambda x: x["n"], "precio": lambda x: -(x["precio"] or 0)}
    l.sort(key=claves.get(o, claves["cap"]))
    p = max(0, request.args.get("p", 0, type=int))
    filas = l[p * 20:p * 20 + 20]
    for x in filas:
        if x["precio"] is None:
            try:
                x["precio"], x["cambio"] = variacion(x["t"])[:2]
            except Exception:
                pass
    return jsonify({"filas": filas, "total": len(l), "sectores": sorted({x["s"] for x in base}), "con": len(con),
                    "suben": sum(x["cambio"] > 0 for x in con), "bajan": sum(x["cambio"] < 0 for x in con),
                    "porSector": sorted(((k, sum(v) / len(v)) for k, v in g.items()), key=lambda z: -z[1])})

_perf = {}

def _es(texto):
    try:
        q = urllib.parse.urlencode({"client": "gtx", "sl": "auto", "tl": "es", "dt": "t", "q": texto[:1500]})
        with urllib.request.urlopen("https://translate.googleapis.com/translate_a/single?" + q, timeout=8) as r:
            return "".join(x[0] for x in json.loads(r.read().decode("utf-8"))[0])
    except Exception:
        return texto

# Descripciones de las empresas de las sesiones de bolsa
DESC_SES = dict(l.split("|", 1) for l in """7203.T|Mayor fabricante de autos de Japón; también Lexus.
6758.T|PlayStation, música, cine y sensores de cámara.
9984.T|Holding que invierte en tecnología e inteligencia artificial.
8306.T|Mayor grupo bancario de Japón.
6861.T|Sensores y equipos de automatización industrial.
7974.T|Videojuegos y consolas: Switch, Mario y Zelda.
8035.T|Máquinas para fabricar chips.
9983.T|Dueña de las tiendas de ropa Uniqlo.
000001.SS|Principal índice de la bolsa de Shanghái, China.
600519.SS|Fabricante del licor chino Moutai.
601398.SS|Banco estatal chino, el más grande del mundo por activos.
601288.SS|Gran banco estatal chino con fuerte presencia rural.
601857.SS|Petrolera y gasífera estatal de China.
600036.SS|Banco comercial chino fuerte en clientes particulares.
9988.HK|Comercio electrónico y servicios en la nube de China.
1299.HK|Aseguradora de vida y salud en Asia.
3690.HK|Domicilios de comida y servicios locales en China.
0939.HK|Uno de los mayores bancos estatales de China.
1810.HK|Celulares, electrodomésticos y autos eléctricos.
^KS11|Principal índice de la bolsa de Corea del Sur.
000660.KS|Chips de memoria, clave para la inteligencia artificial.
005380.KS|Fabricante coreano de autos.
373220.KS|Baterías para autos eléctricos.
035420.KS|Principal buscador y portal de internet de Corea.
^TWII|Principal índice de la bolsa de Taiwán.
2330.TW|Mayor fabricante de chips por encargo del mundo.
2317.TW|Ensambla electrónica, incluido el iPhone.
2454.TW|Diseña chips para celulares y otros aparatos.
2308.TW|Fuentes de energía y componentes electrónicos.
^NSEI|Índice de 50 grandes empresas de India.
TCS.NS|Servicios y consultoría tecnológica de India.
HDFCBANK.NS|Mayor banco privado de India.
INFY.NS|Servicios de tecnología y software.
ICICIBANK.NS|Gran banco privado de India.
^STI|Principal índice de la bolsa de Singapur.
D05.SI|Mayor banco de Singapur.
O39.SI|Banco y aseguradora de Singapur.
U11.SI|Banco de Singapur con presencia en el sudeste asiático.
Z74.SI|Principal operadora de telecomunicaciones de Singapur.
^AXJO|Índice de 200 grandes empresas de Australia.
BHP.AX|Una de las mayores mineras del mundo: hierro y cobre.
CBA.AX|Mayor banco de Australia.
CSL.AX|Biotecnología: medicamentos de plasma y vacunas.
NAB.AX|Banco australiano fuerte en préstamos a empresas.
WES.AX|Conglomerado de comercio: tiendas Bunnings y Kmart.
SHEL.L|Petróleo, gas y energía a nivel mundial.
AZN.L|Farmacéutica: cáncer, corazón y respiración.
HSBA.L|Banco internacional muy presente en Asia.
BP.L|Petrolera y energética británica.
ULVR.L|Productos de aseo, belleza y alimentos, como Dove.
RIO.L|Minera angloaustraliana: hierro, aluminio y cobre.
GSK.L|Farmacéutica y vacunas.
SAP.DE|Software de gestión para empresas.
SIE.DE|Automatización, trenes e infraestructura.
ALV.DE|Seguros y gestión de inversiones.
DTE.DE|Telecomunicaciones; controla T-Mobile en EE.UU.
BMW.DE|Autos y motos BMW, Mini y Rolls-Royce.
TTE.PA|Energética francesa: petróleo, gas y electricidad.
OR.PA|Mayor empresa de cosméticos del mundo.
SAN.PA|Farmacéutica francesa.
RMS.PA|Artículos de lujo como los bolsos Birkin.
^IBEX|Índice de las 35 principales acciones de España.
SAN.MC|Banco español muy presente en América.
BBVA.MC|Banco español fuerte en México.
ITX.MC|Dueña de Zara y otras marcas de ropa.
IBE.MC|Eléctrica con gran peso en energías renovables.
TEF.MC|Telecomunicaciones; marca Movistar.
REP.MC|Petróleo, gas y energía.
^SSMI|Principal índice de la bolsa de Suiza.
NOVN.SW|Farmacéutica suiza de medicamentos innovadores.
ROG.SW|Farmacéutica y pruebas de diagnóstico.
UBSG.SW|Banco suizo y gestor de grandes patrimonios.
ZURN.SW|Aseguradora internacional.
^GSPTSE|Principal índice de la bolsa de Toronto.
RY.TO|Mayor banco de Canadá.
TD.TO|Banco canadiense con amplia red en EE.UU.
SHOP.TO|Plataforma para crear tiendas en internet.
ENB.TO|Oleoductos y gasoductos.
CNR.TO|Ferrocarril de carga de Norteamérica.
BN.TO|Gestora de inmuebles, energía e infraestructura.
WALMEX.MX|Supermercados Walmart en México y Centroamérica.
GMEXICOB.MX|Minería de cobre, trenes e infraestructura.
CEMEXCPO.MX|Cementera mexicana con operación mundial.
GFNORTEO.MX|Uno de los mayores bancos de México.
AMXB.MX|Telecomunicaciones; dueña de Claro y Telcel.
FEMSAUBD.MX|Tiendas Oxxo y embotellado de Coca-Cola.
ECOPETROL.CL|Principal petrolera de Colombia.
PFCIBEST.CL|Acción preferencial de la matriz de Bancolombia.
CIBEST.CL|Matriz de Bancolombia.
ISA.CL|Transmisión de energía, vías y telecomunicaciones.
GEB.CL|Energía eléctrica y transporte de gas.
PFGRUPSURA.CL|Holding de seguros, pensiones e inversiones.
GRUPOARGOS.CL|Holding de cemento, energía y concesiones.
CEMARGOS.CL|Cementera colombiana.
CELSIA.CL|Generación y distribución de energía del Grupo Argos.
PFAVAL.CL|Holding de Banco de Bogotá y otros bancos.
^IPSA|Principal índice de la bolsa de Santiago.
SQM-B.SN|Productora de litio y fertilizantes.
FALABELLA.SN|Tiendas por departamento y banco.
CHILE.SN|Uno de los principales bancos de Chile.
COPEC.SN|Combustibles y productos forestales.
CENCOSUD.SN|Supermercados y centros comerciales (Jumbo).
PETR4.SA|Petrolera estatal de Brasil.
VALE3.SA|Minera brasileña de hierro y níquel.
ITUB4.SA|Mayor banco privado de Brasil.
BBDC4.SA|Gran banco privado brasileño.
ABEV3.SA|Cervezas y bebidas.
WEGE3.SA|Motores eléctricos y equipos industriales.""".splitlines())
DESC_OTROS.update(DESC_SES)

# Más descripciones de empresas Russell (solo agrega, no reemplaza)
for _l in """GOOG|Matriz de Google y YouTube (acciones sin voto).
PRAX|Biotecnológica: tratamientos para epilepsia y el sistema nervioso.
RHP|Dueña de grandes hoteles de convenciones.
TGTX|Biotecnológica: tratamiento para esclerosis múltiple.
CTRE|Inmobiliaria de residencias de cuidado y salud.
KRYS|Terapias génicas, sobre todo para la piel.
EAT|Restaurantes Chili's y Maggiano's.
ALKS|Medicamentos para adicciones y trastornos mentales.
PTGX|Biotecnológica de medicamentos basados en péptidos.
RIG|Plataformas de perforación petrolera en el mar.
QLYS|Ciberseguridad en la nube.
SYRE|Biotecnológica: enfermedades inflamatorias del intestino.
HQY|Administra cuentas de ahorro para gastos de salud.
COMP|Corretaje inmobiliario con plataforma tecnológica.
ZETA|Software de mercadeo con datos e inteligencia artificial.
ANF|Tiendas de ropa Abercrombie y Hollister.
SLAB|Chips para aparatos conectados.
FCFS|Casas de empeño y créditos de consumo.
RYTM|Medicamentos para la obesidad de origen genético.
TXG|Equipos para analizar células individuales.
ONB|Banco regional del centro de EE.UU.
FSS|Vehículos y equipos de limpieza y emergencia.
CVLT|Software de respaldo y protección de datos.
JXN|Seguros de ahorro para el retiro.
TRNO|Bodegas industriales en ciudades costeras.
CYTK|Medicamentos para enfermedades del músculo cardíaco.
ZWS|Productos para el manejo del agua en edificios.
PCVX|Desarrolla vacunas.
HNGE|Fisioterapia digital para dolor muscular y articular.
IDCC|Patentes de tecnología móvil y de video.
MAC|Centros comerciales.
FLR|Ingeniería y construcción de grandes obras.
LNTH|Productos radiofarmacéuticos para diagnóstico.
SM|Producción de petróleo y gas.
JBTM|Equipos para procesar alimentos.
GATX|Alquiler de vagones de tren.
FTDR|Planes de garantía para reparaciones del hogar.
TXNM|Electricidad en Nuevo México y Texas.
HUT|Centros de datos y minería de bitcoin.
TEX|Maquinaria para construcción y residuos.
BOX|Almacenamiento de archivos en la nube para empresas.
EPRT|Inmobiliaria de locales arrendados a negocios de servicios.
CMC|Acero y productos para construcción.
CWST|Recolección de basura y reciclaje.
SWX|Distribuidora de gas natural.
OSCR|Seguros de salud.
SIGI|Seguros generales.
BIP|Infraestructura: transporte, energía y datos.
MATX|Transporte marítimo, sobre todo en el Pacífico.
VLY|Banco regional de EE.UU.
CGON|Tratamientos para cáncer de vejiga.
ESE|Equipos de ingeniería para aviación, defensa y energía.
GVA|Construcción de carreteras y materiales.
HAE|Equipos médicos para manejo de sangre y plasma.
TENB|Ciberseguridad: detecta vulnerabilidades.
SUPN|Medicamentos para el sistema nervioso.
OUT|Publicidad exterior: vallas y transporte.
PBF|Refinación de petróleo.
PI|Etiquetas y lectores de radiofrecuencia.
NPO|Productos industriales especializados.
VRNS|Seguridad de datos para empresas.
LGND|Financia medicamentos a cambio de regalías.
VSXY|Ropa interior y belleza Victoria's Secret.
ORA|Energía geotérmica.
MMED|Bombas de insulina y equipos para diabetes.
XMTR|Mercado en internet de piezas fabricadas a pedido.
SXT|Colorantes y sabores.
SBRA|Inmobiliaria del sector salud.
UBSI|Banco regional de EE.UU.
LIVN|Equipos médicos para corazón y sistema nervioso.
SRRK|Biotecnológica: enfermedades musculares.
ESNT|Seguros de hipotecas.
SKY|Casas prefabricadas.
NJR|Gas natural y energía en Nueva Jersey.
IBP|Instala aislamiento y otros productos en viviendas.
LFST|Atención de salud mental.
SSRM|Minería de oro y plata.
CVCO|Casas prefabricadas.
MMSI|Dispositivos médicos.
POR|Electricidad en Oregón.
GBCI|Banco regional del oeste de EE.UU.
ORKA|Biotecnológica: psoriasis y enfermedades inflamatorias.
BCPC|Ingredientes para nutrición y salud.
OGS|Distribuidora de gas natural.
MRCY|Electrónica para defensa.
YOU|Verificación de identidad, usada en aeropuertos.
BCO|Transporte de valores y manejo de efectivo.
VSEC|Repuestos y servicios para aviación.
PECO|Centros comerciales con supermercado.
PTCT|Medicamentos para enfermedades raras.
PLXS|Fabrica electrónica por encargo.
TVTX|Medicamentos para enfermedades raras del riñón.
VCTR|Gestora de inversiones.
NE|Perforación petrolera en el mar.
CON|Centros de salud ocupacional.
HOMB|Banco regional de EE.UU.
KNSA|Medicamentos para enfermedades inflamatorias.
RDNT|Centros de imágenes diagnósticas.
RXO|Intermediación de transporte de carga.
DNTH|Biotecnológica: enfermedades autoinmunes.
KRG|Centros comerciales al aire libre.
HRI|Alquiler de maquinaria y equipos.
RDN|Seguros de hipotecas.
ENS|Baterías industriales.
MGY|Producción de petróleo y gas en Texas.
ERAS|Medicamentos contra el cáncer.
OPCH|Terapias intravenosas a domicilio.
ADPT|Diagnóstico basado en el sistema inmune.
TTAN|Software para empresas de servicios del hogar.
PSMT|Tiendas por membresía en Latinoamérica y el Caribe.
ACIW|Software para pagos.
MIRM|Medicamentos para enfermedades raras del hígado.
CNO|Seguros de vida y salud.
AUB|Banco regional de EE.UU.
SYNA|Chips para pantallas, tacto y conectividad.
NOVT|Componentes de precisión para medicina e industria.
BRZE|Software para comunicarse con clientes.
TPC|Construcción de grandes obras.
AROC|Compresión de gas natural.
SR|Distribuidora de gas natural.
HASI|Financia proyectos de energía limpia.
CNX|Producción de gas natural.
BMI|Medidores de agua.
CAKE|Restaurantes The Cheesecake Factory.
ABCB|Banco del sureste de EE.UU.
NSIT|Venta y servicios de tecnología para empresas.
ATMU|Filtros para motores.
CSW|Productos industriales y para construcción.
LQDA|Medicamentos para hipertensión pulmonar.
MGNI|Plataforma de venta de publicidad digital.
EXPO|Consultoría científica y de ingeniería.
MIR|Equipos para detectar y medir radiación.
ITRI|Medidores inteligentes de energía y agua.
AIR|Servicios y repuestos para aviación.
KGS|Compresión de gas natural.
APLE|Inmobiliaria de hoteles.
SKT|Centros comerciales tipo outlet.
KOD|Tratamientos para enfermedades de la retina.
UFPI|Productos de madera y materiales.
PLMR|Seguros especializados, como de terremoto.
MRX|Intermediación en mercados financieros y materias primas.
GRAL|Pruebas de sangre para detectar cáncer.
CHEF|Distribuye alimentos finos a restaurantes.
NAVN|Software de viajes y gastos de empresa.
GEO|Opera centros de detención y reclusión para gobiernos.
MYRG|Construcción de redes eléctricas.
AX|Banco digital.
CNK|Salas de cine Cinemark.
PRM|Productos contra incendios y químicos especiales.
MTRN|Materiales avanzados y metales especiales.""".splitlines():
    DESC_OTROS.setdefault(*_l.split("|", 1))

def perfil(s):
    if s in _perf:
        return _perf[s]
    b = RUS_INFO.get(s, {})
    d = {"nombre": b.get("n") or SES.get(s) or NOMBRES_TOP.get(s) or s, "sector": b.get("s", ""), "industria": "",
         "pais": "", "web": "", "empleados": None, "descripcion": DESC_OTROS.get(s) or (DESCRIPCIONES.get(s) or ("", "", ""))[1]
         or (f"Empresa del índice Russell. Sector: {b.get('s') or 'sin clasificar'}." if b else "")}
    try:
        op, crumb = sesion_yahoo()
        u = ("https://query2.finance.yahoo.com/v10/finance/quoteSummary/" + urllib.parse.quote(s)
             + "?modules=assetProfile,price&crumb=" + urllib.parse.quote(crumb))
        r = json.loads(op.open(u, timeout=8).read())["quoteSummary"]["result"][0]
        a = r.get("assetProfile") or {}
        d["nombre"] = (r.get("price") or {}).get("longName") or d["nombre"]
        d.update({"industria": _es(a["industry"]) if a.get("industry") else "", "pais": a.get("country", ""),
                  "web": a.get("website", ""), "empleados": a.get("fullTimeEmployees")})
        d["sector"] = d["sector"] or (_es(a["sector"]) if a.get("sector") else "")
        if a.get("longBusinessSummary"):
            d["descripcion"] = _es(a["longBusinessSummary"])
            _perf[s] = d
    except Exception:
        pass
    return d

# ======================================================================
#  ATLAS: fichas de país con datos oficiales del Banco Mundial y del FMI
#  (APIs públicas, gratis y sin clave). Si una fuente no responde, el dato
#  queda vacío: no se inventa nada.
# ======================================================================
PAISES_TXT = """CO|Colombia|América|Bogotá|COP|ECOPETROL.CL,CIBEST.CL,ISA.CL
MX|México|América|Ciudad de México|MXN|^MXX,WALMEX.MX,AMXB.MX
BR|Brasil|América|São Paulo|BRL|^BVSP,PETR4.SA,VALE3.SA
CL|Chile|América|Santiago|CLP|^IPSA,SQM-B.SN,FALABELLA.SN
AR|Argentina|América||ARS|YPF
US|Estados Unidos|América|Nueva York|USD|^GSPC,^IXIC,AAPL,NVDA
CA|Canadá|América|Toronto|CAD|^GSPTSE,RY.TO,SHOP.TO
GB|Reino Unido|Europa|Londres|GBP|^FTSE,SHEL.L,RIO.L,AZN.L
DE|Alemania|Europa|Fráncfurt|EUR|^GDAXI,SAP.DE,SIE.DE
FR|Francia|Europa|París|EUR|^FCHI,MC.PA,TTE.PA
ES|España|Europa|Madrid|EUR|^IBEX,SAN.MC,ITX.MC
CH|Suiza|Europa|Zúrich|CHF|^SSMI,NESN.SW,NOVN.SW
JP|Japón|Asia|Tokio|JPY|^N225,7203.T,6758.T
CN|China|Asia|Shanghái|CNY|000001.SS,600519.SS
HK|Hong Kong|Asia|Hong Kong|HKD|^HSI,0700.HK,9988.HK
KR|Corea del Sur|Asia|Seúl|KRW|^KS11,005930.KS
TW|Taiwán|Asia|Taipéi|TWD|^TWII,2330.TW
IN|India|Asia|Mumbai|INR|^NSEI,RELIANCE.NS,TCS.NS
SG|Singapur|Asia|Singapur|SGD|^STI,D05.SI
SA|Arabia Saudita|Asia|Riad|SAR|2222.SR
AU|Australia|Oceanía|Sídney|AUD|^AXJO,BHP.AX,CBA.AX
ZA|Sudáfrica|África||ZAR|
NG|Nigeria|África||NGN|
EG|Egipto|África||EGP|
TR|Turquía|Asia||TRY|
ID|Indonesia|Asia||IDR|
TH|Tailandia|Asia||THB|
VN|Vietnam|Asia||VND|
PH|Filipinas|Asia||PHP|
AE|Emiratos Árabes|Asia||AED|
IT|Italia|Europa||EUR|
NL|Países Bajos|Europa||EUR|
SE|Suecia|Europa||SEK|
NO|Noruega|Europa||NOK|
PL|Polonia|Europa||PLN|
RU|Rusia|Europa||RUB|
PE|Perú|América||PEN|
UY|Uruguay|América||UYU|
PA|Panamá|América||PAB|
EC|Ecuador|América||USD|
NZ|Nueva Zelanda|Oceanía||NZD|
MA|Marruecos|África||MAD|
KE|Kenia|África||KES|"""
PAISES = {}
for _l in PAISES_TXT.splitlines():
    _c, _n, _co, _b, _m, _t = _l.split("|")
    PAISES[_c] = {"cod": _c, "nombre": _n, "continente": _co, "bolsa": _b, "moneda": _m, "activos": [x for x in _t.split(",") if x]}

# indicador del Banco Mundial -> (etiqueta, unidad)
WB_IND = {
    "SP.POP.TOTL": ("Población", "personas"),
    "NY.GDP.MKTP.CD": ("PIB (US$ actuales)", "usd"),
    "NY.GDP.PCAP.CD": ("PIB por habitante (US$)", "usd"),
    "NY.GDP.MKTP.KD.ZG": ("Crecimiento del PIB", "%"),
    "FP.CPI.TOTL.ZG": ("Inflación anual", "%"),
    "SL.UEM.TOTL.ZS": ("Desempleo", "%"),
    "GC.DOD.TOTL.GD.ZS": ("Deuda del gobierno (% del PIB)", "%"),
    "NE.EXP.GNFS.ZS": ("Exportaciones (% del PIB)", "%"),
}
# indicadores del FMI (proyecciones del World Economic Outlook)
IMF_IND = {"NGDP_RPCH": "Crecimiento del PIB (proyección)", "PCPIPCH": "Inflación (proyección)",
           "LUR": "Desempleo (proyección)", "GGXWDG_NGDP": "Deuda pública (% del PIB, proyección)"}
_atlas_cache = {}


def _json_url(url, espera=12):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Atlas"})
    with urllib.request.urlopen(req, timeout=espera) as r:
        return json.loads(r.read().decode("utf-8"))


def _banco_mundial(cod):
    """Último dato disponible de cada indicador (y los últimos 10 años para el gráfico)."""
    def uno(par):
        ind, (etq, uni) = par
        try:
            d = _json_url(f"https://api.worldbank.org/v2/country/{cod}/indicator/{ind}?format=json&per_page=15&mrv=12", 9)
            serie = sorted((int(x["date"]), x["value"]) for x in (d[1] or []) if x.get("value") is not None)
            return ind, {"etiqueta": etq, "unidad": uni, "anio": serie[-1][0], "valor": serie[-1][1], "serie": serie[-10:]}
        except Exception:
            return ind, None
    with ThreadPoolExecutor(8) as ex:
        return {i: v for i, v in ex.map(uno, WB_IND.items()) if v}


def _fmi(cod):
    """Datos y proyecciones del FMI (el FMI usa códigos de 3 letras para los países)."""
    iso3 = _ISO3.get(cod)
    out = {}
    if not iso3:
        return out
    anio = _dt.date.today().year
    for ind, etq in IMF_IND.items():
        try:
            d = _json_url(f"https://www.imf.org/external/datamapper/api/v1/{ind}/{iso3}", 5)
            v = d["values"][ind][iso3]
            filas = sorted((int(a), x) for a, x in v.items() if x is not None)
            sig = [f for f in filas if f[0] in (anio, anio + 1)]
            if sig:
                out[ind] = {"etiqueta": etq, "proy": sig}
        except Exception:
            continue
    return out


_ISO3 = {"CO": "COL", "MX": "MEX", "BR": "BRA", "CL": "CHL", "AR": "ARG", "US": "USA", "CA": "CAN", "GB": "GBR",
         "DE": "DEU", "FR": "FRA", "ES": "ESP", "CH": "CHE", "JP": "JPN", "CN": "CHN", "HK": "HKG", "KR": "KOR",
         "TW": "TWN", "IN": "IND", "SG": "SGP", "SA": "SAU", "AU": "AUS", "ZA": "ZAF", "NG": "NGA", "EG": "EGY",
         "TR": "TUR", "ID": "IDN", "TH": "THA", "VN": "VNM", "PH": "PHL", "AE": "ARE", "IT": "ITA", "NL": "NLD",
         "SE": "SWE", "NO": "NOR", "PL": "POL", "RU": "RUS", "PE": "PER", "UY": "URY", "PA": "PAN", "EC": "ECU",
         "NZ": "NZL", "MA": "MAR", "KE": "KEN"}


@app.route("/api/atlas/paises")
def api_atlas_paises():
    return jsonify(sorted(PAISES.values(), key=lambda p: (p["continente"], p["nombre"])))


@app.route("/api/atlas/pais")
def api_atlas_pais():
    cod = request.args.get("cod", "").upper()
    if cod not in PAISES:
        return jsonify({"error": "País no encontrado"}), 404
    ahora = time.time()
    if cod in _atlas_cache and ahora - _atlas_cache[cod][0] < 6 * 3600:
        return jsonify(_atlas_cache[cod][1])
    p = dict(PAISES[cod])
    p["activos"] = [{"t": t, "nombre": (NOMBRES_TOP.get(t) or SES.get(t) or t),
                     "descripcion": DESC_OTROS.get(t) or (DESCRIPCIONES.get(t) or ("", "", ""))[1]} for t in p["activos"]]
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.submit(_banco_mundial, cod), ex.submit(_fmi, cod)
        p["banco_mundial"], p["fmi"] = a.result(), b.result()
    p["fuentes"] = "Banco Mundial (World Development Indicators) y FMI (World Economic Outlook)"
    if p["banco_mundial"] or p["fmi"]:
        _atlas_cache[cod] = (ahora, p)
    return jsonify(p)


@app.route("/api/perfil")
def api_perfil():
    return jsonify(perfil(request.args.get("simbolo", "")))

# ───────────── Módulos de señales: Termómetro, Cumplimiento/Scanner y Calculadora P&L ─────────────
import motor

TFS_MTF = (("M15", .15), ("H1", .25), ("H4", .25), ("D1", .35))  # pesos multi-temporalidad


def velas_disco(simbolo, tf):
    """Velas desde historicos/ si el archivo está reciente (<3 h intradía, <24 h diario+); si no, None.
    Evita pedir 30-40 activos a Yahoo en cada escaneo del Radar."""
    intervalo, rango, agrupar = TEMPORALIDADES[tf]
    ruta = ruta_historico(simbolo, intervalo)
    try:
        if time.time() - os.path.getmtime(ruta) > (3 * 3600 if tf in INTRADIA else 24 * 3600):
            return None
        todas = leer_historico(simbolo, intervalo)
        dias = _dias_rango(rango)
        filas = [f for f in todas if dias is None or int(f[0]) >= int(todas[-1][0]) - dias * 86400]
        v = [dict(zip(("time", "open", "high", "low", "close", "volume"), [int(float(f[0]))] + [float(x) for x in f[1:6]])) for f in filas]
        if intervalo == "1d":
            limpio = []
            for x in v:
                if limpio and x["time"] - limpio[-1]["time"] < 72000:
                    limpio.pop()
                limpio.append(x)
            v = limpio
        return (agrupar_velas(v, agrupar) if agrupar > 1 else v) or None
    except Exception:
        return None


def _eval_tf(simbolo, tf, disco=False):
    try:
        v = (velas_disco(simbolo, tf) if disco else None) or velas(simbolo, tf)
        return motor.evaluar(v, tf, tf in INTRADIA)
    except Exception as e:
        return {"error": f"Sin datos para {tf}: {e}"}


def _term(simbolo, tf, segundos=60, disco=False):
    """Evaluación cacheada; los errores NO se guardan (un fallo puntual de Yahoo no debe durar minutos)."""
    clave = ("term", simbolo, tf) + (("disco",) if disco else ())
    if clave in _cache and time.time() - _cache[clave][0] < segundos:
        return _cache[clave][1]
    ev = _eval_tf(simbolo, tf, disco)
    if "error" not in ev:
        _cache[clave] = (time.time(), ev)
    return ev


@app.route("/api/termometro")
def api_termometro():
    """Termómetro 0-100 del activo en la temporalidad pedida + resumen multi-temporalidad."""
    simbolo, tf = request.args.get("simbolo", "BTC-USD"), request.args.get("tf", "D1")
    if tf not in TEMPORALIDADES:
        tf = "D1"
    ev = _term(simbolo, tf)
    if "error" in ev:
        return jsonify(ev)
    mtf, tot, pw = {}, 0.0, 0.0
    for t, w in TFS_MTF:
        e = ev if t == tf else _term(simbolo, t)
        if "error" not in e:
            mtf[t] = {"temp": e["global"]["temp"], "semaforo": e["global"]["semaforo"]}
            tot += e["global"]["temp"] * w
            pw += w
    if tf not in mtf:
        mtf[tf] = {"temp": ev["global"]["temp"], "semaforo": ev["global"]["semaforo"]}
    ev = dict(ev)
    ev["mtf"] = mtf
    if pw:
        t = tot / pw
        ev["mtf_global"] = {"temp": round(t, 1), "semaforo": motor.semaforo(t)}
    return jsonify(ev)


def _fila_scanner(s, nombre, tf):
    ev = _term(s, tf, 300, disco=True)
    r = None if "error" in ev else motor.resumen_scanner(ev)
    return None if not r else dict(r, simbolo=s, nombre=nombre)


ESCANER_PRESUPUESTO = 20  # segundos máximos por petición (gunicorn corta a los 30 s y devuelve HTML, no JSON)


@app.route("/api/scanner")
def api_scanner():
    """Clasifica los activos de un mercado en Listos (>80%), En radar (55-79%) y Alejados (<55%).
    Si Yahoo tarda, devuelve lo calculado hasta ahora (parcial=true); cada activo queda en caché y
    al repetir el escaneo solo se piden los que faltan."""
    from concurrent.futures import as_completed, TimeoutError as _TO
    mercado, tf = request.args.get("mercado", "Cripto"), request.args.get("tf", "D1")
    if mercado not in MERCADOS or tf not in TEMPORALIDADES:
        return jsonify({"error": "Mercado o temporalidad no válidos."})
    try:
        limite = max(1, min(60, int(request.args.get("limite", 30))))
    except ValueError:
        limite = 30
    lista = MERCADOS[mercado][:limite]
    filas, pendientes = [], 0
    ex = ThreadPoolExecutor(8)
    futs = [ex.submit(_fila_scanner, s, n, tf) for s, n in lista]
    try:
        for f in as_completed(futs, timeout=ESCANER_PRESUPUESTO):
            try:
                r = f.result()
                if r:
                    filas.append(r)
            except Exception:
                pass
    except _TO:
        pendientes = sum(1 for f in futs if not f.done())
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
    filas = sorted(filas, key=lambda f: -f["cumplimiento"])
    return jsonify({"mercado": mercado, "tf": tf, "total": len(lista), "calculados": len(filas),
                    "parcial": pendientes > 0, "pendientes": pendientes,
                    "listo": [f for f in filas if f["cat"] == "listo"],
                    "radar": [f for f in filas if f["cat"] == "radar"],
                    "lejos": [f for f in filas if f["cat"] == "lejos"]})


@app.route("/api/pnl", methods=["POST"])
def api_pnl():
    try:
        return jsonify(motor.calcular_pnl(request.get_json(force=True)))
    except Exception as e:
        return jsonify({"error": f"Datos inválidos: {e}"})


@app.route("/api/simular", methods=["POST"])
def api_simular():
    d = request.get_json(force=True)
    try:
        n = max(5, min(500, int(d.get("n", 100))))
        return jsonify(motor.simular_curva(float(d["capital"]), float(d["winrate"]), float(d["rr"]), float(d["riesgo"]), n))
    except Exception as e:
        return jsonify({"error": f"Datos inválidos: {e}"})


@app.route("/api/metricas", methods=["POST"])
def api_metricas():
    return jsonify(motor.metricas_operaciones(request.get_json(force=True).get("cerradas", [])))



@app.errorhandler(Exception)
def _error_json(e):
    from werkzeug.exceptions import HTTPException
    if request.path.startswith("/api/"):
        codigo = e.code if isinstance(e, HTTPException) else 500
        return jsonify({"error": f"Error del servidor ({codigo}): {e}"}), 200
    if isinstance(e, HTTPException):
        return e
    raise e


@app.after_request
def _comprimir(r):
    """Envía las respuestas comprimidas: el celular descarga mucho menos."""
    import gzip
    if ("gzip" not in request.headers.get("Accept-Encoding", "") or r.status_code != 200
            or "Content-Encoding" in r.headers
            or not (r.mimetype.startswith("text/") or "json" in r.mimetype or "javascript" in r.mimetype)):
        return r
    r.direct_passthrough = False
    datos = r.get_data()
    if len(datos) < 1000:
        return r
    r.set_data(gzip.compress(datos, 5))
    r.headers["Content-Encoding"] = "gzip"
    r.headers["Vary"] = "Accept-Encoding"
    r.headers.pop("ETag", None)
    return r


HIST_HORAS = float(os.environ.get("HIST_HORAS", "6"))   # cada cuántas horas se actualizan los históricos
_lock_actualizador = None


def _bucle_actualizador():
    """Un solo proceso (aunque gunicorn tenga varios workers) ejecuta descargar_historicos.py cada HIST_HORAS."""
    global _lock_actualizador
    import subprocess
    import sys
    os.makedirs(DIR_HIST, exist_ok=True)
    try:
        import fcntl
        _lock_actualizador = open(os.path.join(DIR_HIST, ".actualizador.lock"), "w")
        fcntl.flock(_lock_actualizador, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except ImportError:
        pass                      # Windows: sin bloqueo entre procesos
    except OSError:
        return                    # otro worker ya es el actualizador
    informe = ruta_historico("_informe_v2")
    time.sleep(90)            # primero que la app abra; luego se descarga
    while True:
        try:
            edad = time.time() - os.path.getmtime(informe) if os.path.exists(informe) else 1e12
            if edad > HIST_HORAS * 3600 * 0.95:
                print("Actualizando históricos…")
                subprocess.run([sys.executable, os.path.join(AQUI, "descargar_historicos.py")],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=6 * 3600,
                               preexec_fn=(lambda: os.nice(10)) if hasattr(os, "nice") else None)  # baja prioridad
        except Exception as e:
            print("Actualizador de históricos:", e)
        time.sleep(600)


@app.route("/api/historicos")
def api_historicos():
    """Estado de los históricos guardados (para comprobar que se mantienen al día)."""
    archivos, peso, nuevo, viejo = 0, 0, 0, 1e18
    if os.path.isdir(DIR_HIST):
        for f in os.scandir(DIR_HIST):
            if f.name.endswith(".csv") and not f.name.startswith("_"):
                st = f.stat()
                archivos += 1
                peso += st.st_size
                nuevo, viejo = max(nuevo, st.st_mtime), min(viejo, st.st_mtime)
    estado = {}
    try:
        with open(os.path.join(DIR_HIST, "_estado.json")) as fh:
            estado = json.load(fh)
    except Exception:
        pass
    return jsonify({"archivos": archivos, "mb": round(peso / 1e6, 1), "mas_reciente": int(nuevo),
                    "mas_antiguo": int(viejo) if archivos else 0, "cada_horas": HIST_HORAS, "ultima_corrida": estado})


if not os.environ.get("SIN_BOT"):
    threading.Thread(target=_bucle_actualizador, daemon=True).start()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
