"""
Dashboard: Sismos significativos en el mundo, 1965-2016
Tarea 4 - Programación para el análisis de datos (203008069), UNAD
Autora: Manuela Arias Tamayo

Extensión comunicativa del EDA de la Tarea 3 sobre el catálogo
"Significant Earthquakes, 1965-2016" del USGS (Kaggle).

Versión 2: incorpora los cambios aceptados en la revisión con IA (ejercicio T4-B)
y el texto corregido del ejercicio T4-C.
"""

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import seaborn as sns
import streamlit as st
from scipy import stats

# ---------------------------------------------------------------------------
# Configuración general de la página
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Sismos significativos 1965-2016",
    page_icon="🌋",
    layout="wide",
)

# Paleta usada en todos los gráficos (océano, corteza y magma)
COLOR_PRINCIPAL = "#1F5F7A"
COLOR_SECUNDARIO = "#C77B30"
PALETA_PROFUNDIDAD = {
    "Superficial (0-70 km)": "#E3A857",
    "Intermedio (70-300 km)": "#C2562F",
    "Profundo (300-700 km)": "#5B2333",
}
sns.set_theme(style="whitegrid", font_scale=0.95)

# Nombres en español para mostrar en la tabla y en los filtros
TIPOS_EVENTO = {
    "Earthquake": "Sismo natural",
    "Nuclear Explosion": "Explosión nuclear",
    "Explosion": "Explosión",
    "Rock Burst": "Estallido de roca",
}
ESCALAS = {
    "MW": "Energía total liberada", "MWC": "Energía total liberada", "MWB": "Energía total liberada",
    "MWW": "Energía total liberada", "MWR": "Energía total liberada",
    "MB": "Ondas internas del sismo", "MS": "Ondas en la superficie",
    "ML": "Medición local (cerca del sismo)", "MD": "Duración del registro",
}
CATEGORIAS_MAGNITUD = ["Moderado (5,5-5,9)", "Fuerte (6,0-6,9)", "Mayor (7,0-7,9)", "Gran sismo (8,0 o más)"]


# ---------------------------------------------------------------------------
# Carga y preparación de los datos (se guarda en caché para no repetirla)
# ---------------------------------------------------------------------------
@st.cache_data
def cargar_datos(ruta: str = "database.csv") -> pd.DataFrame:
    df = pd.read_csv(ruta)

    # La columna Date mezcla dos formatos: mm/dd/aaaa (casi todas) e ISO (3 filas).
    # Se convierten por separado para no perder ningún registro.
    fechas = pd.to_datetime(df["Date"], format="%m/%d/%Y", errors="coerce")
    faltan = fechas.isna()
    fechas[faltan] = pd.to_datetime(df.loc[faltan, "Date"], utc=True).dt.tz_localize(None)
    df["Fecha"] = fechas
    df["Año"] = df["Fecha"].dt.year

    # Misma categorización de la Tarea 3, Parte 2 (USGS y escala de magnitud).
    # El límite inferior es -2 para incluir las 3 profundidades negativas (focos casi en superficie).
    df["Categoria_profundidad"] = pd.cut(
        df["Depth"], bins=[-2, 70, 300, 700], labels=list(PALETA_PROFUNDIDAD.keys())
    )
    df["Categoria_magnitud"] = pd.cut(
        df["Magnitude"], bins=[5.49, 5.99, 6.99, 7.99, 10], labels=CATEGORIAS_MAGNITUD
    )
    df["Tipo de evento"] = df["Type"].map(TIPOS_EVENTO)
    # Nombres comprensibles para las siglas de las escalas de magnitud
    df["Escala"] = df["Magnitude Type"].map(ESCALAS).fillna("Otros métodos")
    return df


