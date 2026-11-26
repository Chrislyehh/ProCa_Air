# Plan de trabajo: modelo de pronóstico de MP2,5 a D+1 para Santiago

Este documento describe las etapas para pasar de los datos descargados a un modelo de pronóstico evaluado. Cada etapa produce un notebook en `Análisis/` que funciona como informe. Si quieres contribuir, revisa en qué etapa va el proyecto y qué falta en ella.

## Decisiones de partida

- **Qué se pronostica:** el **máximo del promedio móvil de 24 h de MP2,5 del día siguiente (D+1)**, abreviado MM24. Es la métrica que usa la normativa chilena para declarar episodios críticos y también la que usa la literatura de referencia: Menares et al. (2021), *Forecasting PM2.5 levels in Santiago de Chile using deep learning neural networks*, y Pérez et al. (2020), *PM2.5 forecasting in Coyhaique*.
- **Alcance:** un pronóstico para cada una de las 10 estaciones del SINCA. El valor de la ciudad es el máximo entre estaciones y se compara con la declaración oficial de calidad del aire de la RM.
- **Organización del código:** los notebooks siguen siendo el informe del trabajo. Las funciones que deben calcularse exactamente igual al entrenar y al pronosticar (lectura de datos, construcción de variables, evaluación) van en un módulo Python pequeño, `proca_air/`, que los notebooks importan.
- **Fuera de alcance por ahora:** operar el modelo, es decir, publicar un pronóstico diario y llevar un registro de aciertos. Este plan termina en un modelo evaluado con datos históricos.

## Lo que dicen los datos

Cifras a noviembre de 2026, con datos desde enero de 2024:

- **Hay pocos datos:** unos 1.040 días por estación, que cubren solo 3 inviernos (2024, 2025 y 2026). Esto favorece modelos tabulares (regresión lineal, *boosting*) por sobre redes profundas.
- **Los episodios son escasos:**

  | Nivel | Días con MM24 en ese nivel o más |
  |---|---|
  | Alerta (≥ 80 µg/m³) | 0 a 53 por estación; los más altos son Cerro Navia (53) y Pudahuel (42) |
  | Preemergencia (≥ 110 µg/m³) | 10 como máximo por estación |
  | Emergencia (≥ 170 µg/m³) | ninguno |

  Por eso se modela como regresión (un valor en µg/m³) y se evalúa también por categorías.
- **Datos validados vs. no validados:** el SINCA valida sus datos con unos 3 meses de rezago. Al pronosticar en la práctica solo existen los datos "no validados", y cuando el SINCA valida un dato **sobrescribe** el valor anterior, que se pierde. Esto es un límite para operar el modelo más adelante (ver la recomendación al final).
- **Referencia oficial:** las declaraciones de calidad del aire de la RM cubren unos 120 días por temporada. Entre 2024 y 2026 hubo de 26 a 37 Alertas y 6 Preemergencias por año. Son el pronóstico oficial con el que comparar el modelo.

## Etapas

| Etapa | Notebook / archivo | Estado |
|---|---|---|
| 0. Definir el pronóstico | README | ⏳ Pendiente |
| 1. Consolidar el tratamiento de datos | `01_Tratamiento_Datos.ipynb` | 🚧 En desarrollo |
| 2. Análisis exploratorio | `02_Exploracion.ipynb` | ⏳ Pendiente |
| 3. Variables y dataset de modelado | `03_Variables.ipynb`, `proca_air/variables.py` | ⏳ Pendiente |
| 4. Esquema de validación y modelos base | `04_Modelos_Base.ipynb`, `proca_air/evaluacion.py` | ⏳ Pendiente |
| 5. Modelos de aprendizaje automático | `05_Modelos_ML.ipynb` | ⏳ Pendiente |
| 6. Evaluación final y análisis de errores | `06_Evaluacion_Final.ipynb` | ⏳ Pendiente |
| 7. Documentación para la comunidad | README, ficha del modelo | ⏳ Pendiente |

### Etapa 0 — Definir el pronóstico

Se fijan las reglas del pronóstico y se documentan en una sección "Definición del pronóstico" del README:

