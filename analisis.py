import pandas as pd
import numpy as np
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

def transformar(pagos):
    """Juntar el DataFrame de pagos con información de productos y regiones.
    Crea columnas para facilitar el análisis.
    Parámetros: pagos, DataFrame de pagos previamente limpiado.
    Retorna: DataFrame enriquecido con información de productos, regiones, fecha, clasificación del importe y estado del pago.
    Nota: Los merges utilizan how="left" para conservar los pagos originales.
    validate="many_to_one" comprueba que las claves de las tablas auxiliares sean únicas para evitar multiplicar filas."""
        
    # Cargar las tablas auxiliares que contienen información de productos y regiones.    
    productos = pd.read_csv(DATA_DIR / "productos.csv")
    regiones = pd.read_csv(DATA_DIR / "regiones.csv")
    
    # Juntar los pagos con información de productos.
    # Se utiliza left para conservar todos los pagos, incluso si algún producto
    # no tiene coincidencia en la tabla de productos.
    # validate="many_to_one" evita que claves duplicadas en productos multipliquen filas.
    # indicator=True permite identificar qué pagos encontraron coincidencia.
    pagos_completos = pagos.merge(
        productos,
        on="product_id",
        how="left",
        validate="many_to_one",
        indicator=True
    )
    
    # Comprobar que el merge no haya multiplicado ni perdido filas.
    assert len(pagos_completos) == len(pagos)
    
    # Revisar las coincidencias con la tabla de productos.
    print("Coincidencias de productos:")
    print(pagos_completos["_merge"].value_counts())
    
    # Eliminar la columna de control antes del siguiente merge.
    # Se volverá a utilizar indicator=True para comprobar las coincidencias de regiones.
    pagos_completos = pagos_completos.drop(columns="_merge")
        
    pagos_completos = pagos_completos.merge(
        regiones,
        on="region_id",
        how="left",
        validate="many_to_one",
        indicator=True
    )
    
    # Comprobar que el merge no haya multiplicado ni perdido filas.
    assert len(pagos_completos) == len(pagos)

    # Revisar las coincidencias con la tabla de regiones.
    print("Coincidencias de regiones:")
    print(pagos_completos["_merge"].value_counts())

    # Contar los pagos que no encontraron una región correspondiente.
    sin_region = pagos_completos["_merge"] == "left_only"
    print("Pagos sin región correspondiente:", sin_region.sum())
    
    # Eliminar la columna de control antes del siguiente merge.
    pagos_completos = pagos_completos.drop(columns="_merge")
    
    # Extraer el mes y el día de la semana a partir de la fecha del pago.
    # Las fechas nulas permanecerán sin valor en estas columnas.
    pagos_completos["mes_pago"] = pagos_completos["pay_dt"].dt.month_name()
    pagos_completos["dia_semana"] = pagos_completos["pay_dt"].dt.day_name()
    
    # Clasificar los pagos.
    # np.select evalúa las condiciones en orden.
    # Los pagos que no cumplen ninguna condición se clasifican como Bajo.
    # La condicion la tome utilizando los resultados de .describe()
    condiciones = [pagos_completos["payment_amount"] > 37.99, pagos_completos["payment_amount"] > 16.99]
    pagos_completos["clasificacion"] = np.select(condiciones, ["Alto", "Medio"], default="Bajo")
    
    # Mantener sin clasificación los pagos cuyo importe es nulo.
    # Un importe desconocido no debe interpretarse automáticamente como Bajo.
    pagos_completos.loc[pagos_completos["payment_amount"].isna(), "clasificacion"] = None
    
    # Identificar los pagos failed o sujetos chargeback.
    # np.select asigna True si el estado es failed o chargeback, y False en otro caso.
    pagos_completos["es_chargeback"] = (pagos_completos["payment_status"] == "chargeback")

    pagos_completos["es_fallido"] = (pagos_completos["payment_status"] == "failed")
    
    return pagos_completos


def tasa_fallidos(df2):
    """Calcula la cantidad y la tasa de pagos fallidos por región.
    Parametro: DataFrame con los datos de los pagos.
    Retorna: Tabla con el total de pagos, los pagos fallidos y la tasa de fallos por región, ordenada de mayor a menor tasa."""

    # Calcular el total de pagos y los fallidos por región
    resultados = df2.groupby("region_name").agg(
        total_pagos=("payment_status", "size"),
        pagos_fallidos=("es_fallido", "sum"),
        pagos_chargeback=("es_chargeback", "sum")
    )


    # Calcular las tasas de cada tipo de incidencia.
    resultados["tasa_fallidos"] = (resultados["pagos_fallidos"] / resultados["total_pagos"] * 100)
    resultados["tasa_chargeback"] = (resultados["pagos_chargeback"] / resultados["total_pagos"] * 100)
    
    # Calcular la tasa total de incidencias.
    resultados["tasa_total"] = resultados["tasa_fallidos"] + resultados["tasa_chargeback"]

    # Ordenar por tasa de fallidos, de mayor a menor.
    resultados = resultados.sort_values("tasa_fallidos", ascending=False)

    # Devolver ambas tasas por región.
    return resultados

