"""
Lectura de los datos crudos que descargan los scripts de Extractores/.

Cada función lee un archivo tal como lo deja su extractor y lo devuelve como un
DataFrame de pandas con índice de fecha y hora. No limpia ni filtra: la limpieza se
hace y se explica en Análisis/01_Tratamiento_Datos.ipynb.

Horarios: todo queda en hora estándar de Chile (UTC-4), la misma que usa el SINCA todo
el año. Cada hora se rotula por su inicio: 00:00 es el período de 00:00 a 01:00.
"""

import pandas as pd

# El SINCA registra en hora estándar de Chile (UTC-4) todo el año, sin horario de verano.
# Open-Meteo entrega UTC, así que se desplaza 4 horas para dejar ambas fuentes en la misma hora.
DESFASE_SINCA_UTC = pd.Timedelta(hours=-4)


def leer_sinca(archivo):
    """
    Lee un CSV horario del SINCA (Datos/Datos_SINCA/<Estacion>.csv).

    Devuelve las columnas originales del SINCA con índice 'fecha_hora'. Se eliminan las
    columnas sin ningún dato (variables que la estación nunca midió).

    Cada contaminante tiene tres columnas (validado, preliminar, no validado) y el archivo
    conserva el último valor publicado en cada estado. La columna 'Contaminantes anulados'
    lista los contaminantes cuyo valor de esa hora el SINCA eliminó.
    """
    df = pd.read_csv(
        archivo, sep=';', decimal=',',
        dtype={'FECHA (YYMMDD)': str, 'HORA (HHMM)': str, 'Contaminantes anulados': str},
    ).dropna(axis=1, how='all')
    df['fecha_hora'] = pd.to_datetime(df['FECHA (YYMMDD)'] + df['HORA (HHMM)'], format='%y%m%d%H%M')
    return df.drop(columns=['FECHA (YYMMDD)', 'HORA (HHMM)']).set_index('fecha_hora')


def leer_open_meteo(archivo):
    """
    Lee un CSV del pronóstico a D+1 de Open-Meteo (Datos/Open_Meteo/Previous_Runs/<Estacion>.csv).

    La hora se pasa de UTC a hora estándar de Chile (UTC-4). Las columnas se renombran con el
    prefijo 'om_' y sin el sufijo '_previous_day1', para distinguirlas de la meteorología medida
    por el SINCA (ej: om_temperature_2m frente a 'Temperatura (C)').
    """
    df = pd.read_csv(archivo, parse_dates=['fecha_hora_utc'], index_col='fecha_hora_utc')
    df.index = (df.index + DESFASE_SINCA_UTC).rename('fecha_hora')
    return df.rename(columns=lambda c: 'om_' + c.removesuffix('_previous_day1'))


def leer_declaraciones(archivo):
    """
    Lee las declaraciones diarias de calidad del aire de la RM (Datos/declaraciones_calidad_aire_rm.csv).

    Devuelve una fila por día pronosticado, con índice 'fecha_pronostico'. La fecha de emisión
    impresa en el PDF no es confiable (a veces trae el año o el mes de la plantilla anterior), así
    que se reconstruye como el día anterior a la fecha de pronóstico.
    """
    df = pd.read_csv(archivo, encoding='utf-8-sig', parse_dates=['fecha_pronostico'])
    df['fecha_emision'] = df['fecha_pronostico'] - pd.Timedelta(days=1)
    columnas = ['fecha_emision', 'condicion', 'condicion_mp10', 'condicion_mp25',
                'pmca_hoy', 'pmca_manana', 'pmca_manana_max', 'formato']
    return df.set_index('fecha_pronostico')[columnas].sort_index()