def fmt(valor: float, decimales: int = 1) -> str:
    """Formatea números al estilo colombiano: punto para miles y coma para decimales."""
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def mapa_epicentros(datos: pd.DataFrame, titulo: str, altura: int = 520):
    """Mapa geográfico interactivo de epicentros, coloreado por profundidad."""
    fig = px.scatter_geo(
        datos,
        lat="Latitude",
        lon="Longitude",
        color="Categoria_profundidad",
        color_discrete_map=PALETA_PROFUNDIDAD,
        category_orders={"Categoria_profundidad": list(PALETA_PROFUNDIDAD.keys())},
        size="Magnitude",
        size_max=9,
        opacity=0.6,
        hover_data={"Fecha": "|%d/%m/%Y", "Magnitude": ":.1f", "Depth": ":.0f",
                    "Latitude": False, "Longitude": False, "Categoria_profundidad": False},
        labels={"Categoria_profundidad": "Profundidad", "Magnitude": "Magnitud",
                "Depth": "Profundidad (km)"},
        projection="natural earth",
        title=titulo,
    )
    fig.update_geos(showcountries=True, countrycolor="#B9C2C0", showland=True,
                    landcolor="#F1EFE9", showocean=True, oceancolor="#DCE8EE")
    fig.update_layout(height=altura, margin=dict(l=0, r=0, t=50, b=0),
                      legend=dict(orientation="h", y=-0.05))
    st.plotly_chart(fig, width="stretch")


# Si el archivo no está o tiene otro formato, se muestra un mensaje claro en lugar de un error
try:
    df = cargar_datos()
except FileNotFoundError:
    st.error("No se encontró el archivo database.csv. Debe estar en la misma carpeta que app.py.")
    st.stop()
except (KeyError, ValueError) as error:
    st.error(f"El archivo database.csv no tiene el formato esperado: {error}")
    st.stop()

# ---------------------------------------------------------------------------
# Sidebar: filtros que alimentan todas las secciones
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Filtros")
    st.caption(
        "Los filtros actualizan todo el tablero. La comparación de la pestaña "
        "«¿Es real la diferencia?» usa solo los filtros de magnitud y años."
    )

    # Filtro categórico 1: tipo de evento (multiselect)
    tipos = st.multiselect(
        "Tipo de evento",
        options=list(TIPOS_EVENTO.values()),
        default=["Sismo natural"],
        help="El catálogo incluye algunas explosiones; por defecto se muestran solo sismos naturales.",
    )

    # Filtro categórico 2: profundidad del foco (selectbox)
    profundidad_sel = st.selectbox(
        "Profundidad de origen",
        options=["Todas"] + list(PALETA_PROFUNDIDAD.keys()),
        help="Superficial: hasta 70 km bajo tierra. Profundo: más de 300 km.",
    )

    # Filtro numérico 1: magnitud (slider de rango)
    mag_min, mag_max = st.slider(
        "Magnitud", min_value=5.5, max_value=9.1, value=(5.5, 9.1), step=0.1,
        help="Cada punto de magnitud equivale a unas 32 veces más energía liberada.",
    )

    # Filtro numérico 2: rango de años (slider de rango)
    anio_min, anio_max = st.slider(
        "Años",
        min_value=int(df["Año"].min()),
        max_value=int(df["Año"].max()),
        value=(int(df["Año"].min()), int(df["Año"].max())),
    )

# Aplicación de los filtros
filtro = (
    df["Tipo de evento"].isin(tipos)
    & df["Magnitude"].between(mag_min, mag_max)
    & df["Año"].between(anio_min, anio_max)
)
if profundidad_sel != "Todas":
    filtro &= df["Categoria_profundidad"] == profundidad_sel
df_f = df[filtro]

# Conteo visible junto a los filtros (sugerencia aceptada en T4-B)
st.sidebar.divider()
st.sidebar.metric("Eventos que cumplen los filtros", fmt(len(df_f), 0))

# ---------------------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------------------
st.title("Sismos significativos en el mundo, 1965–2016: ubicación, profundidad y magnitud")
st.markdown(
    "Sismos de magnitud 5,5 o más registrados en el mundo entre 1965 y 2016, según el "
    "Servicio Geológico de Estados Unidos (USGS). Tablero basado en el análisis exploratorio "
    "de la Tarea 3."
)

if df_f.empty:
    st.warning(
        "Ningún evento cumple los filtros elegidos. Amplía el rango de magnitud o de años, "
        "o agrega otro tipo de evento en el panel de la izquierda."
    )
    st.stop()

# Hallazgos va primero: un directivo quiere ver primero qué se encontró (sugerencia adaptada en T4-B)
tab_hall, tab_exp, tab_vis, tab_val = st.tabs(
    ["Hallazgos", "Exploración de datos", "Visualizaciones", "¿Es real la diferencia?"]
)

