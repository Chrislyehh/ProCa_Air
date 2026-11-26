# ProCa_Air — Pronóstico de Calidad del Aire

Pronóstico abierto de la calidad del aire, partiendo por la concentración de **MP2,5** del día siguiente (D+1) en las estaciones de monitoreo de **Santiago** (Región Metropolitana, Chile).

La idea es que tanto los modelos como los datos y el razonamiento detrás de cada decisión estén a la vista, para que cualquier persona interesada pueda usarlos, revisarlos y mejorarlos. Todo el flujo de trabajo se puede reproducir con este repositorio y fuentes de datos públicas.

## Estado del proyecto

| Etapa | Estado |
|---|---|
| Descarga de datos (SINCA, Open-Meteo, declaraciones de calidad del aire) | ✅ Funcional |
| Unión y limpieza de datos | 🚧 En desarrollo |
| Análisis exploratorio | ⏳ Pendiente |
| Modelos de pronóstico | ⏳ Pendiente |

El detalle de cada etapa, las decisiones tomadas y los criterios de éxito están en el [Plan de trabajo](PLAN_DE_TRABAJO.md).

## Cómo está organizado

```
ProCa_Air/
├── Extractores/              Scripts que descargan los datos desde internet
│   ├── Extraer_Datos_SINCA.py
│   ├── Extraer_Datos_Open_Meteo.py
│   └── Extraer_Declaraciones_Calidad.py
├── Análisis/                 Notebooks: tratamiento, exploración y análisis de datos
│   └── Tratamiento_Datos.ipynb
├── Datos/                    (no se sube al repositorio) Se genera al correr los extractores
├── requirements.txt
└── LICENSE
```

- **`Extractores/`**: son los únicos scripts del proyecto, porque descargar datos es un paso aparte que no necesita repetirse cada vez que se cambia un análisis. Cada script explica al inicio, en su docstring, qué descarga, de dónde y por qué.
- **`Análisis/`**: todo el trabajo con los datos se hace en notebooks de Jupyter, organizados por secciones y con cada paso explicado. Además de contener el código, **funcionan como informe visual**: con leerlos de arriba hacia abajo se entiende qué se hizo, por qué y qué resultó.
- **`Datos/`**: los datos crudos no se redistribuyen. Cada persona los descarga con los extractores, que dejan las carpetas listas.

## Fuentes de datos

