# Análisis de pagos y riesgo en una fintech

Proyecto de análisis de datos con Python orientado a evaluar la calidad de los registros de pagos, identificar patrones de riesgo y analizar la distribución de los importes por producto y método de pago.

Se trabaja con **100,000 registros de pagos** de un dataset de formación, cuyas fechas de pago válidas abarcan del 1 al 24 de febrero de 2024. El análisis combina limpieza de datos, integración de tablas, análisis exploratorio y visualización para generar recomendaciones de negocio.

## Principales resultados

| Indicador | Resultado |
|---|---:|
| Registros después de la limpieza | 99,750 |
| Mayor tasa de pagos fallidos | Medium — 18.35 % |
| Mayor tasa de contracargos | High — 12.32 % |
| Importe acumulado de registros sospechosos | US$2,800,000 |
| Peso de los importes sospechosos sobre el total | 51.87 % |

## Tecnologías

**Python · Pandas · NumPy · Matplotlib · Seaborn**

## Datos y metodología

Cada fila del dataset original representa un registro de pago. Se utilizan tres archivos: `pagos_fintech.csv` (transacciones y atributos del cliente), `productos.csv` (catálogo de productos) y `regiones.csv` (catálogo geográfico). El [diccionario de datos](data/diccionario_datos.md) describe las variables.

El flujo de trabajo consta de cuatro etapas: diagnóstico y limpieza, integración de datos mediante `left joins` con validación de cardinalidad, cálculo de indicadores y generación de visualizaciones.

### Calidad de datos

| Problema detectado | Tratamiento |
|---|---|
| 250 registros duplicados eliminados | Selección según la regla observada `customer_id = payment_id + 1`. |
| 6,300 importes negativos tras eliminar duplicados | Conversión a nulos sin eliminar los pagos. |
| 56 importes de US$50,000 tras eliminar duplicados | Marcados como sospechosos; análisis con y sin ellos. |
| Estado `paidd` | Estandarización a `paid`. |
| Monedas EURO y USDT | Reclasificación a USD según el catálogo y las medianas observadas, sin conversión cambiaria. |
| 5,549 fechas de pago y 57 fechas de registro imposibles | Conversión a `NaT`. |
| 38,754 registros con fecha de alta posterior al pago | Identificación y conservación por falta de evidencia para corregirlos. |
| 6,086 registros sin información de cliente | Conservación de los pagos; exclusión de las agrupaciones sin región o segmento. |

Las decisiones priorizan conservar información cuando no existe evidencia suficiente para reconstruir los valores correctos.

## Resultados y hallazgos de negocio

### 1. Pagos fallidos y contracargos por región

![Tasas de pagos fallidos y contracargos por región](graficos/riesgo_region.png)

Caribe presenta la mayor tasa de pagos fallidos (11.06 %), mientras que Europa registra la mayor tasa de contracargos (3.78 %). Andina no registra contracargos en los datos analizados.

**Recomendación:** investigar las causas de rechazo en Caribe y revisar los controles de prevención de contracargos en Europa, sin interpretar la ausencia de contracargos en Andina como garantía de menor riesgo.

### 2. Incidencias por segmento de riesgo

![Tasas de incidencias por segmento de riesgo](graficos/riesgo_segmento.png)

Medium presenta la mayor tasa de pagos fallidos (18.35 %), mientras que High registra la mayor tasa de contracargos (12.32 %) y la menor tasa de fallidos (6.29 %).

**Recomendación:** diferenciar las estrategias de prevención: investigar los rechazos en Medium y priorizar la revisión de contracargos en High.

### 3. Importe acumulado por producto

![Importes por producto con y sin registros sospechosos](graficos/dinero_producto.png)

Al incluir todos los importes, Card lidera con US$1.97 millones. Al excluir los registros sospechosos, Loan pasa al primer lugar con US$901,107.22.

**Recomendación:** validar los importes atípicos antes de utilizar el ranking para definir prioridades comerciales.

### 4. Importe acumulado por método de pago

![Importes por método de pago con y sin registros sospechosos](graficos/dinero_metodo.png)

Transfer lidera con US$1.97 millones al incluir los importes sospechosos. Al excluirlos, Card ocupa el primer lugar con US$976,242.76.

**Recomendación:** verificar las transacciones atípicas y la relación entre productos y métodos de pago antes de tomar decisiones de asignación de recursos.

### Impacto de los valores atípicos

Los 56 registros de US$50,000 representan US$2.8 millones de los US$5.40 millones acumulados. Todos tienen estado `paid`; de ellos, 54 carecen de región y los dos restantes pertenecen a Andina. El patrón sugiere un posible error de carga, pero no permite confirmarlo.

Sin estos registros, el importe acumulado baja a US$2.60 millones. Esta comparación demuestra la sensibilidad de los indicadores financieros a la calidad de los datos.

## Estructura del repositorio

```text
.
├── data/
│   ├── pagos_fintech.csv
│   ├── productos.csv
│   ├── regiones.csv
│   ├── diccionario_datos.md
│   └── pagos_fintech_limpio.csv  # Archivo derivado, regenerable
├── graficos/
│   ├── riesgo_region.png
│   ├── riesgo_segmento.png
│   ├── dinero_producto.png
│   └── dinero_metodo.png
├── limpieza.py                 # Diagnóstico y limpieza
├── analisis.py                 # Integración y cálculo de indicadores
├── visualizacion.py            # Generación de gráficos
├── main.py                     # Orquestación del flujo de trabajo
└── README.md
```

## Instalación y ejecución

Desde la raíz del repositorio, con Python 3.13 recomendado:

```bash
uv sync
uv run main.py
```

En Windows, sustituir el comando de activación por `.venv\Scripts\activate` (CMD) o `.venv\Scripts\Activate.ps1` (PowerShell).

`main.py` ejecuta la limpieza, integra las tablas, calcula los indicadores y guarda los cuatro gráficos en `graficos/`.

Para consultar el diagnóstico y exportar el dataset limpio de forma independiente:

```bash
python limpieza.py
```

## Limitaciones

- Las tasas por región y segmento se calculan sobre 93,664 registros con información disponible; no necesariamente representan todos los pagos.
- Los importes acumulados incluyen todos los estados de pago y excluyen los montos nulos. No equivalen a ingresos, beneficios ni dinero efectivamente liquidado.
- La reclasificación de monedas es un supuesto de limpieza, no una conversión de divisas validada.
- Las inconsistencias de fechas limitan el análisis temporal y los importes sospechosos requieren validación adicional.
- Los resultados son descriptivos: identifican patrones, pero no demuestran sus causas.

## Conclusión

El análisis identifica oportunidades para mejorar la gestión de pagos fallidos y contracargos, y demuestra que validar la calidad de los datos es fundamental antes de utilizar indicadores financieros para tomar decisiones de negocio.
