
import requests
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import json

st.set_page_config(
    page_title="Accidentes laborales en Chile",
    layout="wide"
)

st.title("Accidentes laborales en Chile")
st.caption("Fuente: Superintendencia de Seguridad Social (SUSESO)")

url = "https://datos.gob.cl/api/3/action/datastore_search"

# Selección del año

anio = st.selectbox(
    "Seleccionar año",
    range(2025, 2020, -1)
)

# Obtención y procesamiento de datos

@st.cache_data(ttl=3600, max_entries=2)
def cargar_datos(anio):

    registros = []
    offset = 0
    limite = 10000

    while True:

        parametros = {
            "resource_id": "15014f8e-db85-48ea-ae21-e60a7bc15eb9",
            "filters": json.dumps({"Ano": anio}),
            "limit": limite,
            "offset": offset,
            "sort": "_id asc"
        }

        respuesta = requests.get(
            url, params=parametros, timeout=60
        )

        respuesta.raise_for_status()

        datos = respuesta.json()

        if not datos["success"]:
            raise ValueError("La consulta API no fue exitosa")

        resultado = datos["result"]
        bloque = resultado["records"]

        registros.extend(bloque)

        offset += len(bloque)

        if offset >= resultado["total"]:
            break

        if not bloque:
            raise ValueError("La descarga de datos está incompleta")

    df = pd.DataFrame(registros)

    if df.empty:
        return df

    for columna in [
        "Hombre", "Mujer", "Total", "Sin informacion"
    ]:
        df[columna] = pd.to_numeric(
            df[columna], errors="coerce"
        )

    return df


try:
    with st.spinner("Obteniendo datos de la SUSESO..."):
        df = cargar_datos(anio)

except Exception as error:
    st.error(f"Error al cargar los datos: {error}")
    st.stop()

if df.empty:
    st.warning("No existen registros para el año seleccionado.")
    st.stop()

st.success("Datos cargados correctamente")

# Filtros interactivos

st.header("Filtros de análisis")

col1, col2, col3 = st.columns(3)

with col1:

    regiones = sorted(
        df["Region"].dropna().unique()
    )

    region = st.selectbox(
        "Seleccionar región",
        ["Todas"] + list(regiones)
    )

with col2:

    actividades = sorted(
        df["Actividad economica (CIIU 2012)"]
        .dropna().unique()
    )

    actividad = st.selectbox(
        "Actividad económica",
        ["Todas"] + list(actividades)
    )

with col3:

    origenes = sorted(
        df["Origen"].dropna().unique()
    )

    origen = st.selectbox(
        "Origen del accidente",
        ["Todos"] + list(origenes)
    )

df_filtrado = df.copy()

if region != "Todas":

    df_filtrado = df_filtrado[
        df_filtrado["Region"] == region
    ]

if actividad != "Todas":

    df_filtrado = df_filtrado[
        df_filtrado["Actividad economica (CIIU 2012)"]
        == actividad
    ]

if origen != "Todos":

    df_filtrado = df_filtrado[
        df_filtrado["Origen"] == origen
    ]

if df_filtrado.empty:
    st.warning("No existen registros para los filtros seleccionados.")
    st.stop()

# Indicadores principales

st.header("Indicadores principales")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Registros",
    len(df_filtrado)
)

c2.metric(
    "Total de accidentes",
    int(df_filtrado["Total"].sum())
)

c3.metric(
    "Hombres",
    int(df_filtrado["Hombre"].sum())
)

c4.metric(
    "Mujeres",
    int(df_filtrado["Mujer"].sum())
)

if df_filtrado["Total"].isna().any():
    st.warning(
        "Existen registros sin un total numérico válido."
    )

# Gráfico 1: Evolución mensual

st.subheader("Evolución mensual de accidentes")

mensual = (
    df_filtrado.groupby("Periodo")["Total"]
    .sum()
    .sort_index()
)

fig, ax = plt.subplots(figsize=(10, 4))

mensual.plot(
    kind="line",
    marker="o",
    color="steelblue",
    ax=ax
)

ax.set_xlabel("Periodo")
ax.set_ylabel("Cantidad de accidentes")
ax.grid(alpha=0.3)

fig.tight_layout()
st.pyplot(fig)
plt.close(fig)

# Gráfico 2: Actividades económicas

st.subheader("Actividades económicas con más accidentes")

actividades_grafico = (
    df_filtrado.groupby(
        "Actividad economica (CIIU 2012)"
    )["Total"]
    .sum()
    .nlargest(10)
    .sort_values()
)

fig, ax = plt.subplots(figsize=(10, 5))

actividades_grafico.plot(
    kind="barh",
    color="steelblue",
    ax=ax
)

ax.set_xlabel("Cantidad de accidentes")
ax.set_ylabel("")

fig.tight_layout()
st.pyplot(fig)
plt.close(fig)

# Gráfico 3: Origen del accidente

st.subheader("Distribución según origen del accidente")

origen_grafico = (
    df_filtrado.groupby("Origen")["Total"]
    .sum()
)

if origen_grafico.sum() > 0:

    fig, ax = plt.subplots(figsize=(7, 4))

    origen_grafico.plot(
        kind="pie",
        autopct="%1.1f%%",
        colors=["steelblue", "orange"],
        ax=ax
    )

    ax.set_ylabel("")

    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

else:
    st.info("No hay accidentes para representar.")

# Gráfico 4: Distribución por sexo

st.subheader("Distribución de accidentes por sexo")

sexo = pd.Series({
    "Hombres": df_filtrado["Hombre"].sum(),
    "Mujeres": df_filtrado["Mujer"].sum(),
    "Sin información": df_filtrado["Sin informacion"].sum()
})

fig, ax = plt.subplots(figsize=(7, 4))

sexo.plot(
    kind="bar",
    color=["steelblue", "orange", "gray"],
    ax=ax,
    rot=0
)

ax.set_ylabel("Cantidad de accidentes")

fig.tight_layout()
st.pyplot(fig)
plt.close(fig)

# Gráfico 5: Formas de accidentes

st.subheader("Formas de accidentes más frecuentes")

formas = (
    df_filtrado.groupby("Forma del accidente")["Total"]
    .sum()
    .nlargest(8)
    .sort_values()
)

fig, ax = plt.subplots(figsize=(10, 5))

formas.plot(
    kind="barh",
    color="steelblue",
    ax=ax
)

ax.set_xlabel("Cantidad de accidentes")
ax.set_ylabel("")

fig.tight_layout()
st.pyplot(fig)
plt.close(fig)

# Visualización de registros

st.header("Registros de accidentes")

st.dataframe(
    df_filtrado.head(100)
)

# Descarga de datos filtrados

csv = df_filtrado.to_csv(
    index=False
).encode("utf-8-sig")

st.download_button(
    label="Descargar datos filtrados en CSV",
    data=csv,
    file_name=f"accidentes_{anio}.csv",
    mime="text/csv"
)

st.divider()

st.caption(
    "Proyecto académico DataViz Python - Solemne II"
)
