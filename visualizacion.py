import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from pathlib import Path
from matplotlib.ticker import FuncFormatter

# Carpeta donde se guardan los gráficos.
CARPETA_GRAFICOS = Path(__file__).resolve().parent / "graficos"
CARPETA_GRAFICOS.mkdir(parents=True, exist_ok=True)

# Colores para gráficos de riesgo.
COLOR_FAILED = "#64748B"
COLOR_CHARGEBACK = "#D97757"

# Colores utilizados en los gráficos.
GRIS = "#808080"
AZUL = "steelblue"
ROJO = "indianred"


# 1. Pagos fallidos y chargebacks por región
def graficar_riesgo_region(resultado_region):
    """Compara las tasas de pagos fallidos y chargebacks entre regiones.
    Parámetros: DataFrame con las cantidades y tasas de pagos fallidos y chargebacks agrupadas por región.
    Retorna: Gráfico.
    Nota: Se utiliza un gráfico de barras horizontales apiladas para comparar ambos indicadores dentro de cada región. Las tasas permiten comparar regiones independientemente de su volumen de pagos."""

    # Ordenar las regiones según su tasa total de incidencias.
    datos = resultado_region.sort_values("tasa_total")

    # Crear la figura y los ejes del gráfico.
    fig, ax = plt.subplots(figsize=(10, 4.5))

    # Representar las tasas de pagos fallidos y chargebacks mediante barras apiladas.
    fallidos = ax.barh(
        datos.index,
        datos["tasa_fallidos"],
        color=COLOR_FAILED,
        label="Pagos rechazados (failed)"
    )

    chargebacks = ax.barh(
        datos.index,
        datos["tasa_chargeback"],
        left=datos["tasa_fallidos"],
        color=COLOR_CHARGEBACK,
        label="Contracargos (chargeback)"
    )

    # Mostrar cada tasa dentro de su segmento y el total al final de cada barra.
    ax.bar_label(
        fallidos,
        labels=[f"{v:.1f} %" if v >= 2 else "" for v in datos["tasa_fallidos"]],
        label_type="center",
        color="white"
    )

    ax.bar_label(
        chargebacks,
        labels=[f"{v:.1f} %" if v >= 2 else "" for v in datos["tasa_chargeback"]],
        label_type="center",
        color="white"
    )

    ax.bar_label(
        chargebacks,
        labels=[f"Total {v:.1f} %" for v in datos["tasa_total"]],
        padding=4
    )

    # Configurar el título y los nombres de los ejes.
    ax.set_title(
        "Comparación de pagos fallidos y chargebacks por región",
        loc="left",
        fontweight="bold"
    )

    ax.set_xlabel("Pagos fallidos (% de los pagos normales de cada región)")
    ax.set_ylabel("Región")

    # Establecer un límite que deje espacio para las etiquetas de los totales.
    ax.set_xlim(0, datos["tasa_total"].max() * 1.25)

    # Simplificar los bordes y mostrar la leyenda.
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, -0.15), ncol=2)

    # Ajustar los espacios para evitar que se corten las etiquetas.
    plt.tight_layout()

    # Guardar el gráfico en la carpeta destinada a las visualizaciones.
    fig.savefig(
        CARPETA_GRAFICOS / "riesgo_region.png",
        dpi=300,
        bbox_inches="tight"
    )

    # Devolver la figura.
    return fig