# Hallazgos por región:
# Caribe presenta la tasa de pagos fallidos más alta, con 11.06%.
# Europa registra la tasa de chargebacks más alta, con 3.78%.
# Norteamérica presenta la tasa de pagos fallidos más baja, con 9.77%.
# Andina no registra chargebacks en los datos analizados.
#
# Conclusión:
# Caribe y Europa muestran resultados similares en la tasa de pagos
# fallidos, mientras que Europa presenta la mayor tasa de chargebacks.
# Esto demuestra que ambos indicadores deben analizarse por separado.

def analizar_productos_metodos(df2):
    """Analiza el dinero procesado por tipo de producto y método de pago.
    Partametro: df2, DataFrame con los pagos y sus productos.
    Retorna:
    1. cantidad_producto: dinero procesado por tipo de producto.
    2. metodo_pago: dinero procesado por método de pago.
    3. pivot: tabla cruzada por producto y método de pago, con el total por tipo de producto."""

    # Sumar payment_amount por tipo de producto
    cantidad_producto = df2.groupby("product_type")["payment_amount"].sum()

    # Sumar payment_amount por método de pago
    metodo_pago = df2.groupby("pay_method")["payment_amount"].sum()

    # Ordenar ambos resultados de mayor a menor
    cantidad_producto = cantidad_producto.sort_values(ascending=False)
    metodo_pago = metodo_pago.sort_values(ascending=False)

    # Crear pivot_table que cruce productos y métodos de pago
    pivot = df2.pivot_table(
        index="product_type",
        columns="pay_method",
        values="payment_amount",
        aggfunc="sum",
        fill_value=0
        )

    # Calcular el total procesado por cada tipo de producto
    pivot["TOTAL"] = pivot.sum(axis=1).round(0)
    
    # excluir los importes sospechosos
    df_sin_sospechosos = df2.loc[df2["payment_amount"] != 50000].copy()
    
    # Agrupar importes por producto, sin los valores sospechosos
    producto_sin_sospechosos = (df_sin_sospechosos.groupby("product_type")["payment_amount"].sum())

    # Agrupar importes por método de pago, sin los valores sospechosos
    metodo_sin_sospechosos = (df_sin_sospechosos.groupby("pay_method")["payment_amount"].sum())
    
    # Devolver los tres resultados para utilizarlos por separado
    return (cantidad_producto, metodo_pago, pivot, producto_sin_sospechosos, metodo_sin_sospechosos)
# Hallazgos por tipo de producto:
# Incluyendo los importes sospechosos, Card registra el mayor importe procesado, con US$1,965,567.94.
# Al excluir los importes de US$50,000, Loan pasa a ocupar el primer lugar, con US$901,107.22.
# Hallazgos por método de pago:
# Incluyendo los importes sospechosos, Transfer registra el mayor importe procesado, con US$1,965,567.94.
# Al excluir los importes de US$50,000, Card pasa a ocupar el primer lugar, con US$976,242.76.
# Conclusión:
# Los importes sospechosos modifican la distribución del dinero procesado por producto y método de pago.
# Por esta razón, se presentan los resultados con y sin estos importes, evitando asumir que todos los registros de US$50,000 son errores.

def analizar_riesgo(df2):
    """Calcula la cantidad y tasa de pagos fallidos y chargebacks
    por segmento de riesgo.
    Debe contener las columnas 'risk_segment', 'es_fallido' y 'es_chargeback'.
    Retorna: Tabla con el total de pagos, los pagos fallidos, chargeback y la tasa de fallos por segmento de riesgo."""

    # Agrupar los pagos según su segmento de riesgo.
    resultados = df2.groupby("risk_segment").agg(
        total_pagos=("payment_status", "size"),
        pagos_fallidos=("es_fallido", "sum"),
        pagos_chargeback=("es_chargeback", "sum")
    )

    # Calcular las tasas de fallidos y chargebacks.
    resultados["tasa_fallidos"] = (resultados["pagos_fallidos"] / resultados["total_pagos"] * 100)
    resultados["tasa_chargeback"] = (resultados["pagos_chargeback"] / resultados["total_pagos"] * 100)

    # Ordenar según la tasa de pagos fallidos.
    resultados = resultados.sort_values("tasa_fallidos", ascending=False)

    return resultados
# Hallazgos por segmento de riesgo:
# Medium presenta la tasa de pagos fallidos más alta, con 18.35%.
# High presenta la tasa de chargebacks más alta, con 12.32%.
# Low presenta la tasa de pagos fallidos más baja, con 8.45%.
# Medium no registra chargebacks en los datos analizados.
# Conclusión:
# El segmento High concentra una mayor tasa de chargebacks, mientras que Medium presenta una mayor tasa de pagos fallidos.
# Esto evidencia que los pagos fallidos y los chargebacks representan indicadores distintos y deben evaluarse por separado.