# ---------------------------------------------------------------------------
# Sección 1: Hallazgos (narrativa para audiencia no técnica)
# ---------------------------------------------------------------------------
with tab_hall:
    st.subheader("Hallazgos")

    st.markdown("""
### ¿Qué analicé?
Revisé el registro de los 23.412 eventos sísmicos fuertes (magnitud 5,5 o más) que ocurrieron en el
mundo entre 1965 y 2016, publicado por el Servicio Geológico de Estados Unidos. Para cada evento se
conoce la fecha, el lugar, la profundidad a la que se originó y su fuerza. Casi todos son terremotos
naturales; menos del 1 % son explosiones, sobre todo pruebas nucleares.

### ¿Qué encontré?
- **Los terremotos se concentran en franjas muy definidas**, sobre todo alrededor del océano Pacífico
  (de Chile a Japón e Indonesia). No ocurren al azar.
- **La mayoría se origina cerca de la superficie:** la mitad ocurre a 33 km de profundidad o menos.
  Unos pocos nacen muy abajo, hasta 700 km, y casi siempre en las mismas zonas.
- **Un terremoto profundo no es más fuerte ni más débil que uno superficial:** la fuerza promedio
  es prácticamente la misma a cualquier profundidad.
- **Los grandes terremotos son escasos pero reales:** solo 40 superaron la magnitud 8 en 52 años,
  entre ellos Sumatra en 2004 y Japón en 2011.
- **Cada año se registran más eventos**, pero esto refleja en buena parte que los instrumentos de
  medición mejoraron, no necesariamente que tiemble más.
""")

    # Visualización de apoyo 1: dónde ocurren
    mapa_epicentros(df_f, "Cada punto es un terremoto: así se dibujan las zonas con más actividad", altura=460)

    st.markdown("""
### ¿Qué significa?
- La actividad sísmica fuerte se concentra alrededor del océano Pacífico, donde está también la
  costa pacífica de Colombia. Estos datos muestran dónde tiembla, no cuánto daño causa: para hablar
  de riesgo hay que sumar cuánta población y qué tipo de construcciones hay en cada zona.
- La mayoría de los terremotos se originan cerca de la superficie. La profundidad es uno de los
  factores que influyen en cómo se sienten, junto con la fuerza, la distancia y el tipo de suelo.
- No se puede usar la profundidad para anticipar qué tan fuerte será un terremoto.
- Comparar décadas exige cuidado: un aumento en los registros no significa automáticamente más
  actividad sísmica.
""")

    # Texto corregido del ejercicio T4-C
    st.info(
        "**Más estaciones de medición no significa terremotos más fuertes.** Cuando un terremoto es "
        "captado por muchas estaciones para calcular su profundidad, casi siempre también es captado "
        "por muchas para calcular su fuerza. Las dos cifras suben juntas porque dependen de lo mismo: "
        "cuántas estaciones había cerca y funcionando en esa zona y en esa época. Eso no dice nada "
        "sobre qué tan fuerte o profundo fue el terremoto. Además, este dato solo existe para 636 "
        "eventos, casi todos posteriores al año 2000. **Recomendación:** al comparar zonas o décadas, "
        "revisar cuántas estaciones registraron los eventos, porque donde hay pocas las mediciones "
        "son menos precisas."
    )

    # Visualización de apoyo 2: cuántos terremotos hay de cada nivel de fuerza
    conteo_cat = df_f["Categoria_magnitud"].value_counts().reindex(CATEGORIAS_MAGNITUD).fillna(0)
    fig, ax = plt.subplots(figsize=(8, 3.5))
    sns.barplot(x=conteo_cat.values, y=conteo_cat.index, color=COLOR_PRINCIPAL, ax=ax)
    ax.set_title("Los terremotos muy fuertes son los menos frecuentes")
    ax.set_xlabel("Número de terremotos")
    ax.set_ylabel("Nivel de fuerza")
    for i, v in enumerate(conteo_cat.values):
        ax.text(v, i, " " + fmt(v, 0), va="center", fontsize=9)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.markdown("""
### ¿Qué se recomendaría?
1. **Usar este mapa como punto de partida** para priorizar estudios de preparación en las zonas con
   más actividad, como el borde del Pacífico, y cruzarlo con datos de población e infraestructura.
2. **No subestimar los eventos de magnitud 6 a 7:** son casi uno de cada tres y ocurren con
   frecuencia en las mismas zonas.
3. **Usar fuentes y periodos comparables** antes de concluir que la actividad sísmica aumenta o
   disminuye, porque el registro cambió con la tecnología.
""")

