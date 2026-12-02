# Plan de trabajo: modelo de pronóstico de MP2,5 a D+1 para Santiago

Este documento describe las etapas para pasar de los datos descargados a un modelo de pronóstico evaluado. Las primeras etapas dejan los datos listos y explorados. Después, un ciclo de experimentos prueba modelos con reglas de evaluación fijas, hasta encontrar el mejor. Los notebooks de `Análisis/` son el informe de cada etapa. Si quieres contribuir, revisa en qué etapa va el proyecto y qué falta en ella.

## Decisiones de partida

- **Qué se pronostica:** el **máximo del promedio móvil de 24 h de MP2,5 del día siguiente (D+1)**, abreviado MM24. Es la métrica que usa la normativa chilena para declarar episodios críticos y también la que usa la literatura de referencia: Menares et al. (2021), *Forecasting PM2.5 levels in Santiago de Chile using deep learning neural networks*, y Pérez et al. (2020), *PM2.5 forecasting in Coyhaique*.
- **Alcance:** un pronóstico para cada una de las 10 estaciones activas del SINCA. Las 4 estaciones que cerraron antes de 2024 se usan solo para entrenar. El valor de la ciudad es el máximo entre estaciones y se compara con la declaración oficial de calidad del aire de la RM.
- **Organización del código:**
  - Los notebooks son el informe del trabajo.
  - Las funciones que deben calcularse exactamente igual al entrenar y al pronosticar (lectura de datos, construcción de variables, evaluación, entrenamiento) van en un módulo Python pequeño, `proca_air/`, que los notebooks importan.
  - Cada experimento del ciclo se describe en un archivo de configuración, y sus resultados quedan en un registro versionado.
- **Fuera de alcance por ahora:** operar el modelo, es decir, publicar un pronóstico diario y llevar un registro de aciertos. Este plan termina en un modelo evaluado con datos históricos.

## Lo que dicen los datos

Cifras a noviembre de 2026:

- **Dos tamaños de historia:**
  - **Con pronóstico meteorológico (Open-Meteo):** solo desde enero de 2024, unos 1.040 días por estación y 3 inviernos (2024, 2025 y 2026). Esto favorece modelos tabulares (regresión lineal, *boosting*) por sobre redes profundas.
  - **Solo con el SINCA y las declaraciones:** el MP2,5 se mide desde 2000 o mayo de 2008, según la estación, pero los datos de 2008 nunca se validaron. El objetivo validado existe desde 2000 o 2009, es decir, entre 17 y 26 inviernos antes de 2026. Permite modelos que no usen el pronóstico meteorológico, entrenados con muchos más años.

  Las cifras de episodios que siguen corresponden al período desde 2024.
- **Los episodios son escasos:**

  | Nivel | Días con MM24 en ese nivel o más |
  |---|---|
  | Alerta (≥ 80 µg/m³) | 0 a 53 por estación; los más altos son Cerro Navia (53) y Pudahuel (42) |
  | Preemergencia (≥ 110 µg/m³) | 10 como máximo por estación |
  | Emergencia (≥ 170 µg/m³) | ninguno |

  Por eso se modela como regresión (un valor en µg/m³) y se evalúa también por categorías.
- **Datos validados vs. no validados:** el SINCA valida el MP2,5 con unos 3 meses de rezago, y los gases con más de 10 meses. Al pronosticar en la práctica solo existen los datos "no validados", y cuando el SINCA valida un dato **sobrescribe** el valor anterior en su sitio. Desde la Etapa 1, el extractor conserva cada versión en el archivo de la estación, para medir esa diferencia (ver la recomendación al final).
- **Referencia oficial:** las declaraciones de calidad del aire de la RM cubren unos 120 días por temporada. Entre 2024 y 2026 hubo de 26 a 37 Alertas y 6 Preemergencias por año. Son el pronóstico oficial con el que comparar el modelo.

## Etapas