- **Objetivo:** el MM24 máximo de D+1 para cada estación. Un promedio móvil de 24 h se considera válido si tiene al menos 18 de las 24 horas con datos (criterio del 75 %, a confirmar).
- **Hora de corte:** las 19:00 hora local del día D, igual que en la literatura. El pronóstico se entrega a las 20:00 y solo puede usar información disponible a esa hora.
- **Categorías:** Bueno < 50, Regular 50–79, Alerta 80–109, Preemergencia 110–169 y Emergencia ≥ 170 µg/m³. Los cortes de 80, 110 y 170 vienen de la literatura; el de 50 hay que confirmarlo en el Plan Operacional de Gestión de Episodios Críticos vigente.
- **Métricas:**
  - Error del valor pronosticado: MAE, RMSE, sesgo, correlación y NPE (error porcentual normalizado, la métrica de Pérez, para comparar con la literatura).
  - Mejora sobre la persistencia: *skill* = 1 − MAE del modelo / MAE de la persistencia.
  - Detección de episodios en los umbrales de 50, 80 y 110 µg/m³: POD (episodios detectados), FAR (falsas alarmas), CSI y matriz de confusión por categoría.

### Etapa 1 — Consolidar el tratamiento de datos (`01_Tratamiento_Datos.ipynb`)

Se reestructura el notebook actual siguiendo las reglas del README y se resuelven las verificaciones pendientes:

- **Formato:**
  - Secciones numeradas, con las explicaciones en celdas markdown.
  - La celda de limpieza debe poder ejecutarse de nuevo sin cambiar el resultado, así que no debe modificar `dfs` en su lugar.
- **Coherencia de fechas:**
  - Verificar el desfase de UTC-4.
  - Verificar que cada estación de Open-Meteo empiece efectivamente el 1 de enero de 2024. Pudahuel, por ejemplo, parte el 19 de enero de 2024.
  - **Verificar a qué hora se publica realmente `previous_day1`, comparado con la hora de corte.** Las últimas horas de D+1 podrían venir de corridas del modelo meteorológico posteriores a las 19:00 de D. Si es así, evaluar usar `previous_day2` en esas horas.
- **Revisar que la limpieza no pierda datos relevantes:**
  - Cuántas horas se eliminan al cruzar con Open-Meteo.
  - Qué se pierde al descartar los registros preliminares y no validados: los últimos ~3 meses quedan fuera, lo que es aceptable para entrenar.
  - Un reporte de datos faltantes por estación y variable.
- **Salida:** un dataset horario limpio por estación en `Datos/Procesados/`.
- **Módulo:** las funciones `leer_sinca`, `leer_open_meteo`, `leer_declaraciones` y `unir_declaraciones` pasan a `proca_air/datos.py`, sin cambios de lógica.

### Etapa 2 — Análisis exploratorio (`02_Exploracion.ipynb`)

Un informe visual, todavía sin modelos:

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
- Las conclusiones de esta etapa definen qué variables se construyen en la Etapa 3.

### Etapa 3 — Variables y dataset de modelado (`03_Variables.ipynb` + `proca_air/variables.py`)

El dataset tiene una fila por estación y por día D. Todas las variables usan solo información disponible a las 19:00 de D.

- **Objetivo:** el MM24 máximo de D+1, calculado con registros validados.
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
- **Declaración oficial:** **no** se usa como predictor. Se publica cerca de las 20:00, después de la hora de corte, y además es la referencia contra la que se compara el modelo. Se mantiene en el dataset solo para la evaluación.
- **Control:** una verificación (`assert`) de que ninguna variable usa datos posteriores a la hora de corte.
- **Salida:** `Datos/Procesados/dataset_diario.csv`.

### Etapa 4 — Esquema de validación y modelos base (`04_Modelos_Base.ipynb` + `proca_air/evaluacion.py`)

- **Separación de datos:**
  - **Prueba final:** el año 2026, especialmente su invierno. No se mira hasta la Etapa 6.
  - **Desarrollo:** 2024 y 2025, con validación cruzada que deja un año fuera cada vez.
  - Las métricas se reportan para el año completo y, por separado, para la temporada de episodios (mayo a agosto).
- **`proca_air/evaluacion.py`** contiene las métricas, las categorías, los cortes de validación y una función común `evaluar(modelo, dataset)`. Cualquier persona puede evaluar un modelo nuevo con exactamente las mismas reglas y comparar su resultado con los demás.
- **Modelos base**, los que todo modelo nuevo debe superar:
  1. Persistencia: el MM24 del día D a las 19 h.
  2. Climatología: el promedio por estación y mes.
  3. Regresión lineal múltiple, como el modelo lineal de Pérez.
  4. A nivel de ciudad: la declaración oficial (`gec_condicion`, o `condicion_mp25` cuando esté disponible).
