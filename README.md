# ProCa_Air — Pronóstico de Calidad del Aire

Pronóstico abierto de la calidad del aire, partiendo por la concentración de **MP2,5** del día siguiente (D+1) en las estaciones de monitoreo de **Santiago** (Región Metropolitana, Chile).

La idea es que tanto los modelos como los datos y el razonamiento detrás de cada decisión estén a la vista, para que cualquier persona interesada pueda usarlos, revisarlos y mejorarlos. Todo el flujo de trabajo se puede reproducir con este repositorio y fuentes de datos públicas.

## Estado del proyecto

| Etapa | Estado |
|---|---|
| Descarga de datos (SINCA, Open-Meteo, declaraciones de calidad del aire) | ✅ Funcional |
| Definición del pronóstico | ✅ Completa (ver [más abajo](#definición-del-pronóstico)) |
| Tratamiento de datos | ✅ Completa (`Análisis/01_Tratamiento_Datos.ipynb`) |
| Exploración y propuestas de modelos | 🔄 En curso: exploración en `Análisis/02_Exploracion.ipynb`; falta `Experimentos/propuestas.md` |
| Marco de evaluación (reglas fijas para comparar modelos) | ⏳ Pendiente |
| Ciclo de experimentos: preparar datos → entrenar → validar | ⏳ Pendiente |
| Evaluación final con 2026 | ⏳ Pendiente |

Los modelos se buscan con un **ciclo de experimentos**. Cada experimento prepara sus datos, entrena un modelo y lo valida con reglas fijas, y su resultado queda registrado, funcione o no. El detalle de cada etapa, las decisiones tomadas y los criterios de éxito están en el [Plan de trabajo](PLAN_DE_TRABAJO.md).

## Cómo está organizado

```
ProCa_Air/
├── Extractores/              Scripts que descargan los datos desde internet
│   ├── Extraer_Datos_SINCA.py
│   ├── Extraer_Datos_Open_Meteo.py
│   └── Extraer_Declaraciones_Calidad.py
├── Análisis/                 Notebooks numerados: tratamiento, exploración, modelos y evaluación
│   └── 01_Tratamiento_Datos.ipynb
├── proca_air/                Funciones compartidas que los notebooks importan (lectura de datos, etc.)
├── Datos/                    (no se sube al repositorio) Se genera al correr los extractores y los notebooks
├── requirements.txt
└── LICENSE
```

- **`Extractores/`**: son los únicos scripts del proyecto, porque descargar datos es un paso aparte que no necesita repetirse cada vez que se cambia un análisis. Cada script explica al inicio, en su docstring, qué descarga, de dónde y por qué.
- **`Análisis/`**: todo el trabajo con los datos se hace en notebooks de Jupyter, organizados por secciones y con cada paso explicado. Además de contener el código, **funcionan como informe visual**: con leerlos de arriba hacia abajo se entiende qué se hizo, por qué y qué resultó.
- **`proca_air/`**: un módulo pequeño con las funciones que deben calcularse exactamente igual al entrenar un modelo y al pronosticar, por ejemplo la lectura de los datos. Todo lo demás vive en los notebooks.
- **`Datos/`**: los datos crudos no se redistribuyen. Cada persona los descarga con los extractores, que dejan las carpetas listas.

## Fuentes de datos

| Fuente | Qué aporta | Script | Archivo generado |
|---|---|---|---|
| [SINCA](https://sinca.mma.gob.cl) — Ministerio del Medio Ambiente | Mediciones horarias por estación: MP2,5 (variable a pronosticar), MP10, NO, NO2, NOx, O3, CO, SO2, temperatura, humedad y viento | `Extraer_Datos_SINCA.py` | `Datos/Datos_SINCA/<Estacion>.csv` |
| [Open-Meteo](https://open-meteo.com) — Previous Runs API | Pronóstico meteorológico horario a D+1 en las coordenadas de cada estación | `Extraer_Datos_Open_Meteo.py` | `Datos/Open_Meteo/Previous_Runs/<Estacion>.csv` |
| [Declaraciones de calidad del aire de la RM](https://airerm.mma.gob.cl/calidad-del-aire/) — Gestión de Episodios Críticos | Condición declarada (Bueno, Regular, Alerta, Preemergencia, Emergencia) y potencial meteorológico de contaminación (PMCA) para el día siguiente | `Extraer_Declaraciones_Calidad.py` | `Datos/declaraciones_calidad_aire_rm.csv` |

Se incluyen las 14 estaciones de la RM que miden o midieron MP2,5, con toda su historia:

- **10 activas:** Cerrillos II, Cerro Navia, El Bosque, La Florida, Las Condes, Parque O'Higgins, Pudahuel, Puente Alto, Quilicura y Talagante.
- **4 que cerraron o se trasladaron antes de 2024:** Cerrillos I, Cerrillos, Independencia y Quilicura I.

En el tratamiento de datos, las estaciones trasladadas se unen en una serie por zona:

- **Cerrillos II:** Cerrillos I → Cerrillos → Cerrillos II.
- **Quilicura:** Quilicura I → Quilicura.

La estación nueva toma el relevo desde su inicio de operación reportado por el SINCA, o desde su primer dato si es posterior. Resultan 11 series: las 10 estaciones activas e Independencia.

Las estaciones cerradas no se pueden pronosticar hoy, pero sus años de medición sirven para entrenar. El pronóstico de Open-Meteo se descarga solo para las 10 activas.

**Licencias y citación.** Los datos de Open-Meteo se publican bajo licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): hay que citar a Open-Meteo, y su API gratuita es solo para uso no comercial. Los datos del SINCA y las declaraciones de calidad del aire son información pública del Ministerio del Medio Ambiente de Chile.

## Puesta en marcha

### 1. Requisitos

- Python 3.11 o superior (el proyecto se desarrolla con Python 3.14).
- Git.
- Unos 800 MB libres para los datos: aproximadamente 200 MB del SINCA, 20 MB de Open-Meteo, 470 MB de PDF de las declaraciones y 80 MB de datos procesados.
- Unos 4 GB de memoria RAM para ejecutar el notebook de tratamiento de datos, que procesa toda la historia del SINCA (unos 2,7 millones de filas).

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
- **Las descargas siguientes son incrementales.** Al volver a correr un extractor, solo se descarga lo nuevo y se repasan los últimos días: 7 en Open-Meteo y 60 en el SINCA. En el SINCA los registros pasan de "no validados" a "preliminares" y luego a "validados", y para los contaminantes también se repasa todo lo que siga sin validar desde 2024, porque la validación puede tardar más de 10 meses.
- **Versiones de cada dato.** El SINCA reemplaza el valor de una hora cuando lo valida. El extractor, en cambio, conserva en el mismo archivo de la estación el último valor publicado en cada estado (no validado, preliminar y validado), y anota en la columna `Contaminantes anulados` los valores que el SINCA eliminó. Así se puede medir cuánto cambian los datos al validarse sin guardar copias aparte. Conviene ejecutar el extractor una vez por semana, para registrar también los valores no validados, que solo duran uno o dos días.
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

Los notebooks de `Análisis/` están numerados y se ejecutan en orden, porque cada uno usa lo que guarda el anterior en `Datos/Procesados/`. Abre `Análisis/01_Tratamiento_Datos.ipynb` y ejecútalo completo con **Run → Restart Kernel and Run All Cells**. También puedes abrirlo en VS Code: selecciona el intérprete de `venv/` como kernel.

## Definición del pronóstico

Estas son las reglas que debe cumplir cualquier modelo del proyecto. Así todos pronostican exactamente lo mismo y se pueden comparar entre sí.

### Qué se pronostica

El **máximo del promedio móvil de 24 horas de MP2,5 del día siguiente (D+1)**, en µg/m³, para cada estación. Lo llamamos **MM24**.

- **Horas del SINCA.** Cada hora se rotula por su inicio: la fila `0000` es el período de 00:00 a 01:00 y la fila `2300` es el de 23:00 a 24:00. Un día D son las filas `0000` a `2300` con fecha D. Se verificó con el promedio diario oficial del SINCA: el promedio de esas 24 filas lo reproduce en todos los días comparados (notebook `01_Tratamiento_Datos`, sección 4.2).
- **Promedio móvil a la hora H.** Es el promedio de las 24 horas que terminan en la fila H, incluida esa fila.
- **MM24 de un día.** Es el máximo de los 24 promedios móviles que terminan en las filas `0000` a `2300` de ese día. Coincide con la normativa, porque el episodio declarado rige para el día calendario, desde las 00:00. Como el primero de esos promedios incluye 23 horas del día anterior, parte del MM24 de D+1 ya está medido al momento de pronosticar. Esa ventaja es la que aprovecha la persistencia y es la vara que un modelo debe superar.
- **Horas mínimas.** Un promedio móvil es válido si al menos **18 de sus 24 horas** tienen dato, es decir, un 75 %. Es el mismo criterio que aplica el SINCA: desde 2024 publicó el promedio diario de las 10 estaciones en todos los días con 18 horas o más, y en ninguno con 17 o menos (notebook `01_Tratamiento_Datos`, sección 4.2).
- **Valor objetivo.** Se calcula con los **registros validados** del SINCA.
- **Valor de ciudad.** Es el máximo de los MM24 de las estaciones. Es el que se compara con la declaración oficial de la RM.

### Con qué información

- **Hora de corte: 19:00 del día D** (hora local, UTC-4). El pronóstico se entregaría a las 20:00, igual que en la literatura de referencia y que la declaración oficial.
- Del SINCA, el último dato utilizable es la fila **`1800`** del día D, que cubre de 18:00 a 19:00. La fila `1900` todavía no existe a la hora de corte.
- Del pronóstico meteorológico de Open-Meteo solo se usa lo que estaba publicado a la hora de corte.
- La declaración oficial **no** se usa como predictor: se publica después de la hora de corte y además es la referencia contra la que se compara el modelo.

### Categorías

| Categoría | MM24 de MP2,5 (µg/m³) | Fuente |
|---|---|---|
| Bueno | menos de 50 | Norma diaria de MP2,5 (D.S. N° 12/2011) |
| Regular | 50 a 79 | Norma diaria de MP2,5 (D.S. N° 12/2011) |
| Alerta | 80 a 109 | Plan Operacional GEC 2026, Cuadro 1 |
| Preemergencia | 110 a 169 | Plan Operacional GEC 2026, Cuadro 1 |
| Emergencia | 170 o más | Plan Operacional GEC 2026, Cuadro 1 |

El Plan Operacional de Gestión de Episodios Críticos solo define los tres niveles de episodio. El corte de 50 µg/m³ entre Bueno y Regular corresponde al valor de la norma diaria de MP2,5.

### Cómo se evalúa

- **Error del valor pronosticado:**
  - MAE: error absoluto medio.
  - RMSE: castiga más los errores grandes.
  - Sesgo: indica si el modelo tiende a pronosticar de más o de menos.
  - Correlación.
  - NPE (error porcentual normalizado): permite comparar con Pérez y Menares.
- **Mejora sobre la persistencia:** *skill* = 1 − MAE del modelo / MAE de la persistencia. La persistencia supone que el MM24 de mañana será igual al promedio móvil de hoy a las 19:00. Un *skill* de 0 o menos significa que el modelo no aporta.
- **Detección de episodios en los umbrales de 50, 80 y 110 µg/m³:**
  - POD: fracción de los episodios reales que el modelo anticipó.
  - FAR: fracción de las alarmas del modelo que resultaron falsas.
  - CSI: combina ambos.
  - Matriz de confusión entre las cinco categorías.
- **Comparación con la declaración oficial**, a nivel de ciudad. Desde 2022 las declaraciones ya no separan MP2,5 de MP10. La condición publicada corresponde al contaminante más desfavorable, así que la comparación se hace con esa condición general.
- **Períodos:** las métricas se reportan para el año completo y por separado para la temporada de gestión de episodios (1 de mayo al 31 de agosto). El año 2026 se reserva como prueba final.

## Decisiones importantes sobre los datos

Estas decisiones condicionan todo el análisis. La lista completa, con la evidencia de cada una, está en el notebook `Análisis/01_Tratamiento_Datos.ipynb` (sección 10). Las principales son:

- **Toda la historia, sin período común.** Cada fuente cubre un período distinto:
  - **SINCA:** desde 1997. El MP2,5 empieza en 2000 o en 2008, según la estación. Los datos de 2008 nunca se validaron, así que el objetivo validado existe desde 2000 o 2009.
  - **Declaraciones:** desde 2015.
  - **Pronóstico de Open-Meteo:** solo desde enero de 2024.

  El tratamiento de datos entrega toda la historia, y cada modelo elige su período. Uno que use el pronóstico meteorológico solo puede entrenarse desde 2024, mientras que uno que use solo el SINCA y las declaraciones puede aprovechar muchos más años. Las horas sin pronóstico quedan con esas columnas vacías.
- **No se eliminan horas.** Una hora sin medición queda vacía, para que los promedios móviles de 24 horas se calculen siempre sobre horas consecutivas.
- **Solo se usa información que estaría disponible al pronosticar.** De Open-Meteo se usa el pronóstico emitido el día anterior (columnas `*_previous_day1`), no reanálisis ni pronósticos de muy corto plazo. La declaración para D+1 se publica cerca de las 20:00 del día D, después de la hora de corte, así que no puede usarse para ese pronóstico.
- **Horarios.** El SINCA registra en hora estándar de Chile (UTC-4) todo el año, sin horario de verano, y rotula cada hora por su inicio (ver [Definición del pronóstico](#definición-del-pronóstico)). Open-Meteo viene en UTC, así que se desplaza 4 horas antes de unir ambas fuentes.
- **Las declaraciones van en una tabla diaria aparte.** Son una por día para toda la región, solo existen en temporada de episodios críticos (1 de mayo al 31 de agosto) y son la referencia para evaluar. Si la declaración emitida el día anterior (válida para el día D) se usa como predictor se decide en la Etapa 3.
- **Datos validados y sin validar.** Al pronosticar, a las 19:00 del día D, el MP2,5 y los gases de ese día solo existen como "no validados". Por eso:
  - **Predictores:** se usa el **mejor dato disponible** de cada hora (validado; si no, preliminar; si no, no validado).
  - **Objetivo del modelo:** se calcula **solo con registros validados**.

  El SINCA valida con rezago: el MP2,5 hasta hace unos tres meses, y el O3 y el CO solo hasta fines de 2025.
- **Valores imposibles.** Se anulan uno a uno, sin eliminar la fila completa.

En la tabla horaria limpia (`Datos/Procesados/horario.parquet`), las mediciones del SINCA tienen nombres cortos (`mp25`, `mp10`, `no2`, `temperatura`, …). Cada contaminante trae además una columna con su estado de validación (`mp25_estado`, …). La columna `origen_mp25` indica de qué estación viene el MP2,5 en las series unidas, y las columnas de Open-Meteo llevan el prefijo `om_`.

## Cómo contribuir

Cualquier aporte es bienvenido: corregir errores, proponer variables, mejorar la limpieza, agregar análisis o, más adelante, mejorar los modelos. Para que el proyecto siga siendo fácil de entender y de retomar por cualquiera:

1. **El análisis va en notebooks, no en scripts.** Todo lo relacionado con tratamiento, exploración y análisis de datos va en `Análisis/`, como notebook.
2. **Cada paso se explica.** Separa el notebook en secciones numeradas. Antes de cada celda de código, agrega una celda de texto (markdown) que explique qué se hace y por qué: umbrales, supuestos, advertencias. Deja los comentarios `#` solo para detalles de una línea.
3. **Cada paso muestra su resultado** con un resumen, una tabla o un gráfico, para que el notebook se pueda leer como informe.
4. **Código simple y legible.** Usa pandas y matplotlib de forma directa, con nombres en español. Evita abstracciones innecesarias y no agregues dependencias si no hacen falta. Si agregas una, inclúyela en `requirements.txt`.
5. **Reproducible.** Antes de hacer commit, ejecuta el notebook completo con *Restart Kernel and Run All Cells*. Las salidas se suben al repositorio porque son parte del informe, y deben corresponder al código actual.
6. **No subas datos.** La carpeta `Datos/` está excluida en `.gitignore`. Si un cambio requiere datos nuevos, agrega o modifica un extractor en `Extractores/`.
7. **Código, comentarios y mensajes de commit en español.**

**Proponer un modelo.** Cuando el ciclo de experimentos esté en marcha, un modelo nuevo se propondrá como un experimento: un archivo de configuración en `Experimentos/`, evaluado con las mismas reglas que todos y registrado en `Resultados/registro_experimentos.csv`. El detalle quedará aquí cuando exista el marco de evaluación (ver el [Plan de trabajo](PLAN_DE_TRABAJO.md)).

Para proponer cambios, abre un *issue* que describa la idea o el problema, o envía un *pull request* que explique qué cambia y por qué.

## Licencia

El código se distribuye bajo licencia [MIT](LICENSE). Los datos descargados mantienen las licencias de sus fuentes originales (ver [Fuentes de datos](#fuentes-de-datos)).