# 2. Pagos fallidos y chargebacks por nivel de riesgo
def graficar_riesgo_segmento(resultado_riesgo):
    """Visualiza las tasas de pagos fallidos y chargebacks por nivel de riesgo.
    Parámetros: DataFrame con las cantidades y tasas de pagos fallidos y chargebacks agrupadas por segmento de riesgo.
    Retorna: Grafico.
    Nota: Se utiliza un mapa de calor para comparar visualmente las tasas de incidencias entre los segmentos de riesgo. 
    Las etiquetas muestran tanto la cantidad de incidencias como su porcentaje respecto al total de pagos de cada segmento."""

    # Seleccionar las tasas que se utilizarán para representar el mapa de calor.
    datos_heatmap = resultado_riesgo[
        ["tasa_fallidos", "tasa_chargeback"]
    ].copy()

    # Cambiar los nombres de las columnas para facilitar su interpretación.
    datos_heatmap.columns = ["Failed", "Chargeback"]

    # Crear un DataFrame para mostrar cantidades y porcentajes en las celdas.
    anotaciones = pd.DataFrame(index=datos_heatmap.index)

    # Preparar las etiquetas de pagos fallidos.
    anotaciones["Failed"] = [
        f"{cantidad:,}\n({tasa:.2f}%)"
        for cantidad, tasa in zip(
            resultado_riesgo["pagos_fallidos"],
            resultado_riesgo["tasa_fallidos"]
        )
    ]

    # Preparar las etiquetas de chargebacks.
    anotaciones["Chargeback"] = [
        f"{cantidad:,}\n({tasa:.2f}%)"
        for cantidad, tasa in zip(
            resultado_riesgo["pagos_chargeback"],
            resultado_riesgo["tasa_chargeback"]
        )
    ]

    # Crear la figura y los ejes del gráfico.
    fig, ax = plt.subplots(figsize=(8, 4))

    # Construir el mapa de calor utilizando las tasas como valores.
    # Las anotaciones muestran la cantidad y el porcentaje de cada indicador.
    sns.heatmap(
        datos_heatmap,
        annot=anotaciones,
        fmt="",
        cmap="YlOrRd",
        linewidths=1,
        cbar_kws={"label": "Tasa de incidencias (%)"},
        ax=ax
    )

    # Configurar el título y los nombres de los ejes.
    ax.set_title(
        "Pagos fallidos y chargebacks según nivel de riesgo",
        loc="left",
        fontweight="bold"
    )

    ax.set_xlabel("Tipo de incidencia")
    ax.set_ylabel("Nivel de riesgo")

    # Ajustar los espacios para evitar que se corten las etiquetas.
    plt.tight_layout()

    # Guardar el gráfico en la carpeta destinada a las visualizaciones.
    fig.savefig(
        CARPETA_GRAFICOS / "riesgo_segmento.png",
        dpi=300,
        bbox_inches="tight"
    )
    
    # Devolver la figura
    return fig


# 3. Dinero procesado por producto
def graficar_dinero_producto(cantidad_producto, producto_sin_sospechosos):
    """Compara el dinero procesado por producto con y sin pagos sospechosos.
    Parámetros: Dinero total procesado por producto, incluyendo los pagos sospechosos, y dinero procesado por producto excluyendo los pagos sospechosos.
    Retorna: Gráfico.
    Nota: Se utiliza un gráfico de barras horizontales agrupadas para mostrar cómo cambia el dinero procesado por producto al excluir los pagos sospechosos de US$50,000."""

    # Combinar los resultados con y sin pagos sospechosos.
    dinero_producto = pd.concat(
        [
            cantidad_producto.rename("con_50000"),
            producto_sin_sospechosos.rename("sin_50000")
        ],
        axis=1
    ).fillna(0)

    # Ordenar los productos según el dinero procesado sin pagos sospechosos.
    dinero_producto = dinero_producto.sort_values("sin_50000")

    # Crear las posiciones y definir el espacio entre las barras.
    y = np.arange(len(dinero_producto))
    alto = 0.4

    # Crear la figura y los ejes del gráfico.
    fig, ax = plt.subplots(figsize=(10, 4.5))

    # Representar el dinero procesado con y sin pagos sospechosos.
    gris = ax.barh(
        y - alto / 2,
        dinero_producto["con_50000"],
        height=alto,
        color=GRIS,
        label="Con los pagos de 50 000"
    )

    azul = ax.barh(
        y + alto / 2,
        dinero_producto["sin_50000"],
        height=alto,
        color=AZUL,
        label="Sin los pagos de 50 000"
    )

    # Mostrar los nombres de los productos en el eje vertical.
    ax.set_yticks(y, dinero_producto.index)

    # Añadir los importes como etiquetas al final de cada barra.
    ax.bar_label(
        gris,
        labels=[f"US${v / 1e6:.2f} M" for v in dinero_producto["con_50000"]],
        padding=4,
        color="#808080"
    )

    ax.bar_label(
        azul,
        labels=[f"US${v / 1e6:.2f} M" for v in dinero_producto["sin_50000"]],
        padding=4
    )

    # Configurar el título y los nombres de los ejes.
    ax.set_title(
        "Dinero procesado por producto, con y sin los pagos sospechosos",
        loc="left",
        fontweight="bold"
    )

    ax.set_xlabel("Dinero procesado en febrero de 2024 (millones de US$)")
    ax.set_ylabel("Tipo de producto")

    # Mostrar los importes del eje horizontal en millones.
    ax.set_xlim(0, dinero_producto["con_50000"].max() * 1.2)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v / 1e6:.1f}")

    # Simplificar los bordes y mostrar la leyenda.
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, -0.15), ncol=2)

    # Ajustar los espacios para evitar que se corten las etiquetas.
    plt.tight_layout()

    # Guardar el gráfico en la carpeta destinada a las visualizaciones.
    fig.savefig(
        CARPETA_GRAFICOS / "dinero_producto.png",
        dpi=300,
        bbox_inches="tight"
)   

    # Devolver la figura.
    return fig


