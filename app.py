"""
Dashboard: Sismos significativos en el mundo, 1965-2016
Tarea 4 - Programación para el análisis de datos (203008069), UNAD
Autora: Manuela Arias Tamayo

Extensión comunicativa del EDA de la Tarea 3 sobre el catálogo
"Significant Earthquakes, 1965-2016" del USGS (Kaggle).
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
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


# ---------------------------------------------------------------------------
# Carga y preparación de los datos (se guarda en caché para no repetirla)
# ---------------------------------------------------------------------------
@st.cache_data
def cargar_datos(ruta: str = "database.csv") -> pd.DataFrame:
    df = pd.read_csv(ruta)

    # La columna Date mezcla dos formatos: mm/dd/aaaa (casi todas) e ISO (3 filas)
    fechas = pd.to_datetime(df["Date"], format="%m/%d/%Y", errors="coerce")
    faltan = fechas.isna()
    fechas[faltan] = pd.to_datetime(df.loc[faltan, "Date"], utc=True).dt.tz_localize(None)
    df["Fecha"] = fechas
    df["Año"] = df["Fecha"].dt.year

    # Misma categorización de la Tarea 3, Parte 2 (USGS y escala de magnitud)
    df["Categoria_profundidad"] = pd.cut(
        df["Depth"],
        bins=[-2, 70, 300, 700],
        labels=list(PALETA_PROFUNDIDAD.keys()),
    )
    df["Categoria_magnitud"] = pd.cut(
        df["Magnitude"],
        bins=[5.49, 5.99, 6.99, 7.99, 10],
        labels=["Moderado (5,5-5,9)", "Fuerte (6,0-6,9)", "Mayor (7,0-7,9)", "Gran sismo (8,0 o más)"],
    )
    df["Tipo de evento"] = df["Type"].map(TIPOS_EVENTO)
    return df


df = cargar_datos()


def fmt(valor: float, decimales: int = 1) -> str:
    """Formatea números al estilo colombiano: punto para miles y coma para decimales."""
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")

# ---------------------------------------------------------------------------
# Sidebar: filtros que alimentan todas las secciones
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Filtros")
    st.caption("Todo el tablero se actualiza con lo que elijas aquí.")

    # Filtro categórico 1: tipo de evento (multiselect)
    tipos = st.multiselect(
        "Tipo de evento",
        options=list(TIPOS_EVENTO.values()),
        default=["Sismo natural"],
        help="El catálogo incluye algunas explosiones; por defecto se muestran solo sismos naturales.",
    )

    # Filtro categórico 2: profundidad del foco (selectbox)
    profundidad_sel = st.selectbox(
        "Profundidad del foco",
        options=["Todas"] + list(PALETA_PROFUNDIDAD.keys()),
        help="Superficial: hasta 70 km bajo tierra. Profundo: más de 300 km.",
    )

    # Filtro numérico 1: magnitud (slider de rango)
    mag_min, mag_max = st.slider(
        "Magnitud",
        min_value=5.5,
        max_value=9.1,
        value=(5.5, 9.1),
        step=0.1,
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

# ---------------------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------------------
st.title("¿Dónde y a qué profundidad tiembla con más fuerza?")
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

tab_exp, tab_vis, tab_val, tab_hall = st.tabs(
    ["Exploración de datos", "Visualizaciones", "Validación estadística", "Hallazgos"]
)

# ---------------------------------------------------------------------------
# Sección 1: Exploración de datos
# ---------------------------------------------------------------------------
with tab_exp:
    st.subheader("Exploración de datos")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Eventos registrados", fmt(len(df_f), 0))
    c2.metric("Magnitud media", fmt(df_f["Magnitude"].mean(), 2))
    c3.metric(
        "Desviación estándar de la magnitud",
        fmt(df_f["Magnitude"].std(), 2) if len(df_f) > 1 else "—",
        help="Qué tanto varían las magnitudes alrededor de la media.",
    )
    c4.metric("Profundidad media", f"{fmt(df_f['Depth'].mean())} km")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Profundidad mediana", f"{fmt(df_f['Depth'].median())} km",
              help="La mitad de los eventos ocurre a esta profundidad o menos.")
    c6.metric(
        "Desviación estándar de la profundidad",
        f"{fmt(df_f['Depth'].std())} km" if len(df_f) > 1 else "—",
    )
    c7.metric("Magnitud máxima", fmt(df_f["Magnitude"].max()))
    anio_pico = df_f["Año"].value_counts().idxmax()
    c8.metric("Año con más eventos", f"{anio_pico}")

    columnas_tabla = {
        "Fecha": "Fecha",
        "Tipo de evento": "Tipo",
        "Latitude": "Latitud",
        "Longitude": "Longitud",
        "Depth": "Profundidad (km)",
        "Categoria_profundidad": "Categoría de profundidad",
        "Magnitude": "Magnitud",
        "Categoria_magnitud": "Categoría de magnitud",
        "Magnitude Type": "Escala de magnitud",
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

# ---------------------------------------------------------------------------
# Sección 2: Visualizaciones (gráficos de la Tarea 3, Parte 3, ahora filtrables)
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
        ax.set_title("¿Los sismos profundos son más fuertes?")
        ax.set_xlabel("Profundidad del foco")
        ax.set_ylabel("Magnitud")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Si las tres figuras se parecen, la fuerza del sismo no depende de su profundidad.")

    # Gráfico 3 (Tarea 3, gráfico 1): escalas de magnitud usadas
    col_c, col_d = st.columns(2)
    with col_c:
        conteo_escalas = df_f["Magnitude Type"].value_counts().head(8)
        fig, ax = plt.subplots(figsize=(7, 4))
        sns.barplot(x=conteo_escalas.values, y=conteo_escalas.index, color=COLOR_PRINCIPAL, ax=ax)
        ax.set_title("Escalas usadas para medir la magnitud")
        ax.set_xlabel("Número de eventos")
        ax.set_ylabel("Escala")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
        st.caption("MW y sus variantes (MWC, MWB, MWW) son la escala moderna para sismos grandes.")

    # Gráfico 4 (Tarea 3, gráfico 7): evolución anual
    with col_d:
        por_anio = df_f.groupby("Año").agg(eventos=("ID", "count"), magnitud=("Magnitude", "mean"))
        fig, ax1 = plt.subplots(figsize=(7, 4))
        ax1.plot(por_anio.index, por_anio["eventos"], color=COLOR_PRINCIPAL, label="Eventos por año")
        ax1.set_xlabel("Año")
        ax1.set_ylabel("Eventos por año", color=COLOR_PRINCIPAL)
        ax2 = ax1.twinx()
        ax2.plot(por_anio.index, por_anio["magnitud"], color=COLOR_SECUNDARIO, label="Magnitud promedio")
        ax2.set_ylabel("Magnitud promedio", color=COLOR_SECUNDARIO)
        ax2.grid(False)
        ax1.set_title("Eventos registrados y magnitud promedio por año")
        fig.legend(loc="upper left", bbox_to_anchor=(0.1, 0.88), fontsize=8)
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Los picos coinciden con años de grandes terremotos y sus réplicas, como 2004 y 2011.")

    # Gráfico 5 (Tarea 3, gráfico 8): mapa de epicentros por profundidad
    st.markdown("#### Dónde ocurren los eventos")
    fig, ax = plt.subplots(figsize=(12, 5.5))
    sns.scatterplot(
        data=df_f, x="Longitude", y="Latitude", hue="Categoria_profundidad",
        hue_order=[c for c in PALETA_PROFUNDIDAD if c in df_f["Categoria_profundidad"].unique()],
        palette=PALETA_PROFUNDIDAD, size="Magnitude", sizes=(4, 80), alpha=0.6,
        linewidth=0, ax=ax,
    )
    ax.set_title("Ubicación de los eventos según su profundidad y magnitud")
    ax.set_xlabel("Longitud (oeste - este)")
    ax.set_ylabel("Latitud (sur - norte)")
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.legend(loc="lower left", fontsize=7, framealpha=0.9)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    st.caption(
        "Los puntos dibujan los bordes de las placas tectónicas, como el Cinturón de Fuego del Pacífico. "
        "Los más oscuros (profundos) se concentran en zonas donde una placa se hunde bajo otra."
    )

# ---------------------------------------------------------------------------
# Sección 3: Validación estadística (prueba t de la Tarea 3, Parte 1)
# ---------------------------------------------------------------------------
with tab_val:
    st.subheader("Validación estadística")
    st.markdown(
        "**Pregunta:** ¿los sismos naturales ocurren a una profundidad distinta que las "
        "explosiones nucleares, o la diferencia que vemos podría ser casualidad?"
    )

    # La prueba usa magnitud y años filtrados, pero siempre compara ambos tipos de evento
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
        t_stat, p_valor = stats.ttest_ind(sismos, nucleares, equal_var=False)

        v1, v2, v3 = st.columns(3)
        v1.metric("Profundidad promedio de los sismos", f"{fmt(sismos.mean())} km", help=f"{fmt(len(sismos), 0)} sismos")
        v2.metric("Profundidad promedio de las explosiones", f"{fmt(nucleares.mean())} km", help=f"{len(nucleares)} explosiones")
        v3.metric("Diferencia", f"{fmt(sismos.mean() - nucleares.mean())} km")

        if p_valor < 0.05:
            st.success(
                f"**La diferencia es real, no casualidad.** Los sismos naturales ocurren en promedio "
                f"{sismos.mean() - nucleares.mean():.0f} km más abajo que las explosiones nucleares. "
                "La probabilidad de ver una diferencia así por puro azar es prácticamente cero."
            )
        else:
            st.warning(
                "Con los filtros actuales la diferencia no es lo bastante clara para descartar que sea casualidad."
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
                f"Prueba t de Welch para muestras independientes. t = {t_stat:.2f}, "
                f"valor p = {p_valor:.2e}, nivel de significancia 0,05. "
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

# ---------------------------------------------------------------------------
# Sección 4: Hallazgos (narrativa para audiencia no técnica)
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

    # Visualización de apoyo 1: dónde ocurren (mapa sencillo)
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.scatter(df_f["Longitude"], df_f["Latitude"], s=3, alpha=0.4, color=COLOR_SECUNDARIO)
    ax.set_title("Cada punto es un terremoto: así se dibujan las zonas de mayor riesgo")
    ax.set_xlabel("Del oeste (izquierda) al este (derecha)")
    ax.set_ylabel("Del sur (abajo) al norte (arriba)")
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.markdown("""
### ¿Qué significa?
- El riesgo sísmico está muy localizado: los países del borde del Pacífico, incluida la costa
  occidental de Colombia, enfrentan una amenaza mucho mayor que otras regiones.
