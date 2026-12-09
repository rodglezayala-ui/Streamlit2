%%writefile app.py
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

# Configuración de página de Streamlit
st.set_page_config(
    page_title="Siniestralidad Vial Mérida (2021-2025)",
    page_icon="📊",
    layout="wide"
)

# Estilo CSS personalizado
st.markdown("""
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
        text-align: center;
        color: #4B5563;
        margin-bottom: 30px;
    }
    .report-section {
        background-color: #F3F4F6;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #1E3A8A;
        margin-bottom: 25px;
    }
    .conclusion-title {
        color: #1E3A8A;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">Siniestralidad Vial en Mérida, Yucatán</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Análisis Ejecutivo de Evolución, Temporalidad, Tipologías y Gravedad (Periodo 2021-2025)</div>', unsafe_allow_html=True)

# Cargar Datos
@st.cache_data
def cargar_datos():
    df = pd.read_csv('/content/drive/MyDrive/Datos_Mérida_Final_Auditado_2021-2025.csv')
    df['DIA_LIMPIO'] = df['DIASEMANA'].astype(str).str.strip().str.capitalize()
    df['DIA_LIMPIO'] = df['DIA_LIMPIO'].replace({'Miercoles': 'Miércoles', 'Sabado': 'Sábado'})
    df['ID_HORA'] = pd.to_numeric(df['ID_HORA'], errors='coerce')
    df = df[df['ID_HORA'].between(0, 23)]
    dias_ordenados = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
    df['DIA_LIMPIO'] = pd.Categorical(df['DIA_LIMPIO'], categories=dias_ordenados, ordered=True)
    df['CLASACC'] = df['CLASACC'].astype(str).str.strip().str.capitalize()
    df['TIPACCID'] = df['TIPACCID'].astype(str).str.strip()
    return df

try:
    df = cargar_datos()
except Exception as e:
    st.error(f"No se pudo cargar el dataset. Asegúrate de que la ruta esté disponible: {e}")
    st.stop()

# Barra lateral para filtros generales
st.sidebar.header("⚙️ Filtros de Análisis")
anio_seleccionado = st.sidebar.multiselect(
    "Selecciona los Años:",
    options=sorted(df['ANIO'].unique()),
    default=sorted(df['ANIO'].unique())
)

# Filtrar DataFrame
df_filtrado = df[df['ANIO'].isin(anio_seleccionado)]

# -------------------------------------------------------------------------
# GRÁFICA 1: Evolución Histórica de Siniestralidad vs. Mortalidad
# -------------------------------------------------------------------------
st.header("1. Evolución de Siniestralidad vs. Mortalidad")
col1, col2 = st.columns([2, 1])

with col1:
    resumen_anual = df_filtrado.groupby('ANIO').size().reset_index(name='Total Accidentes')
    tabla_victimas = df_filtrado.groupby('ANIO')[['TOTAL_LESIONADOS', 'TOTAL_FALLECIDOS']].sum().reset_index()
    resumen_combined = pd.merge(resumen_anual, tabla_victimas, on='ANIO')

    fig1 = go.Figure()
    fig1.add_trace(go.Bar(
        x=resumen_combined['ANIO'],
        y=resumen_combined['Total Accidentes'],
        name='Total de Accidentes',
        marker_color='#1f77b4',
        yaxis='y1'
    ))
    fig1.add_trace(go.Scatter(
        x=resumen_combined['ANIO'],
        y=resumen_combined['TOTAL_FALLECIDOS'],
        name='Total de Fallecidos',
        marker=dict(color='red', size=10, symbol='square'),
        line=dict(color='red', width=3),
        yaxis='y2'
    ))
    fig1.update_layout(
        title_text="Relación entre Volumen de Siniestros y Decesos",
        yaxis=dict(title="Número de Accidentes", titlefont=dict(color="#1f77b4"), tickfont=dict(color="#1f77b4")),
        yaxis2=dict(title="Personas Fallecidas", titlefont=dict(color="red"), tickfont=dict(color="red"), overlaying='y', side='right', showgrid=False),
        legend=dict(x=0.01, y=0.99, bgcolor='rgba(255,255,255,0.7)'),
        hovermode="x unified",
        height=450
    )
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.markdown("""
    <div class="report-section">
        <h4 class="conclusion-title">🔍 Análisis Estratégico</h4>
        <p><b>Importancia:</b> Permite contrastar si el incremento de la movilidad urbana y los choques menores se traducen directamente en un problema de mortalidad extrema.</p>
        <p><b>Qué muestra:</b> El volumen total de siniestros (barras azules) contra la cifra de personas fallecidas registradas (línea roja).</p>
        <p><b>Conclusión clave:</b> Mérida experimentó su pico máximo de accidentes en 2022 (2,675) y se observa un descenso paulatino hacia 2025. No obstante, la letalidad tuvo un repunte crítico en 2025, indicando que, aunque ocurren menos choques, los incidentes que sí ocurren están resultando más severos.</p>
    </div>
    """, unsafe_allow_html=True)

# -------------------------------------------------------------------------
# GRÁFICA 2: Concentración Histórica de Accidentes (Mapa de Calor)
# -------------------------------------------------------------------------
st.header("2. Concentración Histórica por Día y Hora")
col1, col2 = st.columns([2, 1])

with col1:
    matriz_general = df_filtrado.groupby(['DIA_LIMPIO', 'ID_HORA'], observed=False).size().unstack(fill_value=0)
    fig2 = px.imshow(
        matriz_general,
        labels=dict(x="Hora del Día (24h)", y="Día de la Semana", color="Siniestros"),
        x=matriz_general.columns,
        y=matriz_general.index,
        color_continuous_scale="YlOrRd"
    )
    fig2.update_layout(
        title_text="Mapa de Calor Temporal Acumulado",
        height=450
    )
    st.plotly_chart(fig2, use_container_width=True)

with col2:
    st.markdown("""
    <div class="report-section">
        <h4 class="conclusion-title">🔍 Análisis Estratégico</h4>
        <p><b>Importancia:</b> Identifica con precisión las ventanas de tiempo con mayor propensión a incidentes para optimizar los recursos operativos y las patrullas.</p>
        <p><b>Qué muestra:</b> La densidad total de accidentes cruzando cada hora del día con los siete días de la semana.</p>
        <p><b>Conclusión clave:</b> Los fines de semana (viernes por la noche, sábados y domingos de madrugada) concentran la densidad más peligrosa. El horario crítico global se sitúa de manera consistente entre las 20:00 y las 23:00 horas, facilitando el diseño de operativos viales enfocados.</p>
    </div>
    """, unsafe_allow_html=True)

# -------------------------------------------------------------------------
# GRÁFICA 3: Top 10 de Momentos con Mayor Frecuencia de Siniestros
# -------------------------------------------------------------------------
st.header("3. Top 10 Momentos Críticos de Siniestralidad")
col1, col2 = st.columns([2, 1])

with col1:
    top_10_anual = df_filtrado.groupby(['ANIO', 'DIA_LIMPIO', 'ID_HORA'], observed=False).size().reset_index(name='CANTIDAD_ACCIDENTES')
    top_10_anual = top_10_anual.sort_values(by='CANTIDAD_ACCIDENTES', ascending=False).head(10).copy()
    top_10_anual['ETIQUETA'] = top_10_anual['ANIO'].astype(str) + ' | ' + top_10_anual['DIA_LIMPIO'].astype(str) + ' - ' + top_10_anual['ID_HORA'].astype(int).astype(str) + ':00 h'

    fig3 = px.bar(
        top_10_anual,
        x='CANTIDAD_ACCIDENTES',
        y='ETIQUETA',
        orientation='h',
        color='CANTIDAD_ACCIDENTES',
        color_continuous_scale='Reds',
        title="Peores Horarios y Días Registrados",
        labels={'CANTIDAD_ACCIDENTES': 'Accidentes', 'ETIQUETA': 'Momento Crítico'}
    )
    fig3.update_layout(height=450, yaxis={'categoryorder':'total ascending'})
    st.plotly_chart(fig3, use_container_width=True)

with col2:
    st.markdown("""
    <div class="report-section">
        <h4 class="conclusion-title">🔍 Análisis Estratégico</h4>
        <p><b>Importancia:</b> Aísla picos estadísticos y momentos específicos de crisis que representan el peor de los escenarios históricos.</p>
        <p><b>Qué muestra:</b> Las diez combinaciones únicas (Año - Día de la Semana - Hora) con el mayor número absoluto de colisiones.</p>
        <p><b>Conclusión clave:</b> Los picos extremos de siniestros pertenecen a los fines de semana de los años 2022 y 2023. Eventos singulares como el domingo a las 7:00 h y el sábado por la noche demuestran la influencia del tránsito recreativo en condiciones vulnerables.</p>
    </div>
    """, unsafe_allow_html=True)

# -------------------------------------------------------------------------
# GRÁFICA 4: Tendencia Anual de los Principales Tipos de Accidentes
# -------------------------------------------------------------------------
st.header("4. Evolución de Tipologías de Accidentes")
col1, col2 = st.columns([2, 1])

with col1:
    tipos_frecuentes_top5 = df_filtrado['TIPACCID'].value_counts().head(5).index.tolist()
    df_top_anual = df_filtrado[df_filtrado['TIPACCID'].isin(tipos_frecuentes_top5)]
    tendencia_anual = df_top_anual.groupby(['ANIO', 'TIPACCID']).size().reset_index(name='Cantidad')

    fig4 = px.line(
        tendencia_anual,
        x='ANIO',
        y='Cantidad',
        color='TIPACCID',
        markers=True,
        title="Evolución en el Tiempo de Siniestros Principales",
        color_discrete_sequence=px.colors.qualitative.Set1
    )
    fig4.update_layout(height=450, xaxis=dict(tickmode='array', tickvals=sorted(df_filtrado['ANIO'].unique())))
    st.plotly_chart(fig4, use_container_width=True)

with col2:
    st.markdown("""
    <div class="report-section">
        <h4 class="conclusion-title">🔍 Análisis Estratégico</h4>
        <p><b>Importancia:</b> Identifica la tipología vial dominante para enfocar las estrategias de obra pública, semaforización y regulaciones de velocidad.</p>
        <p><b>Qué muestra:</b> El comportamiento temporal año con año de los 5 tipos de siniestros más repetitivos.</p>
        <p><b>Conclusión clave:</b> Las colisiones con vehículo automotor y objetos fijos dominan ampliamente el histórico. Cabe resaltar la escalada constante de incidentes que involucran motociclistas, lo cual urge la implementación de carriles específicos y regulaciones más estrictas de equipamiento.</p>
    </div>
    """, unsafe_allow_html=True)

# -------------------------------------------------------------------------
# GRÁFICA 5: Severidad Acumulada de los Accidentes (Gravedad)
# -------------------------------------------------------------------------
st.header("5. Severidad de los Accidentes Registrados")
col1, col2 = st.columns([2, 1])

with col1:
    dist_gravedad = df_filtrado['CLASACC'].value_counts().reset_index()
    dist_gravedad.columns = ['Gravedad', 'Cantidad']

    fig5 = px.pie(
        dist_gravedad,
        values='Cantidad',
        names='Gravedad',
        color_discrete_sequence=px.colors.qualitative.Pastel,
        title="Clasificación Acumulada de Gravedad"
    )
    fig5.update_traces(textposition='inside', textinfo='percent+label')
    fig5.update_layout(height=450)
    st.plotly_chart(fig5, use_container_width=True)

with col2:
    st.markdown("""
    <div class="report-section">
        <h4 class="conclusion-title">🔍 Análisis Estratégico</h4>
        <p><b>Importancia:</b> Ayuda a cuantificar el impacto humano y social. Permite dimensionar la gravedad real más allá de los daños de infraestructura.</p>
        <p><b>Qué muestra:</b> El porcentaje acumulado de accidentes clasificados en: Sólo daños materiales, No fatales (con lesionados) y Fatales (con muertes en el sitio).</p>
        <p><b>Conclusión clave:</b> La mayoría de los accidentes registrados entran en la categoría de 'No fatal' (56.9%), lo que significa que generan heridos físicos que demandan atención médica e incapacidades. Solo el 43.1% son de carácter únicamente material, subrayando que la siniestralidad en Mérida es mayoritariamente dañina para la integridad física.</p>
    </div>
    """, unsafe_allow_html=True)
