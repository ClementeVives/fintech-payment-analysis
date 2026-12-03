import pandas as pd
from pathlib import Path

# Carpeta data, calculada a partir de la ubicación de este archivo.
DATA_DIR = Path(__file__).parent / "data"

def diagnosticar(df_pagos):
    """Recibe un DataFrame de pagos. 
    Devuelve una tabla con los nulos, su porcentaje, los tipos de datos y la cantidad de valores únicos de cada columna. 
    También imprime la cantidad de filas con payment_id repetidos."""
    
    nulos = df_pagos.isnull().sum()
    porcentaje = (df_pagos.isnull().mean()*100).round(2) 
    tipo_de_dato = df_pagos.dtypes
    valores_distintos = df_pagos.nunique()
    pagos = pd.DataFrame({"Nulos": nulos,
                          "Porcentaje": porcentaje,
                          "tipo de datos": tipo_de_dato,
                          "valores distintos": valores_distintos})
    
    # Cuento las filas cuyo payment_id ya apareció anteriormente.
    repetidos = df_pagos["payment_id"].duplicated().sum()
    print("Payment ID repetidos:", repetidos)
    
    return pagos



def limpieza(df_pagos):
    
    """Limpia y estandariza los datos de los pagos.
    Parámetros: df_pagos (DataFrame): Datos originales de los pagos.
    Retorna: DataFrame: Copia de los datos con las correcciones aplicadas y columnas adicionales para identificar registros sospechosos o fechas inconsistentes."""
        
    df_limpio = df_pagos.copy()
    
    # Identifico las filas que cumplen la regla observada en el dataset:
    # customer_id = payment_id + 1.
    cumple_regla = df_limpio["customer_id"] == df_limpio["payment_id"] + 1

    # Identifico los payment_id que aparecen más de una vez.
    es_duplicado = df_limpio.duplicated(subset=["payment_id"], keep=False)

    # En los grupos duplicados, conservo la fila que cumple la regla.
    # Las filas que no están duplicadas se conservan también.
    df_limpio = df_limpio.loc[~es_duplicado | cumple_regla].copy()
    
    # Reemplazo las comas por puntos para convertir los montos a números
    # decimales y facilitar las operaciones matemáticas.
    df_limpio["payment_amount"] = df_limpio["payment_amount"].str.replace(",", ".", regex=False).astype(float)
    
    # Marco los montos de 50000 como sospechosos para revisarlos,
    # pero los conservo porque no he confirmado que sean errores.
    df_limpio["monto_sospechoso"] = (df_limpio["payment_amount"] == 50000)

    # Los 6328 montos negativos corresponden a registros con estado paid o paidd; ninguno corresponde a chargeback.
    # Esto sugiere un posible error de signo o de captura.
    # Como no puedo determinar el monto correcto, los convierto en nulos y conservo las filas para no perder el resto de sus datos.
    df_limpio["payment_amount"] = df_limpio["payment_amount"].mask(df_limpio["payment_amount"] < 0)
    
    # Corrijo el error tipográfico "paidd" a "paid" para mantener
    # uniformes los valores de payment_status.
    df_limpio["payment_status"] = df_limpio["payment_status"].replace({"paidd": "paid"})
    
    # Conservo los valores originales para distinguir fechas vacías
    # de fechas que contienen valores imposibles.
    pay_original = df_limpio["pay_dt"].copy()
    signup_original = df_limpio["signup_dt"].copy()

    # Identifico las fechas vacías antes de convertirlas.
    df_limpio["pago_sin_fecha"] = pay_original.isna()
    df_limpio["registro_sin_fecha"] = signup_original.isna()

    # Convierto las fechas imposibles en NaT.
    # En pay_dt se identificó "2024-02-30" (5549 registros).
    # En signup_dt se identificó "2024-13-40" (57 registros).
    df_limpio["pay_dt"] = pd.to_datetime(pay_original, errors="coerce")
    df_limpio["signup_dt"] = pd.to_datetime(signup_original, errors="coerce")

    # Identifico las fechas no vacías que no pudieron convertirse.
    df_limpio["fecha_pago_imposible"] = (pay_original.notna() & df_limpio["pay_dt"].isna())
    df_limpio["fecha_registro_imposible"] = (signup_original.notna() & df_limpio["signup_dt"].isna())
    
    # Identifico los registros donde la fecha de registro es posterior
    # a la fecha del pago, siempre que ambas fechas sean válidas.
    df_limpio["registro_posterior_pago"] = (df_limpio["signup_dt"].notna() & df_limpio["pay_dt"].notna() & (df_limpio["signup_dt"] > df_limpio["pay_dt"]))   
    
    # Corrijo únicamente EURO y USDT a USD.
    # Según productos.csv, la moneda utilizada es USD y las medianas
    # de los montos son iguales entre las distintas monedas.
    # Conservo los valores USD sin modificarlos.
    df_limpio["currency"] = df_limpio["currency"].replace({"EURO": "USD", "USDT": "USD"})
    
    # Marco los pagos cuyo estado de cliente está ausente para revisarlos.
    # No elimino las filas ni invento datos que no están disponibles.
    df_limpio["cliente_sin_datos"] = (df_limpio["status_customer"].isna())
        
    return df_limpio