- Como la mayoría de los terremotos son superficiales, su efecto en la superficie suele ser más
  fuerte, lo que vuelve más urgente la preparación en esas zonas.
- No se puede usar la profundidad para anticipar qué tan fuerte será un terremoto.
- Comparar décadas exige cuidado: un aumento en los registros no significa automáticamente más
  actividad sísmica.
""")

    # Visualización de apoyo 2: cuántos terremotos fuertes hay de cada tipo
    conteo_cat = df_f["Categoria_magnitud"].value_counts().reindex(
        ["Moderado (5,5-5,9)", "Fuerte (6,0-6,9)", "Mayor (7,0-7,9)", "Gran sismo (8,0 o más)"]
    )
    fig, ax = plt.subplots(figsize=(8, 3.5))
    sns.barplot(x=conteo_cat.values, y=conteo_cat.index, color=COLOR_PRINCIPAL, ax=ax)
    ax.set_title("Los terremotos muy fuertes son pocos, pero son los más destructivos")
    ax.set_xlabel("Número de terremotos")
    ax.set_ylabel("Nivel de fuerza")
    for i, v in enumerate(conteo_cat.fillna(0).values):
        ax.text(v, i, " " + fmt(v, 0), va="center", fontsize=9)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.markdown("""
### ¿Qué se recomendaría?
1. **Priorizar la preparación en las zonas del mapa** con mayor concentración de eventos, como el
   borde del Pacífico, en normas de construcción, simulacros y planes de emergencia.
2. **No subestimar los eventos de magnitud 6 a 7:** son casi uno de cada tres y ocurren con
   frecuencia en las mismas zonas.
3. **Usar fuentes y periodos comparables** antes de concluir que la actividad sísmica aumenta o
   disminuye, porque el registro cambió con la tecnología.
4. **Complementar este análisis** con datos de población e infraestructura para pasar de "dónde
   tiembla" a "dónde el daño puede ser mayor".
""")

st.divider()
st.caption(
    "Fuente: U.S. Geological Survey, Significant Earthquakes 1965-2016 (Kaggle). "
    "Elaborado por Manuela Arias Tamayo, Especialización en Ciencia de Datos y Analítica, UNAD, 2026."
)