El trabajo tiene una parte lineal (etapas 0 a 2), un **ciclo de experimentos** que se repite (etapas 3 → 4 → 5) y un cierre (etapas 6 y 7). El ciclo busca el mejor modelo, probando una propuesta a la vez con reglas de evaluación fijas. Más adelante, cada etapa del ciclo podría quedar a cargo de un agente distinto (ver [Reglas del ciclo](#reglas-del-ciclo)). Una persona puede seguir exactamente el mismo camino sin usar agentes.

```
0 → 1 → 2 ──► Marco del ciclo ──► ┌─► 3. Preparar datos ─► 4. Entrenar ─► 5. Validar ─┐ ──► 6. Evaluación final (2026) ─► 7. Documentar
          ▲                       └──────────────────────── ciclo ◄──────────────────┘
          └──────────── nuevas propuestas cuando se agotan las ideas ◄──────────────┘
```

| Etapa | Qué produce | Quién (a futuro) | Estado |
|---|---|---|---|
| 0. Definir el pronóstico | README | — | ✅ Completa |
| 1. Tratamiento de datos | `01_Tratamiento_Datos.ipynb`, `Datos/Procesados/horario.parquet` | — | ✅ Completa |
| 2. Exploración y propuestas | `02_Exploracion.ipynb`, `Experimentos/propuestas.md` | Personas | 🔄 En curso (exploración hecha, faltan las propuestas) |
| Marco del ciclo (una vez) | `proca_air/evaluacion.py`, formato de experimento, registro, modelos base | Personas | ⏳ Pendiente |
| 3. Preparación de datos (por experimento) | Variables en `proca_air/variables.py`, dataset del experimento, `03_Catalogo_Variables.ipynb` | Agente preparador | ⏳ Pendiente |
| 4. Entrenamiento (por experimento) | Predicciones de validación cruzada (`proca_air/modelos.py`) | Agente entrenador | ⏳ Pendiente |
| 5. Validación y revisión (por experimento) | Fila en `Resultados/registro_experimentos.csv`, `05_Resultados_Experimentos.ipynb` | Agente validador | ⏳ Pendiente |
| 6. Evaluación final con 2026 (una vez) | `06_Evaluacion_Final.ipynb` | Personas | ⏳ Pendiente |
| 7. Documentación para la comunidad | Ficha del modelo, README | Personas | ⏳ Pendiente |

### Etapa 0 — Definir el pronóstico

✅ **Completa.** Las reglas quedaron en la sección [Definición del pronóstico](README.md#definición-del-pronóstico) del README. Esto es lo que se verificó:

- **Rótulo de las horas del SINCA:** la fila `0000` es el período de 00:00 a 01:00. El promedio de las filas `0000` a `2300` reproduce el promedio diario oficial del SINCA en el 100 % de los días comparados, en las 10 estaciones. Con la otra interpretación (la fila marca el final de la hora), coincide solo entre el 51 % y el 71 %.
- **Mínimo de horas:** el SINCA publica el promedio diario solo cuando hay al menos 18 de 24 horas con datos. Se adopta el mismo criterio para cada promedio móvil.
- **Hora de corte:** las 19:00 del día D. El último dato utilizable es la fila `1800`.
- **Categorías:**
  - Alerta 80–109, Preemergencia 110–169 y Emergencia ≥ 170 µg/m³, confirmadas en el Cuadro 1 del Plan Operacional GEC 2026.
  - Bueno < 50 y Regular 50–79 µg/m³, según la norma diaria de MP2,5. El Plan Operacional no define estas dos categorías.
- **Métricas:**
  - Error del valor pronosticado: MAE, RMSE, sesgo, correlación y NPE (error porcentual normalizado, la métrica de Pérez, para comparar con la literatura).
  - Mejora sobre la persistencia: *skill* = 1 − MAE del modelo / MAE de la persistencia.
  - Detección de episodios en los umbrales de 50, 80 y 110 µg/m³: POD (episodios detectados), FAR (falsas alarmas), CSI y matriz de confusión por categoría.

### Etapa 1 — Tratamiento de datos (`01_Tratamiento_Datos.ipynb`)

✅ **Completa.** Deja listos los datos horarios con toda la historia, para que cualquier modelo los use. El notebook registra cada decisión entre los datos crudos y el dataset limpio, con la evidencia que la respalda. Su sección 10 resume todas las decisiones. Lo principal:

- **Verificaciones de fechas y horas:**
  - **Grilla horaria completa,** sin horas faltantes ni repetidas.
  - **Rótulo de las horas del SINCA** (por su inicio) y mínimo de 18 horas por promedio: se verificaron una sola vez contra el promedio diario oficial del SINCA. El resultado queda documentado en la sección 4.2, y la regla se aplica con los datos horarios.
  - **UTC-4 todo el año,** según la correlación entre la temperatura del SINCA y la de Open-Meteo.
  - **Fecha de emisión de las declaraciones,** reconstruida desde la fecha de pronóstico.
- **Cambios respecto del notebook anterior,** para no perder datos relevantes:
  - **No se eliminan horas sin medición,** porque romperían la grilla que necesitan los promedios móviles.
  - **Se conservan las horas sin pronóstico de Open-Meteo.** El cruce pasó de interno a por la izquierda.
  - **Toda la historia, sin período común.** Se entrega desde 1997 e incluye las 4 estaciones que cerraron antes de 2024. Cada experimento elige su período en la Etapa 3.
  - **Estaciones trasladadas unidas.** Cerrillos I → Cerrillos → Cerrillos II y Quilicura I → Quilicura forman una serie por zona.
    - Cada variable pasa a la estación nueva desde su inicio de operación reportado por el SINCA, o desde su primer dato si es posterior.
    - La columna `origen_mp25` indica la estación de origen de cada hora.
    - Resultan 11 series.
  - **Las declaraciones quedan en una tabla diaria aparte,** en lugar de repetirse en cada hora.
- **Datos sin validar.** Al pronosticar, a las 19:00 de D, el MP2,5 y los gases del día solo existen como no validados. Por eso:
  - **Predictores:** se usa el **mejor dato disponible** de cada hora (validado; si no, preliminar; si no, no validado), con una columna que indica su estado.
  - **Objetivo:** se calcula **solo con registros validados**.
  - **Extractor del SINCA:**
    - vuelve a descargar todo lo que siga sin validar desde 2024;
    - conserva en el archivo de cada estación el último valor publicado en cada estado.

    Comparando esas versiones se mide cuánto se aleja un dato sin validar del validado (sección 5.3 del notebook).
- **Salidas:**
  - `Datos/Procesados/horario.parquet`: las 11 series con toda la historia, con columna `estacion`. Se guarda en Parquet por su tamaño.
  - `Datos/Procesados/declaraciones.csv`.
- **Módulo:** `proca_air/datos.py`, con `leer_sinca`, `leer_open_meteo` y `leer_declaraciones`.

### Etapa 2 — Exploración y propuestas (`02_Exploracion.ipynb` + `Experimentos/propuestas.md`)

Un informe visual, todavía sin modelos, que termina en **propuestas concretas de experimentos**.

🔄 **En curso.** `02_Exploracion.ipynb` cubre todos los puntos de la exploración, sin mirar 2026, y su sección 14 resume los hallazgos y las ideas para las propuestas. Falta escribir `Experimentos/propuestas.md`.

**Exploración:**

- La distribución del MM24 por estación y su variación a lo largo del año. Episodios por mes y por estación.
- El ciclo diario del MP2,5, para justificar la hora de corte y el uso de los valores de las 18 y 19 h.
- La relación del MM24 de D+1 con:
  - el MP2,5 del día D (persistencia);
  - la temperatura mínima y la amplitud térmica (calefacción e inversión térmica);
  - el viento;
  - la precipitación;
  - la estabilidad atmosférica (`lifted_index`).
- La calidad del pronóstico de Open-Meteo comparado con la meteorología medida por el SINCA, incluido su sesgo por estación.
- Las correlaciones entre estaciones, para decidir si conviene un modelo para todas las estaciones o uno por estación.
- Cuánto cambia la relación entre variables a lo largo de los años, para saber si la historia antigua (desde 2000) sirve para entrenar modelos actuales.

**Salida para el ciclo: `Experimentos/propuestas.md`.** Es una lista priorizada de hipótesis, la "cola de trabajo" del ciclo. Cada propuesta indica:

- qué variables usaría;
- de qué familia es (con o sin pronóstico de Open-Meteo);
- qué modelo propone;
- qué resultado de la exploración la respalda.

Cuando el ciclo agota las propuestas, se vuelve a esta etapa para generar nuevas.

### Marco del ciclo (se construye una vez, antes del primer ciclo)

Son las reglas fijas con las que se juzga cada experimento. Las construyen y revisan personas, y **ningún paso del ciclo puede modificarlas** sin aprobación humana. Si se pudieran cambiar dentro del ciclo, un experimento podría "mejorar" moviendo la vara en vez de mejorar el modelo.

- **`proca_air/evaluacion.py`:**
  - **Objetivo:** el MM24 de D+1, calculado solo con registros validados y con la regla de 18 horas.
  - **Cortes de validación:** validación cruzada que deja un año fuera cada vez, **solo con años anteriores a 2026**. Cada experimento usa los años de su familia:
    - **Con pronóstico de Open-Meteo:** 2024 y 2025.
    - **Solo con el SINCA y las declaraciones:** desde 2000 o 2009, según la estación.
  - **Métricas:** las de la Etapa 0. Se reportan para el año completo y, por separado, para la temporada de episodios (mayo a agosto).
  - **Función común `evaluar()`:** recibe las predicciones de un experimento y devuelve sus métricas. Cualquier persona o agente evalúa con exactamente las mismas reglas.
- **Protección de 2026.** Las funciones del ciclo excluyen 2026 en el propio código. Solo la Etapa 6 puede usarlo, con un modo explícito. Si el ciclo comparara muchos modelos contra 2026, terminaría eligiendo por azar el que mejor calza con ese año, y el resultado final sería optimista.
- **Formato de experimento: `Experimentos/<id>.toml`.** Es un archivo corto, que Python lee con `tomllib` sin dependencias nuevas. Contiene:
  - id, autor, fecha y propuesta de origen;
  - familia y período de entrenamiento;
  - estaciones;
  - lista de variables (nombres del catálogo de la Etapa 3);
  - modelo e hiperparámetros;
  - transformaciones del objetivo.
- **Registro: `Resultados/registro_experimentos.csv`.** Se sube al repositorio. Tiene una fila por experimento, con:
  - sus métricas por corte;
  - el *skill* frente a la persistencia;
  - la decisión de la Etapa 5 y sus comentarios.
- **Modelos base como primeros experimentos.** Son los que todo modelo nuevo debe superar:
  1. Persistencia: el MM24 del día D a las 19 h.
  2. Climatología: el promedio por estación y mes.
  3. Regresión lineal múltiple, como el modelo lineal de Pérez.

  A nivel de ciudad se agrega como referencia la declaración oficial (`condicion`). Desde 2022 las declaraciones no separan MP2,5 de MP10, así que se usa la condición general, que corresponde al contaminante más desfavorable.

### Etapa 3 — Preparación de datos (por experimento)

Construye el dataset que pide un experimento: una fila por estación y por día D, con las variables de su configuración. Todas las variables usan solo información disponible a las 19:00 de D.

- **Catálogo de variables: `proca_air/variables.py`.** Cada variable es una función con nombre, y cada una pasa un **control de hora de corte**: una verificación de que no usa datos posteriores a las 19:00 de D. Se pueden agregar variables nuevas, siempre que pasen ese control.
- **Notebook `03_Catalogo_Variables.ipynb`:** explica qué significa cada variable del catálogo y muestra que pasa el control de hora de corte.
- **Dataset del experimento:** se construye desde su configuración y queda en `Datos/Procesados/experimentos/<id>.parquet`, que no se sube al repositorio.
- **Reglas de los datos:**
  - **Objetivo:** el MM24 de D+1, calculado por `proca_air/evaluacion.py`, solo con registros validados (`mp25_estado == 'validado'`).
  - **Predictores de contaminantes:** el mejor dato disponible de cada hora, como se tendría al pronosticar (ver Etapa 1).
  - **Declaración oficial para D+1:** **no** se usa como predictor, porque se publica después de la hora de corte y es la referencia de comparación.
- **Variables candidatas para el catálogo inicial:**
  - **MP2,5 observado hasta las 19:00 de D:**
    - valores de las 18 y 19 h;
    - MM24 a las 19 h y máximo del día hasta esa hora;
    - tendencia de la tarde;
    - valores de las otras estaciones y máximo de la ciudad.
  - **Otros contaminantes del día D:** NO2, NOx, CO, O3 y MP10.
  - **Meteorología medida el día D (SINCA):** temperatura, humedad y viento de la tarde.
  - **Meteorología pronosticada para D+1 (columnas `om_`):**
    - temperatura mínima y máxima, amplitud térmica, temperatura nocturna y HDD15;
    - viento medio y nocturno;
    - precipitación;
    - nubosidad y radiación;
    - presión y su cambio de D a D+1;
    - `lifted_index`, punto de rocío y déficit de presión de vapor.
  - **Calendario:**
    - día de la semana de D+1;
    - época del año, codificada con seno y coseno;
    - feriados de Chile.
  - **Declaración emitida el día anterior** (válida para el día D), por ejemplo el PMCA o la condición de hoy. Está publicada a la hora de corte, así que podría usarse; se decide al construir el catálogo.
- **Temas pendientes de la Etapa 1 que se resuelven aquí** (detalle en la sección 10 de `01_Tratamiento_Datos.ipynb`):
  - **Corridas de Open-Meteo no publicadas a la hora de corte.** Las horas de 14:00 a 23:00 de D+1 vendrían de corridas que podrían no estar publicadas a las 19:00 de D. Hay que decidir entre usar `previous_day2`, usar solo las horas publicadas o aceptarlo como límite.
  - **Variables acumuladas de Open-Meteo.** La precipitación, la radiación y la duración del sol corresponden a la hora anterior a su rótulo.

### Etapa 4 — Entrenamiento (por experimento)

Entrena el modelo que pide la configuración del experimento, en cada corte de validación cruzada, y entrega sus predicciones. No usa 2026.

- **Código:** `proca_air/modelos.py`. No tiene notebook propio, porque el informe de cada experimento está en la Etapa 5.
- **Menú de opciones:**
  - **Modelos de scikit-learn:**
    - `HistGradientBoostingRegressor`, que acepta datos faltantes sin preprocesarlos;
    - `RandomForestRegressor`;
    - `MLPRegressor`, una red neuronal *feed-forward*, para comparar con la literatura.
  - **Dos familias de modelos,** según la información que usan:
    - **Con pronóstico meteorológico:** usan el SINCA y el pronóstico de Open-Meteo para D+1. Se entrenan solo desde 2024.
    - **Sin pronóstico meteorológico:** usan solo el SINCA (contaminantes y meteorología medida hasta la hora de corte) y, si se decide en la Etapa 3, la declaración emitida el día anterior. Se entrenan con toda la historia, desde 2000 o 2009.

    Compararlas muestra cuánto aporta el pronóstico meteorológico frente a tener muchos más años de datos.
  - **Un modelo para todas las estaciones o uno por estación.** El modelo único lleva la estación como variable. Con pocos datos, parte como favorito.
  - **Otras variantes:**
    - transformar el objetivo con logaritmo, porque su distribución es asimétrica;
    - dar más peso a los días con concentraciones altas, para compensar que haya pocos episodios;
    - regresión por cuantiles (`loss="quantile"`), para estimar la probabilidad de superar 80 µg/m³.
- **Hiperparámetros:** se ajustan solo dentro de los cortes de validación del experimento, nunca con 2026.
- **Opcional, más adelante:** ampliar la historia de entrenamiento con meteorología de reanálisis o con la Historical Forecast de Open-Meteo. Solo serviría para entrenar, nunca para evaluar, porque sobrestima el desempeño que tendría el modelo en la práctica.

### Etapa 5 — Validación y revisión (por experimento)

Juzga cada experimento con los criterios fijos del marco y decide qué sigue.

- **Revisiones:**
  1. **Métricas:** las de `evaluar()`, por corte y en promedio.
  2. **Uso de información futura:**
     - el control de hora de corte de las variables usadas;
     - una prueba de control, que desordena el objetivo al azar y debe dejar el *skill* cerca de 0.
  3. **Frente a los modelos base:** el experimento debe superar a la persistencia y a la regresión lineal.
  4. **Estabilidad:** que la mejora se mantenga en los distintos cortes, no solo en promedio.
  5. **Frente al mejor modelo registrado hasta ahora.**
- **Salida:**
  - una fila en `Resultados/registro_experimentos.csv`;
  - una decisión (aceptar, rechazar o iterar), con comentarios que alimentan la siguiente vuelta del ciclo.
- **Notebook `05_Resultados_Experimentos.ipynb`:** lee el registro y presenta la comparación de todos los experimentos como informe.

### Etapa 6 — Evaluación final con 2026 (una sola vez)

- Evaluar una sola vez, sobre 2026, el mejor modelo del registro y los modelos base. Es la primera y única vez que se usa 2026.
- A nivel de ciudad (máximo entre estaciones), comparar las categorías pronosticadas con la declaración oficial: aciertos, falsas alarmas y episodios no detectados.
- Analizar los errores: en qué días y estaciones falla el modelo y si subestima o sobrestima los episodios.
- Calcular la importancia de las variables por permutación.
- Documentar dos límites:
  - Las medidas que se toman tras declarar un episodio (restricción vehicular, prohibición de leña) bajan las concentraciones de D+1, lo que afecta la comparación.
  - Al operar, el modelo recibiría datos no validados, pero se entrenó sobre todo con datos validados.

### Etapa 7 — Documentación para la comunidad

- Escribir una ficha del modelo: qué predice, con qué datos, qué tan bien lo hace y cuáles son sus límites.
- Actualizar el README: estado del proyecto, orden de los notebooks y cómo proponer un experimento (configuración + registro).
- Agregar las dependencias nuevas a `requirements.txt` (scikit-learn y la librería de feriados).

## Reglas del ciclo

Valen igual para personas y para agentes. Los agentes no se crean todavía: cuando se creen, podrán definirse como subagentes de Claude Code (`.claude/agents/`) con permisos limitados a su área.

| Paso | Puede escribir en | No puede modificar |
|---|---|---|
| 3. Preparación de datos | `proca_air/variables.py`, sección de datos de `Experimentos/<id>.toml` | El marco del ciclo |
| 4. Entrenamiento | `proca_air/modelos.py`, sección de modelo de `Experimentos/<id>.toml` | El marco del ciclo, las variables |
| 5. Validación | `Resultados/registro_experimentos.csv` y su revisión | El marco del ciclo, las variables, los modelos |

- **El marco del ciclo** (`proca_air/evaluacion.py`, los cortes de validación y la exclusión de 2026) solo cambia con aprobación humana.
- **Revisión humana:** cada vuelta del ciclo entra al repositorio como una rama o un *pull request*, para que una persona la revise antes de integrarla.
- **Trazabilidad:** todo experimento queda en el registro, también los rechazados. Así se sabe qué se probó y por qué no funcionó.

## Estructura resultante

```
proca_air/            Módulo pequeño: datos.py, variables.py, evaluacion.py, modelos.py
Análisis/             Notebooks-informe: 01_Tratamiento_Datos, 02_Exploracion, 03_Catalogo_Variables,
                      05_Resultados_Experimentos, 06_Evaluacion_Final (con sus salidas)
Experimentos/         propuestas.md y una configuración <id>.toml por experimento (se suben al repositorio)
Resultados/           registro_experimentos.csv (se sube al repositorio)
Datos/Procesados/     Datos intermedios y datasets de cada experimento (no se suben, se regeneran)
```

## Recomendación paralela

✅ **Implementada en la Etapa 1.** `Extractores/Extraer_Datos_SINCA.py` conserva, en el archivo de cada estación, el último valor publicado en cada estado de validación, en lugar de dejar solo el vigente. Para registrar también los valores no validados, que solo duran uno o dos días antes de pasar a preliminares, hay que ejecutar el extractor con regularidad, idealmente una vez por semana.

Cuando el SINCA valide los meses pendientes, esas versiones permitirán medir cuánto difieren los valores sin validar de los validados. Es un requisito para operar el modelo sabiendo cómo afecta esa diferencia.

## Cómo se verifica cada etapa

- **Reproducibilidad:** cada notebook se ejecuta completo con *Restart Kernel and Run All* desde un clon nuevo, después de correr los extractores. Cada experimento se puede repetir desde su configuración.
- **Uso de información futura:**
  - el control de hora de corte de cada variable del catálogo (Etapa 3);
  - la prueba de control que desordena el objetivo (Etapa 5);
  - la exclusión de 2026 en el código del ciclo.
- **Coherencia con la literatura:** el NPE y la correlación de la persistencia y del modelo lineal deben quedar en el orden de lo reportado por Pérez y Menares (NPE de ~30 %).
- **Criterio de éxito** (Etapa 6):
  - el modelo final supera a la persistencia y a la regresión lineal en el MAE de la temporada de episodios de 2026;
  - a nivel de ciudad, su CSI en el umbral de 80 µg/m³ es comparable o mejor que el de la declaración oficial.
