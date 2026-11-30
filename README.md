# Sismos significativos en el mundo, 1965–2016: ubicación, profundidad y magnitud

Dashboard interactivo en Streamlit que comunica los resultados del análisis exploratorio de datos (EDA) del catálogo de sismos significativos del Servicio Geológico de Estados Unidos (USGS).

**Dashboard publicado:** [https://sismos-manuela.streamlit.app](https://sismos-manuela.streamlit.app)

## Descripción del proyecto

Este proyecto transforma el análisis exploratorio desarrollado en la Tarea 3 del curso *Programación para el análisis de datos* en un tablero interactivo pensado para personas que toman decisiones y no son especialistas en datos. El tablero permite filtrar los eventos por tipo, profundidad, magnitud y años, y ver cómo cambian las métricas, los gráficos y el mapa.

El dataset es *Significant Earthquakes, 1965-2016*, publicado por el USGS en Kaggle. Contiene 23.412 eventos de magnitud 5,5 o superior, con fecha, ubicación (latitud y longitud), profundidad, magnitud, escala de medición y tipo de evento (sismo natural, explosión nuclear, explosión o estallido de roca).

Elegí este dataset porque combina tres dimensiones que permiten un análisis completo: espacial, temporal y física. Además, el riesgo sísmico es un tema relevante para Colombia, cuya costa pacífica hace parte del Cinturón de Fuego del Pacífico.

## Captura del dashboard

![Dashboard funcionando](captura_dashboard.png)

## Hallazgos principales

- Los sismos se concentran en los bordes de las placas tectónicas, sobre todo en el Cinturón de Fuego del Pacífico.
- La mitad de los sismos ocurre a 33 km de profundidad o menos; los sismos profundos (300-700 km) se ubican en zonas de subducción.
- La magnitud no depende de la profundidad: la fuerza promedio es casi igual en sismos superficiales, intermedios y profundos.
- Los grandes sismos son escasos: solo 40 superaron la magnitud 8 entre 1965 y 2016.
- El número de registros por año aumenta, en parte por la mejora de la red de monitoreo; no implica necesariamente más actividad sísmica.

## Estructura del repositorio

```
├── app.py                  # Código del dashboard
├── database.csv            # Dataset (USGS, 2,4 MB)
├── requirements.txt        # Librerías necesarias
├── captura_dashboard.png   # Captura del dashboard publicado
└── README.md
```

## Instalación y ejecución local

1. Instala Python 3.10 o superior.
2. Clona el repositorio:
   ```bash
   git clone https://github.com/Manuela15Arias/sismos-dashboard.git
   cd sismos-dashboard
   ```
3. (Opcional) Crea y activa un entorno virtual:
   ```bash
   python -m venv venv
   venv\Scripts\activate        # Windows
   source venv/bin/activate     # macOS / Linux
   ```
4. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
5. Ejecuta el dashboard:
   ```bash
   streamlit run app.py
   ```
6. Abre en el navegador la dirección que aparece en la terminal (normalmente http://localhost:8501).

## Fuente de datos

U.S. Geological Survey. (s. f.). *Significant earthquakes, 1965-2016* [Conjunto de datos]. Kaggle. https://www.kaggle.com/datasets/usgs/earthquake-database

## Autora

**Manuela Arias Tamayo**
Curso: Programación para el análisis de datos (203008069)
Especialización en Ciencia de Datos y Analítica, Universidad Nacional Abierta y a Distancia (UNAD)
Noviembre de 2026
