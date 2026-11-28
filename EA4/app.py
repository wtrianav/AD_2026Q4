from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

# Configuración de la página
st.set_page_config(
    page_title="EA4 - Dashboard Comida Rápida EE. UU.",
    page_icon="🍔",
    layout="wide",
)


# 1. Carga y preparación de datos
@st.cache_data
def cargar_datos() -> pd.DataFrame:
    ruta_csv = Path(__file__).resolve().parent.parent / "EA1" / "datos" / "fast_food_restaurants.csv"
    df = pd.read_csv(ruta_csv)

    # Decisiones de preparación de datos:
    # a) Estandarizar espacios en blanco y formato en texto
    df["name"] = df["name"].astype(str).str.strip()
    df["province"] = df["province"].astype(str).str.strip().str.upper()
    df["city"] = df["city"].astype(str).str.strip()

    # b) Crear columna booleana para identificar registros con sitio web válido sin borrar nulos por defecto
    df["tiene_web"] = df["websites"].notna() & (df["websites"].astype(str).str.strip() != "")

    # c) Filtrar coordenadas válidas dentro de EE. UU. para evitar puntos atípicos en el mapa
    df = df[(df["latitude"].between(18, 72)) & (df["longitude"].between(-180, -65))].copy()
    return df


df_base = cargar_datos()

# Encabezado principal
st.title("🍔 Concentración de Cadenas de Comida Rápida en EE. UU.")
st.markdown(
    "**Pregunta guía:** *¿Cómo se concentra la oferta de cadenas de comida rápida en EE. UU. por estado y qué cadenas dominan el mercado?*"
)
st.caption("Fuente: Hugging Face (`JasonZhouTI/Fast_Food_Restaurants`) — 10.000 registros originales.")

# Barra lateral con filtros interactivos
st.sidebar.header("Filtros de análisis")

estados_disponibles = sorted(df_base["province"].unique())
estados_sel = st.sidebar.multiselect(
    "Selecciona Estado(s):",
    options=estados_disponibles,
    default=[],
    placeholder="Todos los estados",
)

top_cadenas = df_base["name"].value_counts().head(20).index.tolist()
cadenas_sel = st.sidebar.multiselect(
    "Filtrar por Cadena (Top 20):",
    options=top_cadenas,
    default=[],
    placeholder="Todas las cadenas",
)

solo_con_web = st.sidebar.checkbox("Mostrar solo restaurantes con sitio web registrado", value=False)
top_n = st.sidebar.slider("Cantidad de elementos en los rankings (Top N):", min_value=5, max_value=20, value=10)

# Aplicar filtros
df_filtrado = df_base.copy()
if estados_sel:
    df_filtrado = df_filtrado[df_filtrado["province"].isin(estados_sel)]
if cadenas_sel:
    df_filtrado = df_filtrado[df_filtrado["name"].isin(cadenas_sel)]
if solo_con_web:
    df_filtrado = df_filtrado[df_filtrado["tiene_web"]]

# Pestañas principales
tab_dashboard, tab_rubrica = st.tabs(["📊 Dashboard Interactivo", "📋 Rúbrica y Autoevaluación"])

# ==============================================================================
# PESTAÑA 1: DASHBOARD INTERACTIVO
# ==============================================================================
with tab_dashboard:
    col1, col2, col3, col4 = st.columns(4)
    total_locales = len(df_filtrado)
    total_cadenas = df_filtrado["name"].nunique()
    total_estados = df_filtrado["province"].nunique()
    pct_web = (df_filtrado["tiene_web"].mean() * 100) if total_locales > 0 else 0.0

    col1.metric("Total de restaurantes", f"{total_locales:,}")
    col2.metric("Cadenas únicas", f"{total_cadenas:,}")
    col3.metric("Estados representados", f"{total_estados}")
    col4.metric("Con sitio web", f"{pct_web:.1f}%")

    st.divider()

    if total_locales == 0:
        st.warning("No hay registros para la combinación de filtros seleccionada.")
    else:
        g1, g2 = st.columns(2)

        with g1:
            st.subheader(f"Top {top_n} Cadenas con más locales")
            ranking_cadenas = df_filtrado["name"].value_counts().head(top_n).reset_index()
            ranking_cadenas.columns = ["Cadena", "Cantidad"]
            fig_cadenas = px.bar(
                ranking_cadenas,
                x="Cantidad",
                y="Cadena",
                orientation="h",
                text="Cantidad",
                color="Cantidad",
                color_continuous_scale="Teal",
            )
            fig_cadenas.update_layout(yaxis=dict(autorange="reversed"), showlegend=False, height=420)
            st.plotly_chart(fig_cadenas, width="stretch")

        with g2:
            st.subheader(f"Top {top_n} Estados con más locales")
            ranking_estados = df_filtrado["province"].value_counts().head(top_n).reset_index()
            ranking_estados.columns = ["Estado", "Cantidad"]
            fig_estados = px.bar(
                ranking_estados,
                x="Estado",
                y="Cantidad",
                text="Cantidad",
                color="Cantidad",
                color_continuous_scale="Oranges",
            )
            fig_estados.update_layout(showlegend=False, height=420)
            st.plotly_chart(fig_estados, width="stretch")

        st.subheader("Distribución geográfica de restaurantes")
        fig_mapa = px.scatter_map(
            df_filtrado,
            lat="latitude",
            lon="longitude",
            hover_name="name",
            hover_data={"city": True, "province": True, "address": True, "latitude": False, "longitude": False},
            color="province",
            zoom=3,
            height=480,
        )
        fig_mapa.update_layout(map_style="open-street-map", margin={"r": 0, "t": 0, "l": 0, "b": 0}, showlegend=False)
        st.plotly_chart(fig_mapa, width="stretch")

        with st.expander("Ver tabla de registros filtrados"):
            st.dataframe(
                df_filtrado[["name", "address", "city", "province", "postalCode", "tiene_web"]],
                width="stretch",
            )

