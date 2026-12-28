# Panel de Mercados — Rediseño Visual y Estructural (v2.0)

Rediseño completo móvil-primero para la aplicación **Panel de Mercados**, conservando el 100 % de los módulos, datos en tiempo real, señales técnicas, calculadora P&L, mapas de calor y vistas existentes, reorganizados bajo un sistema de diseño financiero moderno.

## Novedades del Rediseño

1.  **Paleta de Colores Dual (Terminal Pro & Papel Financiero)**

    - **Modo Oscuro (dark - Terminal Pro):** Fondo base \#0B0E14, tarjetas elevadas \#131822 y \#1B2230, bordes sutiles \#263042, acentos semánticos \#10B981 (alcista), \#F43F5E (bajista), \#F59E0B (alerta) y \#38BDF8 (interactivo).

    - **Modo Claro (light - Papel Financiero):** Fondo base \#F8FAFC, tarjetas \#FFFFFF, elevación \#F1F5F9, bordes \#E2E8F0.

    - Selector instantáneo en cabecera con persistencia en localStorage.

2.  **Jerarquía Visual y Tipografía Tabular**

    - Uso estricto de font-variant-numeric: tabular-nums en precios, variaciones porcentuales, amplitudes y cálculos de P&L.

    - Escala de lectura en 3 niveles: **Dato héroe** (22px semibold), **Píldoras/KPIs** (máximo 3 columnas visibles con scroll táctil) y **Detalles técnicos en acordeones/pestañas**.

3.  **Arquitectura de Navegación en 5 Pilares (Barra Inferior Fija)**

    - **Inicio:** Cinta personalizable de activos clave, Pulso del Mercado (amplitud visual), Señales destacadas para revisar hoy, Top Subidas/Bajadas por universo y temporalidad, y alertas *Ojo con esto*.

    - **Mapa:** Mapa de calor sectorial e industrial (Finviz), vista Russell 1000/2000 y rendimiento por grupos.

    - **Gráfico:** Gráfico interactivo de velas (Lightweight Charts) con selector de temporalidad (1m a 9Y), indicador de temperatura multi-estrategia y ficha técnica/fundamental en pestañas.

    - **Señales:** Escáner técnico completo (Acciones y Cripto) con filtros por estrategia (Supertrend + EMA200, MACD + ROC, Cruce EMA 20/50 + ADX), nivel de confianza y acceso directo al gráfico o calculadora P&L.

    - **Menú (y Calculadora P&L / Macro):** Calculadora interactiva de P&L y seguimiento de estrategias, calendario macroeconómico, favoritos anclables y descargos legales.

## Archivos

Todos los archivos van juntos en la raíz del repositorio, sin carpetas. Para desplegar: en Render, New → Blueprint y elegir el repositorio.

Esta versión usa datos de ejemplo.
