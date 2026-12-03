
import pandas as pd
import limpieza as lp
import analisis as an
import visualizacion as vz
import matplotlib.pyplot as plt


def main():

    # 1. Cargar los datos originales
    pagos = pd.read_csv(
        an.DATA_DIR / "pagos_fintech.csv",
        keep_default_na=False,
        na_values=[""]
    )

    # 2. Limpiar los datos
    pagos_limpios = lp.limpieza(pagos)

    if pagos_limpios is None:
        print("No se pudo completar la limpieza.")
        return

    # 3. Enriquecer los datos con información de productos y regiones
    pagos_completos = an.transformar(pagos_limpios)

    if pagos_completos is None:
        print("No se pudo completar la transformación.")
        return

    # 4. Ejecutar los análisis
    resultado_region = an.tasa_fallidos(pagos_completos)
    resultado_riesgo = an.analizar_riesgo(pagos_completos)

    (
        cantidad_producto,
        metodo_pago,
        pivot,
        producto_sin_sospechosos,
        metodo_sin_sospechosos
    ) = an.analizar_productos_metodos(pagos_completos)

# 5. Generar los gráficos.
    figuras = [
        vz.graficar_riesgo_region(resultado_region),

        vz.graficar_riesgo_segmento(resultado_riesgo),

        vz.graficar_dinero_producto(
            cantidad_producto,
            producto_sin_sospechosos
        ),

        vz.graficar_dinero_metodo(
            metodo_pago,
            metodo_sin_sospechosos
        )
    ]



    # Cerrar las figuras para liberar memoria
    for fig in figuras:
        plt.close(fig)

    print("Proyecto ejecutado correctamente.")


if __name__ == "__main__":
    main()