# 4. Dinero procesado por método de pago
def graficar_dinero_metodo(metodo_pago, metodo_sin_sospechosos):
    """Compara el dinero procesado por método de pago con y sin pagos sospechosos.
    Parámetros: Dinero total procesado por método de pago, incluyendo los pagos sospechosos, y dinero procesado por método de pago excluyendo los pagos sospechosos.
    Retorna: Gráfico.
    Nota: Se utiliza un gráfico de barras horizontales agrupadas para mostrar cómo cambia el dinero procesado por método de pago al excluir los pagos sospechosos de US$50,000."""

    # Combinar los resultados con y sin pagos sospechosos.
    dinero_metodo = pd.concat(
        [
            metodo_pago.rename("con_50000"),
            metodo_sin_sospechosos.rename("sin_50000")
        ],
        axis=1
    ).fillna(0)

    # Ordenar los métodos según el dinero procesado sin pagos sospechosos.
    dinero_metodo = dinero_metodo.sort_values("sin_50000")

    # Crear las posiciones y definir el espacio entre las barras.
    y = np.arange(len(dinero_metodo))
    alto = 0.4

    # Crear la figura y los ejes del gráfico.
    fig, ax = plt.subplots(figsize=(10, 4.5))

    # Representar el dinero procesado con y sin pagos sospechosos.
    gris = ax.barh(
        y - alto / 2,
        dinero_metodo["con_50000"],
        height=alto,
        color=GRIS,
        label="Con los pagos de 50 000"
    )

    azul = ax.barh(
        y + alto / 2,
        dinero_metodo["sin_50000"],
        height=alto,
        color=AZUL,
        label="Sin los pagos de 50 000"
    )

    # Mostrar los nombres de los métodos en el eje vertical.
    ax.set_yticks(y, dinero_metodo.index)

    # Añadir los importes como etiquetas al final de cada barra.
    ax.bar_label(
        gris,
        labels=[f"US${v / 1e6:.2f} M" for v in dinero_metodo["con_50000"]],
        padding=4,
        color="#808080"
    )

    ax.bar_label(
        azul,
        labels=[f"US${v / 1e6:.2f} M" for v in dinero_metodo["sin_50000"]],
        padding=4
    )

    # Configurar el título y los nombres de los ejes.
    ax.set_title(
        "Dinero procesado por método de pago, con y sin los pagos sospechosos",
        loc="left",
        fontweight="bold"
    )

    ax.set_xlabel("Dinero procesado en febrero de 2024 (millones de US$)")
    ax.set_ylabel("Método de pago")

    # Mostrar los importes del eje horizontal en millones.
    ax.set_xlim(0, dinero_metodo["con_50000"].max() * 1.2)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v / 1e6:.1f}")

    # Simplificar los bordes y mostrar la leyenda.
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, -0.15), ncol=2)

    # Ajustar los espacios para evitar que se corten las etiquetas.
    plt.tight_layout()

    # Guardar el gráfico en la carpeta destinada a las visualizaciones.
    fig.savefig(
        CARPETA_GRAFICOS / "dinero_metodo.png",
        dpi=300,
        bbox_inches="tight"
    )
    
    # Devolver la figura
    return fig