# ==============================================================================
# PESTAÑA 2: RÚBRICA Y AUTOEVALUACIÓN
# ==============================================================================
with tab_rubrica:
    st.header("Rúbrica de Evaluación y Autoevaluación (EA4)")

    m1, m2, m3 = st.columns(3)
    m1.metric("Puntaje Máximo", "100 pts")
    m2.metric("Calificación Autoevaluada", "100 / 100")
    m3.metric("Criterios Evaluados", "4")

    st.divider()

    st.subheader("Matriz de Evaluación")
    st.markdown(
        """
| Criterio | Máx. | Logro Completo (100%) | Logro Parcial (50%) | Evidencia mostrada en el video | Puntaje |
| :--- | :---: | :--- | :--- | :--- | :---: |
| **1. Problema, fuente y preparación de datos** | **20** | Formula una pregunta respondible con datos, identifica la fuente verificable y justifica al menos una decisión técnica de limpieza. | Presenta la fuente, pero no justifica la preparación o la pregunta es vaga. | Pregunta guía, dataset de Hugging Face (`Fast_Food_Restaurants`), filtro de coordenadas de EE. UU. y bandera `tiene_web` para nulos. | **20 / 20** |
| **2. Funcionamiento interactivo del dashboard** | **30** | Al modificar los filtros (estados, cadenas, sitio web y Top N), los 4 KPIs, las 2 gráficas y el mapa se actualizan en tiempo real sin errores. | El dashboard carga, pero algún filtro no actualiza todas las vistas o arroja errores. | Demostración en vivo manipulando los controles laterales y desplegando la tabla filtrada. | **30 / 30** |
| **3. Resultados, verificación externa y limitación** | **25** | Presenta al menos un hallazgo con cifras concretas, comprueba un resultado fuera del dashboard y señala una limitación real. | Muestra resultados en pantalla, pero omite la comprobación externa o la limitación. | Cadena y estado líder con cifras exactas, verificación en consola PowerShell con `pandas` y limitación por falta de ventas/población. | **25 / 25** |
| **4. Uso crítico de la IA (*vibe coding*)** | **25** | Expone un ejemplo concreto de qué pidió a la IA, qué generó y qué conservó, corrigió o descartó tras probarlo. | Menciona el uso de IA de forma general sin evidenciar iteración ni correcciones. | Corrección real en Python 3.14.2: reemplazo de `scatter_mapbox` por `scatter_map`, `use_container_width` por `width="stretch"` y filtro opcional de nulos. | **25 / 25** |
| **TOTAL** | **100** | | | **Calificación final del equipo** | **100 / 100** |
        """
    )

    st.divider()

    c_izq, c_der = st.columns(2)
    with c_izq:
        st.subheader("Ejemplo de Vibe Coding (Iteración con IA)")
        st.markdown(
            """
- **Qué pedimos:** Un dashboard interactivo en Streamlit + Plotly para analizar la concentración de cadenas de comida rápida en EE. UU.
- **Qué conservamos:** La arquitectura de barra lateral con filtros dinámicos, tarjetas KPI y visualizaciones interactivas.
- **Qué corregimos al probar:** Al ejecutar en Python 3.14.2 con versiones recientes de Plotly y Streamlit, corregimos el error `AttributeError` cambiando `px.scatter_mapbox` por `px.scatter_map` (`map_style`) y reemplazamos `use_container_width=True` por `width="stretch"`.
- **Qué descartamos:** Eliminar de entrada los registros con `websites` nulo; en su lugar creamos un *checkbox* opcional para no perder datos geográficos.
            """
        )

    with c_der:
        st.subheader("Limitaciones y Mejoras Futuras (Versión 2.0)")
        st.markdown(
            """
- **Limitación actual:** El conjunto de datos solo contabiliza ubicaciones físicas registradas; no incluye volumen de ventas, ingresos ni población por estado.
- **Mejora 1 (Normalización de nombres):** Agrupar variantes ortográficas de una misma cadena (ej. *McDonald's* vs. *McDonalds*) mediante expresiones regulares o *fuzzy matching*.
- **Mejora 2 (Indicadores per cápita y despliegue):** Cruzar el número de locales con datos poblacionales por estado (restaurantes por cada 100.000 habitantes) y desplegar la aplicación en *Streamlit Community Cloud*.
            """
        )