from pathlib import Path
from unicodedata import normalize

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# Configuración de la página
st.set_page_config(
    page_title="Siniestralidad Vial Mérida (2021-2025)",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
    <style>
        .main-title {
            font-size: 38px;
            font-weight: bold;
            color: #1E3A8A;
            text-align: center;
            margin-bottom: 5px;
        }
        .subtitle {
            font-size: 18px;
            color: #4B5563;
            text-align: center;
            margin-bottom: 30px;
        }
    </style>
    <div class="main-title">Siniestralidad vial en Mérida, Yucatán</div>
    <div class="subtitle">
        Evolución, días, horarios, tipos y gravedad de los accidentes registrados
        de 2021 a 2025
    </div>
    """,
    unsafe_allow_html=True,
)

DIAS = [
    "Lunes", "Martes", "Miércoles", "Jueves",
    "Viernes", "Sábado", "Domingo",
]


# Carga del CSV desde la carpeta de la app o desde el escritorio
def buscar_csv():
    nombres = {
        "datos_mérida_final_auditado_2021-2025.csv",
        "datos_merida_final_auditado_2021-2025.csv",
        "datos_merida_2021_2025.csv",
    }

    for archivo in Path(__file__).resolve().parent.iterdir():
        nombre = normalize("NFC", archivo.name).casefold()
        if archivo.is_file() and nombre in nombres:
            return archivo

    return None


@st.cache_data
def cargar_datos(origen):
    df = pd.read_csv(origen, encoding="utf-8-sig")
    df.columns = df.columns.str.strip().str.upper()

    necesarias = {
        "ANIO", "DIASEMANA", "ID_HORA", "TIPACCID",
        "CLASACC", "TOTAL_FALLECIDOS",
    }
    faltantes = necesarias.difference(df.columns)
    if faltantes:
        raise ValueError(
            "Revisa los encabezados del archivo. Faltan estas columnas: "
            + ", ".join(sorted(faltantes))
        )

    df["ANIO"] = pd.to_numeric(df["ANIO"], errors="coerce")
    df = df.loc[df["ANIO"].isin(range(2021, 2026))].copy()
    df["ANIO"] = df["ANIO"].astype(int)

    df["DIA_LIMPIO"] = (
        df["DIASEMANA"]
        .astype("string")
        .str.normalize("NFC")
        .str.strip()
        .str.capitalize()
        .replace({"Miercoles": "Miércoles", "Sabado": "Sábado"})
    )

    df["ID_HORA"] = pd.to_numeric(df["ID_HORA"], errors="coerce")
    df["TOTAL_FALLECIDOS"] = pd.to_numeric(
        df["TOTAL_FALLECIDOS"], errors="coerce"
    )

    for columna in ["TIPACCID", "CLASACC"]:
        df[columna] = (
            df[columna]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
            .fillna("Sin especificar")
        )

    df["CLASACC"] = df["CLASACC"].str.capitalize()
    return df


origen = buscar_csv()

if origen is None:
    st.info("Elige desde tu escritorio el CSV de accidentes de Mérida.")
    origen = st.file_uploader("Selecciona el CSV de accidentes", type=["csv"])
    if origen is None:
        st.stop()

try:
    df = cargar_datos(origen)
except (OSError, ValueError) as error:
    st.error(f"No se pudo cargar el archivo. {error}")
    st.stop()

if df.empty:
    st.warning("No se encontraron registros del periodo 2021–2025 en el CSV.")
    st.stop()


# Filtro general
st.sidebar.header("⚙️ Filtros de análisis")

anios_disponibles = sorted(df["ANIO"].unique().tolist())
anios = st.sidebar.multiselect(
    "Selecciona los años",
    options=anios_disponibles,
    default=anios_disponibles,
)

if not anios:
    st.info("Selecciona al menos un año en la barra lateral.")
    st.stop()

datos = df.loc[df["ANIO"].isin(anios)].copy()
st.sidebar.metric("Accidentes seleccionados", f"{len(datos):,}")

# Los registros sin día u hora válidos sí cuentan en los totales generales.
por_horario = datos.loc[
    datos["DIA_LIMPIO"].isin(DIAS) & datos["ID_HORA"].isin(range(24))
].copy()
por_horario["ID_HORA"] = por_horario["ID_HORA"].astype(int)


# 1. Evolución anual de accidentes y mortalidad
st.header("1. Evolución anual de accidentes y fallecimientos")
grafica, analisis = st.columns([2, 1])

grupos = datos.groupby("ANIO", sort=True)
resumen = grupos.size().rename("Accidentes").to_frame()
resumen["Fallecidos"] = grupos["TOTAL_FALLECIDOS"].sum(min_count=1)
resumen = resumen.reset_index()

with grafica:
    fig1 = go.Figure()
    fig1.add_bar(
        x=resumen["ANIO"],
        y=resumen["Accidentes"],
        name="Accidentes",
        marker_color="#1F77B4",
    )
    fig1.add_scatter(
        x=resumen["ANIO"],
        y=resumen["Fallecidos"],
        name="Personas fallecidas",
        mode="lines+markers",
        line=dict(color="#C53030", width=3),
        marker=dict(size=9, symbol="square"),
        yaxis="y2",
    )
    fig1.update_layout(
        xaxis=dict(title="Año", tickmode="array", tickvals=resumen["ANIO"]),
        yaxis=dict(title="Número de accidentes", rangemode="tozero"),
        yaxis2=dict(
            title="Personas fallecidas",
            overlaying="y",
            side="right",
            showgrid=False,
            rangemode="tozero",
        ),
        legend=dict(orientation="h", y=1.15),
        hovermode="x unified",
        height=450,
    )
    st.plotly_chart(fig1, use_container_width=True)

with analisis:
    st.subheader("Análisis")
    st.write(
        "Las barras muestran cuántos accidentes se registraron cada año. "
        "La línea roja muestra las personas fallecidas y se lee en el eje derecho."
    )
    maximo = resumen["Accidentes"].max()
    anios_pico = resumen.loc[resumen["Accidentes"].eq(maximo), "ANIO"]
    st.metric("Mayor total anual de accidentes", f"{maximo:,}")
    st.write("Año(s) con ese total: " + ", ".join(anios_pico.astype(str)))


# 2. Mapa de calor por día y hora
st.header("2. Concentración de accidentes por día y hora")
grafica, analisis = st.columns([2, 1])

if por_horario.empty:
    st.info("Los años seleccionados no tienen registros con día y hora válidos.")
else:
    conteo_horario = por_horario.groupby(["DIA_LIMPIO", "ID_HORA"]).size()
    matriz = (
        conteo_horario.unstack(fill_value=0)
        .reindex(index=DIAS, columns=range(24), fill_value=0)
    )

    with grafica:
        fig2 = go.Figure(
            go.Heatmap(
                z=matriz.to_numpy(),
                x=[f"{hora:02d}:00" for hora in matriz.columns],
                y=DIAS,
                colorscale="YlOrRd",
                colorbar=dict(title="Accidentes"),
                hovertemplate="%{y}, %{x}<br>Accidentes: %{z}<extra></extra>",
            )
        )
        fig2.update_layout(
            xaxis_title="Hora del día",
            yaxis_title="Día de la semana",
            yaxis=dict(autorange="reversed"),
            height=450,
        )
        st.plotly_chart(fig2, use_container_width=True)

    with analisis:
        st.subheader("Análisis")
        st.write(
            "Cada celda suma los accidentes de un día de la semana y una hora "
            "en todos los años seleccionados. El color más intenso indica "
            "una mayor cantidad de registros."
        )
        pico = conteo_horario.max()
        st.metric("Mayor número en una combinación", f"{pico:,}")
        for dia, hora in conteo_horario[conteo_horario.eq(pico)].index:
            st.write(f"{dia} de {hora:02d}:00 a {hora:02d}:59 h")
        st.caption(f"Registros con día y hora válidos: {len(por_horario):,}.")


# 3. Diez combinaciones de año, día y hora con más accidentes
st.header("3. Top 10 de días y horarios por año")
grafica, analisis = st.columns([2, 1])

if por_horario.empty:
    st.info("Se requieren registros con día y hora válidos para el ranking.")
else:
    top10 = (
        por_horario.groupby(["ANIO", "DIA_LIMPIO", "ID_HORA"])
        .size()
        .reset_index(name="Accidentes")
        .nlargest(10, "Accidentes")
        .copy()
    )
    top10["Horario"] = (
        top10["ANIO"].astype(str)
        + " | " + top10["DIA_LIMPIO"]
        + " | " + top10["ID_HORA"].astype(str).str.zfill(2) + ":00"
    )

    with grafica:
        fig3 = px.bar(
            top10,
            x="Accidentes",
            y="Horario",
            orientation="h",
            color="Accidentes",
            text="Accidentes",
            color_continuous_scale="Reds",
            category_orders={"Horario": top10["Horario"].tolist()},
            labels={"Horario": "Año, día y hora"},
        )
        fig3.update_layout(height=450, coloraxis_showscale=False)
        st.plotly_chart(fig3, use_container_width=True)

    with analisis:
        st.subheader("Análisis")
        st.write(
            "Aquí cada barra corresponde a un solo año. Por ejemplo, "
            "«2022 | Domingo | 07:00» reúne los accidentes registrados "
            "entre las 07:00 y las 07:59 de todos los domingos de 2022."
        )
        primero = top10.iloc[0]
        st.write(
            f"**Primer lugar del ranking:** {primero['Horario']}, "
            f"con **{primero['Accidentes']:,} accidentes**."
        )


# 4. Evolución de los tipos de accidentes más frecuentes
st.header("4. Evolución de los cinco tipos de accidentes más frecuentes")
grafica, analisis = st.columns([2, 1])

tipos = datos.loc[datos["TIPACCID"].ne("Sin especificar")]
frecuencias = tipos["TIPACCID"].value_counts().head(5)

if frecuencias.empty:
    st.info("Los registros seleccionados no especifican el tipo de accidente.")
else:
    indice = pd.MultiIndex.from_product(
        [sorted(anios), frecuencias.index],
        names=["ANIO", "TIPACCID"],
    )
    tendencia = (
        tipos.groupby(["ANIO", "TIPACCID"])
        .size()
        .reindex(indice, fill_value=0)
        .reset_index(name="Accidentes")
    )

    with grafica:
        fig4 = px.line(
            tendencia,
            x="ANIO",
            y="Accidentes",
            color="TIPACCID",
            markers=True,
            labels={"ANIO": "Año", "TIPACCID": "Tipo de accidente"},
            color_discrete_sequence=px.colors.qualitative.Set1,
        )
        fig4.update_xaxes(tickmode="array", tickvals=sorted(anios))
        fig4.update_layout(height=450)
        st.plotly_chart(fig4, use_container_width=True)

    with analisis:
        st.subheader("Análisis")
        st.write(
            "Se eligen los cinco tipos con más registros en el periodo "
            "seleccionado. Cada línea muestra cómo cambió su frecuencia por año."
        )
        st.write(
            f"**Tipo con mayor frecuencia:** {frecuencias.index[0]}, "
            f"con **{frecuencias.iloc[0]:,} accidentes**."
        )


# 5. Gravedad de los accidentes registrados
st.header("5. Gravedad de los accidentes registrados")
grafica, analisis = st.columns([2, 1])

gravedad = (
    datos["CLASACC"]
    .value_counts()
    .rename_axis("Gravedad")
    .reset_index(name="Accidentes")
)

with grafica:
    fig5 = px.pie(
        gravedad,
        names="Gravedad",
        values="Accidentes",
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )
    fig5.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate="%{label}<br>%{value:,} accidentes (%{percent})<extra></extra>",
    )
    fig5.update_layout(height=450)
    st.plotly_chart(fig5, use_container_width=True)

with analisis:
    st.subheader("Análisis")
    st.write(
        "Cada segmento muestra qué porcentaje de los accidentes seleccionados "
        "corresponde a cada clasificación de gravedad registrada en el CSV."
    )
    principal = gravedad.iloc[0]
    porcentaje = 100 * principal["Accidentes"] / len(datos)
    st.write(
        f"**Clasificación más frecuente:** {principal['Gravedad']}. "
        f"Representa **{principal['Accidentes']:,} de {len(datos):,} accidentes "
        f"({porcentaje:.1f}%)**."
    )