- **Salida:** una tabla de resultados en `Resultados/comparacion_modelos.csv`, que sí se sube al repositorio.

### Etapa 5 — Modelos de aprendizaje automático (`05_Modelos_ML.ipynb`)

- Modelos de scikit-learn:
  - `HistGradientBoostingRegressor`, que acepta datos faltantes sin preprocesarlos;
  - `RandomForestRegressor`;
  - `MLPRegressor`, una red neuronal *feed-forward*, para comparar con la literatura.
- Comparar un modelo para todas las estaciones (con la estación como variable) contra un modelo por estación. Con pocos datos, el modelo único parte como favorito.
- Experimentos:
  - transformar el objetivo con logaritmo, porque su distribución es asimétrica;
  - dar más peso a los días con concentraciones altas, para compensar que haya pocos episodios;
  - regresión por cuantiles (`loss="quantile"`), para estimar la probabilidad de superar 80 µg/m³.
- Los hiperparámetros se ajustan solo con la validación cruzada de 2024–2025.
- **Opcional, más adelante:** ampliar la historia de entrenamiento con meteorología de reanálisis o con la Historical Forecast de Open-Meteo. Solo serviría para entrenar, nunca para evaluar, porque sobrestima el desempeño que tendría el modelo en la práctica.

### Etapa 6 — Evaluación final y análisis de errores (`06_Evaluacion_Final.ipynb`)

- Evaluar una sola vez, sobre 2026, los modelos base y el mejor modelo de la Etapa 5.
- A nivel de ciudad (máximo entre estaciones), comparar las categorías pronosticadas con la declaración oficial: aciertos, falsas alarmas y episodios no detectados.
- Analizar los errores: en qué días y estaciones falla el modelo y si subestima o sobrestima los episodios.
- Calcular la importancia de las variables por permutación.
- Documentar dos límites:
  - Las medidas que se toman tras declarar un episodio (restricción vehicular, prohibición de leña) bajan las concentraciones de D+1, lo que afecta la comparación.
  - Al operar, el modelo recibiría datos no validados, pero se entrenó con datos validados.

### Etapa 7 — Documentación para la comunidad

- Escribir una ficha del modelo: qué predice, con qué datos, qué tan bien lo hace y cuáles son sus límites.
- Actualizar el README: estado del proyecto, orden de los notebooks y cómo proponer un modelo nuevo usando `evaluar()`.
- Agregar las dependencias nuevas a `requirements.txt` (scikit-learn y la librería de feriados).

## Estructura resultante

```
proca_air/            Módulo pequeño: datos.py, variables.py, evaluacion.py
Análisis/             Notebooks 01_Tratamiento_Datos … 06_Evaluacion_Final, con sus salidas
Resultados/           comparacion_modelos.csv (se sube al repositorio)
Datos/Procesados/     Datasets intermedios (no se suben, se regeneran)
```

## Recomendación paralela

Modificar `Extractores/Extraer_Datos_SINCA.py` para que guarde, en un archivo aparte, el **primer valor publicado** de cada hora, antes de que el SINCA lo valide y lo sobrescriba. En un año habrá datos para medir cuánto difieren los valores no validados de los validados. Es un requisito para operar el modelo más adelante sabiendo cómo afecta esa diferencia.

## Cómo se verifica cada etapa

- **Reproducibilidad:** cada notebook se ejecuta completo con *Restart Kernel and Run All* desde un clon nuevo, después de correr los extractores.
- **Uso de información futura:**
  - la verificación de la hora de corte de la Etapa 3;
  - una prueba de control: desordenar el objetivo al azar debe dejar el *skill* cerca de 0.
- **Coherencia con la literatura:** el NPE y la correlación de la persistencia y del modelo lineal deben quedar en el orden de lo reportado por Pérez y Menares (NPE de ~30 %).
- **Criterio de éxito:**
  - el modelo final supera a la persistencia y a la regresión lineal en el MAE de la temporada de episodios de 2026;
  - a nivel de ciudad, su CSI en el umbral de 80 µg/m³ es comparable o mejor que el de la declaración oficial.