# ---------------------------------------------------------------------------
# Sección 2: Exploración de datos
# ---------------------------------------------------------------------------
with tab_exp:
    st.subheader("Exploración de datos")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Eventos registrados", fmt(len(df_f), 0))
    c2.metric("Magnitud promedio", fmt(df_f["Magnitude"].mean(), 2),
              help="Fuerza promedio de los eventos seleccionados.")
    c3.metric("Variación típica de la magnitud (±)",
              fmt(df_f["Magnitude"].std(), 2) if len(df_f) > 1 else "—",
              help="Cuánto se alejan normalmente las magnitudes del promedio. "
                   "Un valor pequeño indica que la mayoría tiene una fuerza parecida. "
                   "Técnicamente es la desviación estándar.")
    c4.metric("Profundidad promedio", f"{fmt(df_f['Depth'].mean())} km",
              help="Distancia promedio bajo la superficie a la que se originaron los eventos.")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Profundidad del evento del medio", f"{fmt(df_f['Depth'].median())} km",
              help="La mitad de los eventos ocurre a esta profundidad o menos. "
                   "Técnicamente es la mediana.")
    c6.metric("Variación típica de la profundidad (±)",
              f"{fmt(df_f['Depth'].std())} km" if len(df_f) > 1 else "—",
              help="Cuánto se alejan normalmente las profundidades del promedio. "
                   "Es alta porque hay unos pocos eventos muy profundos. "
                   "Técnicamente es la desviación estándar.")
    c7.metric("Magnitud máxima", fmt(df_f["Magnitude"].max()))
    c8.metric("Año con más eventos", f"{df_f['Año'].value_counts().idxmax()}")

    columnas_tabla = {
        "Fecha": "Fecha",
        "Tipo de evento": "Tipo",
        "Latitude": "Latitud",
        "Longitude": "Longitud",
        "Depth": "Profundidad (km)",
        "Categoria_profundidad": "Categoría de profundidad",
        "Magnitude": "Magnitud",
        "Categoria_magnitud": "Categoría de magnitud",
        "Escala": "Método de medición",
    }
    tabla = (
        df_f[list(columnas_tabla)]
        .rename(columns=columnas_tabla)
        .sort_values("Magnitud", ascending=False)
    )
    st.dataframe(
        tabla,
        width="stretch",
        hide_index=True,
        column_config={"Fecha": st.column_config.DateColumn(format="DD/MM/YYYY")},
    )
    st.caption("La tabla está ordenada de mayor a menor magnitud. Puedes ordenar por cualquier columna.")

    # Descarga de los datos filtrados (sugerencia aceptada en T4-B)
    st.download_button(
        "Descargar los datos filtrados (CSV)",
        data=tabla.to_csv(index=False, encoding="utf-8-sig"),
        file_name="sismos_filtrados.csv",
        mime="text/csv",
    )