| Fuente | Qué aporta | Script | Archivo generado |
|---|---|---|---|
| [SINCA](https://sinca.mma.gob.cl) — Ministerio del Medio Ambiente | Mediciones horarias por estación: MP2,5 (variable a pronosticar), MP10, NO, NO2, NOx, O3, CO, SO2, temperatura, humedad y viento | `Extraer_Datos_SINCA.py` | `Datos/Datos_SINCA/<Estacion>.csv` |
| [Open-Meteo](https://open-meteo.com) — Previous Runs API | Pronóstico meteorológico horario a D+1 en las coordenadas de cada estación | `Extraer_Datos_Open_Meteo.py` | `Datos/Open_Meteo/Previous_Runs/<Estacion>.csv` |
| [Declaraciones de calidad del aire de la RM](https://airerm.mma.gob.cl/calidad-del-aire/) — Gestión de Episodios Críticos | Condición declarada (Bueno, Regular, Alerta, Preemergencia, Emergencia) y potencial meteorológico de contaminación (PMCA) para el día siguiente | `Extraer_Declaraciones_Calidad.py` | `Datos/declaraciones_calidad_aire_rm.csv` |

Se incluyen las 10 estaciones de la RM que miden MP2,5 y que tienen datos desde enero de 2024: Cerrillos II, Cerro Navia, El Bosque, La Florida, Las Condes, Parque O'Higgins, Pudahuel, Puente Alto, Quilicura y Talagante.

**Licencias y citación.** Los datos de Open-Meteo se publican bajo licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): hay que citar a Open-Meteo, y su API gratuita es solo para uso no comercial. Los datos del SINCA y las declaraciones de calidad del aire son información pública del Ministerio del Medio Ambiente de Chile.

## Puesta en marcha

### 1. Requisitos

- Python 3.11 o superior (el proyecto se desarrolla con Python 3.14).
- Git.
- Unos 650 MB libres para los datos: aproximadamente 155 MB del SINCA, 20 MB de Open-Meteo y 470 MB de PDF de las declaraciones.

### 2. Clonar e instalar

```bash
git clone https://github.com/Chrislyehh/ProCa_Air.git
cd ProCa_Air

python3 -m venv venv
source venv/bin/activate          # En Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Descargar los datos

Corre los tres extractores desde la carpeta raíz del proyecto, con el entorno virtual activado:

```bash
python Extractores/Extraer_Datos_SINCA.py
python Extractores/Extraer_Datos_Open_Meteo.py
python Extractores/Extraer_Declaraciones_Calidad.py
```

Ten en cuenta lo siguiente:

- **La primera descarga es lenta a propósito.** Los extractores hacen pausas entre llamadas para no saturar los servidores públicos. Por favor, no las elimines.
- **Las descargas siguientes son incrementales.** Al volver a correr un extractor, solo se descarga lo nuevo y se repasan los últimos días: 60 en el SINCA, porque allí los registros pasan de "no validados" a "preliminares" y luego a "validados", y 7 en Open-Meteo.
- **Open-Meteo tiene un límite diario de llamadas.** El script lleva la cuenta en `Datos/Open_Meteo/uso_api.json` y se detiene antes de llegar al límite. Si eso ocurre, vuelve a correrlo otro día y continuará donde quedó.
- **Las declaraciones se guardan como PDF en `Datos/pdfs_gec/`.** Para volver a procesarlas sin conexión, usa `--solo-parsear`.
- Cada extractor tiene más opciones, por ejemplo para descargar una sola estación o forzar una descarga completa. Para verlas, usa `--help`:

  ```bash
  python Extractores/Extraer_Datos_SINCA.py --help
  ```

### 4. Abrir el notebook

```bash
jupyter lab
```

Abre `Análisis/Tratamiento_Datos.ipynb` y ejecútalo completo con **Run → Restart Kernel and Run All Cells**. También puedes abrirlo en VS Code: selecciona el intérprete de `venv/` como kernel.

## Decisiones importantes sobre los datos

Estas decisiones condicionan todo el análisis. Los notebooks y los docstrings de los extractores las explican con más detalle:

- **Período común desde enero de 2024.** Es la fecha desde la que Open-Meteo entrega pronósticos a D+1. Los datos del SINCA se recortan a ese mismo período, para que cada hora tenga mediciones y pronóstico meteorológico.
- **Solo se usa información que estaría disponible al pronosticar.** De Open-Meteo se usa el pronóstico emitido el día anterior (columnas `*_previous_day1`), no reanálisis ni pronósticos de muy corto plazo. Las declaraciones se publican cerca de las 20:00 del día anterior, así que no pueden usarse como dato en las horas previas de ese mismo día.
- **Horarios.** El SINCA registra en hora estándar de Chile (UTC-4) todo el año, sin horario de verano. Open-Meteo viene en UTC, así que se desplaza 4 horas antes de unir ambas fuentes.
- **Las declaraciones solo existen en temporada de episodios críticos** (aprox. mayo a agosto). Fuera de esos meses sus columnas quedan vacías.
- **Solo registros validados.** Para los contaminantes se usan únicamente los registros validados del SINCA. Los valores físicamente imposibles se anulan uno a uno, sin eliminar la fila completa.

En las tablas unidas, el prefijo de cada columna indica su origen: `om_` para Open-Meteo, `gec_` para las declaraciones y sin prefijo para el SINCA.

## Cómo contribuir

Cualquier aporte es bienvenido: corregir errores, proponer variables, mejorar la limpieza, agregar análisis o, más adelante, mejorar los modelos. Para que el proyecto siga siendo fácil de entender y de retomar por cualquiera:

1. **El análisis va en notebooks, no en scripts.** Todo lo relacionado con tratamiento, exploración y análisis de datos va en `Análisis/`, como notebook.
2. **Cada paso se explica.** Separa el notebook en secciones numeradas. Antes de cada celda de código, agrega una celda de texto (markdown) que explique qué se hace y por qué: umbrales, supuestos, advertencias. Deja los comentarios `#` solo para detalles de una línea.
3. **Cada paso muestra su resultado** con un resumen, una tabla o un gráfico, para que el notebook se pueda leer como informe.
4. **Código simple y legible.** Usa pandas y matplotlib de forma directa, con nombres en español. Evita abstracciones innecesarias y no agregues dependencias si no hacen falta. Si agregas una, inclúyela en `requirements.txt`.
5. **Reproducible.** Antes de hacer commit, ejecuta el notebook completo con *Restart Kernel and Run All Cells*. Las salidas se suben al repositorio porque son parte del informe, y deben corresponder al código actual.
6. **No subas datos.** La carpeta `Datos/` está excluida en `.gitignore`. Si un cambio requiere datos nuevos, agrega o modifica un extractor en `Extractores/`.
7. **Código, comentarios y mensajes de commit en español.**

Para proponer cambios, abre un *issue* que describa la idea o el problema, o envía un *pull request* que explique qué cambia y por qué.

## Licencia

El código se distribuye bajo licencia [MIT](LICENSE). Los datos descargados mantienen las licencias de sus fuentes originales (ver [Fuentes de datos](#fuentes-de-datos)).