def resumen(original, limpio):
    """Recibe el DataFrame original y el DataFrame limpio.
    Muestra cuántas filas se eliminaron y cuántos registros fueron
    afectados por cada decisión de limpieza.
    No devuelve ningún valor."""

    print("=== RESUMEN DE LA LIMPIEZA ===")
    print("Filas originales:", len(original))
    print("Filas después de limpiar:", len(limpio))
    print("Duplicados eliminados:", len(original) - len(limpio))

    # Convierto los montos originales a números.
    montos = pd.to_numeric(original["payment_amount"].astype(str).str.replace(",", ".", regex=False), errors="coerce")

    print("Montos negativos convertidos en nulos:", (montos < 0).sum())
    print("Montos de 50000 marcados como sospechosos:", (montos == 50000).sum())

    # Cuento los estados que se corrigen de "paidd" a "paid".
    print("Estados 'paidd' corregidos:", original["payment_status"].eq("paidd").sum())

    # Cuento las monedas EURO y USDT que se corrigen a USD.
    monedas_corregidas = original["currency"].isin(["EURO", "USDT"])
    print("Monedas EURO y USDT corregidas a USD:", monedas_corregidas.sum())

    # Separo las fechas vacías de las fechas imposibles.
    print("Fechas de pago vacías:", limpio["pago_sin_fecha"].sum())
    print("Fechas de pago imposibles:", limpio["fecha_pago_imposible"].sum())
    print("Fechas de registro vacías:", limpio["registro_sin_fecha"].sum())
    print("Fechas de registro imposibles:", limpio["fecha_registro_imposible"].sum())
    
    # Cuento los registros donde la fecha de registro es posterior al pago.
    print("Registros con fecha de registro posterior al pago:", limpio["registro_posterior_pago"].sum())

    # Cuento los registros cuyo status_customer está ausente.
    print("Pagos con status_customer ausente:", limpio["cliente_sin_datos"].sum())
  
    
    
    
if __name__ == "__main__":
    ruta = DATA_DIR / "pagos_fintech.csv"

    original = pd.read_csv(ruta, keep_default_na=False, na_values=[""])

    print("=== DIAGNÓSTICO INICIAL ===")
    print(diagnosticar(original))

    limpio = limpieza(original)

    print("\n=== DIAGNÓSTICO FINAL ===")
    print(diagnosticar(limpio))
    
    print("\n=== EFECTO DE LA LIMPIEZA ===")
    resumen(original, limpio)
    
    limpio.to_csv(DATA_DIR / "pagos_fintech_limpio.csv", index=False)    
    
# Reflexión:
# La moneda se unifica a USD únicamente para los registros identificado como EURO y USDT.
# Esta decisión se basa en la información de productos.csv y en que las medianas de los montos son iguales entre las monedas.
# Se conservan los registros originales en USD sin modificaciones.