# ---------------------------------------------------------------------------
# Sección 3: Visualizaciones (gráficos de la Tarea 3, Parte 3, ahora filtrables)
# ---------------------------------------------------------------------------
with tab_vis:
    st.subheader("Visualizaciones")
    col_a, col_b = st.columns(2)

    # Gráfico 1 (Tarea 3, gráfico 2): boxplots de profundidad y magnitud
    with col_a:
        fig, axes = plt.subplots(1, 2, figsize=(7, 4))
        sns.boxplot(x=df_f["Depth"], ax=axes[0], color=COLOR_SECUNDARIO)
        axes[0].set_title("¿A qué profundidad ocurren?")
        axes[0].set_xlabel("Profundidad bajo tierra (km)")
        sns.boxplot(x=df_f["Magnitude"], ax=axes[1], color=COLOR_PRINCIPAL)
        axes[1].set_title("¿Qué tan fuertes son?")
        axes[1].set_xlabel("Magnitud")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
        st.caption(
            "La caja agrupa a la mitad central de los eventos; los puntos sueltos a la derecha "
            "son los casos extremos: sismos muy profundos o muy fuertes."
        )

    # Gráfico 2 (Tarea 3, gráfico 5): violín de magnitud por profundidad
    with col_b:
        fig, ax = plt.subplots(figsize=(7, 4))
        categorias = [c for c in PALETA_PROFUNDIDAD if (df_f["Categoria_profundidad"] == c).any()]
        sns.violinplot(
            data=df_f, x="Categoria_profundidad", y="Magnitude", order=categorias,
            hue="Categoria_profundidad", hue_order=categorias, palette=PALETA_PROFUNDIDAD,
            inner="quartile", legend=False, ax=ax,
        )
        ax.set_title("Magnitud de los eventos según su profundidad")
        ax.set_xlabel("Profundidad de origen")
        ax.set_ylabel("Magnitud")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
        st.caption(
            "Cada figura muestra cómo se reparten las magnitudes: es más ancha donde hay más eventos. "
            "Las líneas internas marcan el centro y la mitad central. Si las figuras se parecen, la "
            "fuerza no cambia con la profundidad."
        )

    # Gráfico 3 (Tarea 3, gráfico 1): escalas de magnitud usadas; las menos usadas se agrupan
    # Las siglas se agrupan en métodos con nombres comprensibles (sugerencia del tutor)
    conteo_escalas = df_f["Escala"].value_counts()
    fig, ax = plt.subplots(figsize=(7, 3.6))
    sns.barplot(x=conteo_escalas.values, y=conteo_escalas.index, color=COLOR_PRINCIPAL, ax=ax)
    ax.set_title("Métodos usados para medir la fuerza de los sismos")
    ax.set_xlabel("Número de eventos")
    ax.set_ylabel("")
    fig.tight_layout()
    col_c, col_d = st.columns(2)
    with col_c:
        st.pyplot(fig)
        st.caption(
            "Hay varias formas de calcular la magnitud. La más usada hoy para sismos grandes se "
            "basa en la energía total liberada; las demás miden ciertas ondas del sismo y pueden "
            "quedarse cortas en los eventos más fuertes. En el detalle técnico están las siglas."
        )
        with st.expander("Detalle técnico: siglas de las escalas"):
            st.write(
                "Energía total liberada: MW, MWC, MWB, MWW y MWR (magnitud de momento). "
                "Ondas internas: MB. Ondas superficiales: MS. Cercanía al sismo: ML. "
                "Duración del registro: MD. Otras: MH."
            )
    plt.close(fig)

    # Gráfico 4 (Tarea 3, gráfico 7): evolución anual, dividida en dos gráficos (sugerencia aceptada en T4-B)
    por_anio = df_f.groupby("Año").agg(eventos=("ID", "count"), magnitud=("Magnitude", "mean"))
    with col_d:
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 4.6), sharex=True)
        ax1.plot(por_anio.index, por_anio["eventos"], color=COLOR_PRINCIPAL)
        ax1.set_title("Eventos registrados por año")
        ax1.set_ylabel("Eventos")
        ax2.plot(por_anio.index, por_anio["magnitud"], color=COLOR_SECUNDARIO)
        ax2.set_title("Magnitud promedio por año")
        ax2.set_ylabel("Magnitud")
        ax2.set_xlabel("Año")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Los picos de eventos coinciden con años de grandes terremotos y sus réplicas, como 2004 y 2011.")

    # Gráfico 5 (Tarea 3, gráfico 8): mapa geográfico interactivo (sugerencia adaptada en T4-B)
    mapa_epicentros(df_f, "Ubicación de los eventos según su profundidad y magnitud")
    st.caption(
        "Pasa el cursor sobre un punto para ver su fecha, magnitud y profundidad. Los puntos dibujan "
        "los bordes de las placas tectónicas; los más oscuros (profundos) se concentran en zonas "
        "donde una placa se hunde bajo otra."
    )

# ---------------------------------------------------------------------------
# Sección 4: Validación estadística (prueba t de la Tarea 3, Parte 1), con nombre en lenguaje cotidiano
# ---------------------------------------------------------------------------
with tab_val:
    st.subheader("¿Es real la diferencia de profundidad?")
    st.caption("Validación estadística: comprobación de que una diferencia observada no se debe a la casualidad.")
    st.markdown(
        "**Pregunta:** ¿los sismos naturales ocurren a una profundidad distinta que las "
        "explosiones nucleares, o la diferencia que vemos podría deberse al azar?"
    )
    st.caption(
        "Esta comparación usa los filtros de magnitud y años. Siempre incluye los dos tipos de "
        "evento, sin importar lo elegido en el filtro de tipo, y no usa el filtro de profundidad."
    )

    base = df[df["Magnitude"].between(mag_min, mag_max) & df["Año"].between(anio_min, anio_max)]
    sismos = base.loc[base["Type"] == "Earthquake", "Depth"]
    nucleares = base.loc[base["Type"] == "Nuclear Explosion", "Depth"]

    if len(sismos) < 2 or len(nucleares) < 2:
        st.info(
            "Con los filtros de magnitud y años elegidos no hay suficientes explosiones nucleares "
            "para comparar. Amplía el rango (las pruebas nucleares se concentran entre 1965 y 1998)."
        )
    else:
        # Prueba t de Welch: no supone varianzas iguales (los grupos son muy distintos en tamaño)
        resultado = stats.ttest_ind(sismos, nucleares, equal_var=False)
        intervalo = resultado.confidence_interval(confidence_level=0.95)
        diferencia = sismos.mean() - nucleares.mean()

        v1, v2, v3 = st.columns(3)
        v1.metric("Profundidad promedio de los sismos", f"{fmt(sismos.mean())} km",
                  help=f"Calculada con {fmt(len(sismos), 0)} sismos.")
        v2.metric("Profundidad promedio de las explosiones", f"{fmt(nucleares.mean())} km",
                  help=f"Calculada con {fmt(len(nucleares), 0)} explosiones nucleares.")
        v3.metric("Diferencia", f"{fmt(diferencia)} km")
        st.caption(f"Se compararon {fmt(len(sismos), 0)} sismos naturales y {fmt(len(nucleares), 0)} explosiones nucleares.")

        if resultado.pvalue < 0.05:
            st.success(
                f"**Los datos muestran una diferencia clara.** Los sismos naturales se originan en "
                f"promedio unos {fmt(diferencia, 0)} km más abajo que las explosiones nucleares. La "
                "diferencia es tan grande frente a la variación de los datos que es muy poco probable "
                "que se deba solo al azar."
            )
        else:
            st.warning(
                "Con los filtros actuales la diferencia no es lo bastante clara para descartar que se deba al azar."
            )

        st.markdown(
            "**Cómo leer este resultado.** Más que un descubrimiento, es una verificación: las pruebas "
            "nucleares se hacen en la superficie o a poca profundidad, y el catálogo registra el 92,6 % "
            "de ellas con profundidad de 0 km. Los sismos, en cambio, nacen dentro de la Tierra. "
            "Que la prueba lo confirme muestra que los datos son coherentes y que la profundidad "
            "sirve para distinguir un tipo de evento del otro."
        )

        with st.expander("Detalle técnico (para quien lo necesite)"):
            st.write(
                f"Prueba t de Welch para muestras independientes. t = {fmt(resultado.statistic, 2)}, "
                f"valor p {'menor que 0,001' if resultado.pvalue < 0.001 else '= ' + fmt(resultado.pvalue, 3)}, nivel de significancia 0,05. "
                f"Intervalo de confianza del 95 % para la diferencia de medias: "
                f"{fmt(intervalo.low)} a {fmt(intervalo.high)} km. "
                "Se usa la versión de Welch porque los grupos tienen tamaños y dispersiones muy distintos."
            )

        fig, ax = plt.subplots(figsize=(7, 3))
        comparacion = pd.DataFrame({
            "Tipo": ["Sismos naturales", "Explosiones nucleares"],
            "Profundidad": [sismos.mean(), nucleares.mean()],
        })
        sns.barplot(data=comparacion, x="Profundidad", y="Tipo", hue="Tipo",
                    palette=[COLOR_SECUNDARIO, "#7A7A7A"], legend=False, ax=ax)
        ax.set_title("Profundidad promedio según el tipo de evento")
        ax.set_xlabel("Profundidad promedio bajo tierra (km)")
        ax.set_ylabel("")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

st.divider()
st.caption(
    "Fuente: U.S. Geological Survey, Significant Earthquakes 1965-2016 (Kaggle). "
    "Elaborado por Manuela Arias Tamayo, Especialización en Ciencia de Datos y Analítica, UNAD, 2026."
)
