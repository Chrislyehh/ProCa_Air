"""
Actualiza los CSV horarios de Datos/Datos_SINCA/ con datos del SINCA.
Las estaciones de la Región Metropolitana que aún no tengan archivo se crean.

Se descargan todas las estaciones que miden o midieron MP2.5 (la variable a pronosticar), con
toda su historia, aunque hayan cerrado: los modelos que no usan el pronóstico de Open-Meteo
(disponible solo desde 2024) pueden entrenarse con muchos más años. Hoy son 14 estaciones,
incluidas Cerrillos I, Cerrillos, Quilicura I e Independencia, que cerraron o se trasladaron
antes de 2024. Queda fuera La Pintana, que no mide MP2.5.

Cada archivo se llama <Estacion>.csv (ej: Parque_OHiggins.csv) y guarda, como
columnas, todas las variables de VARIABLES que la estación mida:
  - Contaminantes (MP2.5, MP10, NO, NO2, NOx, O3, CO, SO2): tres columnas cada
    uno (registros validados, preliminares y no validados). MP2.5 mantiene los
    nombres de columna originales ("Registros validados", ...); el resto lleva
    el contaminante como prefijo (ej: "PM10 - Registros validados").
  - Meteorología (temperatura, humedad relativa, velocidad y dirección del
    viento): una columna cada una. El SINCA no publica presión atmosférica
    para las estaciones de la Región Metropolitana.
  - "Contaminantes anulados": contaminantes (separados por coma) cuyo valor de
    esa hora el SINCA eliminó después de haberlo publicado.

Historia de la validación dentro del mismo archivo
  Un registro del SINCA pasa de "no validado" a "preliminar" y a "validado", y en
  cada paso el SINCA reemplaza el valor anterior. Este script, en cambio,
  CONSERVA el último valor publicado en cada estado: una hora validada puede
  tener también su valor preliminar y su valor no validado. Así se puede medir
  cuánto difieren los datos sin validar (los únicos que existen al pronosticar)
  de los validados, sin guardar copias aparte.
    - El estado vigente de una hora es el más avanzado con valor
      (validado > preliminar > no validado), salvo que esté anulada.
    - Si el SINCA cambia un valor sin cambiar de estado, se guarda el nuevo.
    - Si el SINCA retrocede el estado (ej: de validado a preliminar), se borran
      los valores de los estados más avanzados.
    - Si el SINCA deja vacía una hora que tenía valor, los valores se conservan
      y el contaminante se agrega a "Contaminantes anulados". Si el SINCA lo
      vuelve a publicar, se quita de esa columna.
  Las horas validadas antes de que el script conservara la historia (noviembre
  de 2026) solo tienen el valor validado.

El script:
  1. Lee la página de la Región Metropolitana del SINCA para obtener el id de
     cada estación y luego la página de cada estación, donde están el código de
     cada serie (ej: ./RM/D14/Cal/PM25) y su rango de fechas disponible.
  2. Por cada variable, descarga los datos horarios desde (última fecha con
     datos de esa variable en el archivo - DIAS_REVISION) hasta hoy. Si la
     variable aún no tiene datos en el archivo, descarga todo su historial.
     Se vuelve a bajar una ventana de días ya guardados porque el SINCA va
     cambiando los registros de "no validados" a "preliminares" y "validados".
     En los contaminantes, la ventana parte además desde el primer registro
     aún sin validar (desde INICIO_REVISION): la validación puede tardar más de
     10 meses (gases), y sin esto los datos validados tarde nunca llegarían.
  3. Combina: en la meteorología, los valores descargados reemplazan a los
     existentes con misma fecha y hora; en los contaminantes se aplican las
     reglas de "Historia de la validación". Las filas nuevas se agregan.

Para no saturar al SINCA se hace una sola llamada a la vez, con una pausa de
PAUSA segundos entre llamadas (su robots.txt no impone restricciones).

Uso:
    python3 Extractores/Extraer_Datos_SINCA.py                 # actualiza todo
    python3 Extractores/Extraer_Datos_SINCA.py --dias-revision 120
    python3 Extractores/Extraer_Datos_SINCA.py --completo      # re-descarga todo el historial
"""

import argparse
import html
import re
import time
import unicodedata
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

CARPETA_DATOS = Path(__file__).resolve().parent.parent / "Datos" / "Datos_SINCA"
URL_SINCA = "https://sinca.mma.gob.cl"
URL_REGION = URL_SINCA + "/index.php/region/index/id/M"
URL_ESTACION = URL_SINCA + "/index.php/estacion/index/id/{id}"
URL_DESCARGA = (
    URL_SINCA + "/cgi-bin/APUB-MMA/apub.tsindico2.cgi"
    "?outtype=xcl&macro={macropath}//{macro}.ic"
    "&from={desde}&to={hasta}&path=/usr/airviro/data/CONAMA/&lang=esp&rsrc=&macropath="
)
DIAS_REVISION = 60
PAUSA = 5  # segundos mínimos entre llamadas al SINCA
# Las validaciones pendientes se revisan solo desde esta fecha: los registros más antiguos que
# siguen sin validar ya no los validará el SINCA, y revisarlos alargaría cada descarga sin sentido.
INICIO_REVISION = date(2024, 1, 1)

COLUMNAS_FECHA = ["FECHA (YYMMDD)", "HORA (HHMM)"]
ESTADOS = ["Registros validados", "Registros preliminares", "Registros no validados"]
COLUMNA_ANULADOS = "Contaminantes anulados"
NOMBRE_CONTAMINANTE = {"PM25": "MP2.5", "PM10": "MP10", "0002": "NO", "0003": "NO2",
                       "0NOX": "NOx", "0008": "O3", "0004": "CO", "0001": "SO2"}

# código SINCA -> columnas en el CSV.
# Contaminantes (Cal): validados, preliminares, no validados. Meteorología (Met): un valor.
VARIABLES = {
    "PM25": ESTADOS,                                        # µg/m3
    "PM10": [f"PM10 - {e}" for e in ESTADOS],               # µg/m3N
    "0002": [f"NO - {e}" for e in ESTADOS],                 # ppb
    "0003": [f"NO2 - {e}" for e in ESTADOS],                # ppb
    "0NOX": [f"NOx - {e}" for e in ESTADOS],                # ppb
    "0008": [f"O3 - {e}" for e in ESTADOS],                 # ppb
    "0004": [f"CO - {e}" for e in ESTADOS],                 # ppm
    "0001": [f"SO2 - {e}" for e in ESTADOS],                # µg/m3N
    "TEMP": ["Temperatura (C)"],
    "RHUM": ["Humedad relativa (%)"],
    "WSPD": ["Velocidad viento (m/s)"],
    "WDIR": ["Direccion viento (grados)"],
}
COLUMNAS = COLUMNAS_FECHA + [c for columnas in VARIABLES.values() for c in columnas] + [COLUMNA_ANULADOS]

_ultima_llamada = 0.0


def descargar(url: str, intentos: int = 3) -> str:
    global _ultima_llamada
    for intento in range(1, intentos + 1):
        espera = PAUSA - (time.monotonic() - _ultima_llamada)
        if espera > 0:
            time.sleep(espera)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=300) as resp:
                return resp.read().decode("latin-1")
        except OSError as e:
            if intento == intentos:
                raise
            print(f"    Error ({e}), reintentando...")
            time.sleep(5 * intento)
        finally:
            _ultima_llamada = time.monotonic()


def nombre_archivo(nombre: str) -> str:
    """'Parque O'Higgins' -> 'Parque_OHiggins'; 'El Bosque (Acreditada)' -> 'El_Bosque'."""
    nombre = re.sub(r"\(.*?\)", "", nombre)
    nombre = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    nombre = re.sub(r"[^A-Za-z0-9 _]", "", nombre)
    return re.sub(r"[ _]+", "_", nombre.strip())


def normalizar(nombre: str) -> str:
    """'Parque O'Higgins' -> 'parque_ohiggins'; 'El Bosque (Acreditada)' -> 'el_bosque'."""
    return nombre_archivo(nombre).lower()


def a_fecha(yymmdd: str) -> date:
    return datetime.strptime(yymmdd, "%y%m%d").date()


def obtener_ids_estaciones() -> dict:
    """Devuelve {nombre_archivo: id} de las estaciones de la Región Metropolitana."""
    pagina = html.unescape(descargar(URL_REGION))
    ids = {}
    for id_, nombre in re.findall(r"estacion/index/id/(\d+)[^>]*>\s*([^<]*?)\s*<", pagina):
        if nombre:
            ids[nombre_archivo(nombre)] = id_
    if not ids:
        raise RuntimeError("No se encontraron estaciones en la página del SINCA.")
    return ids


def obtener_series(id_estacion: str) -> dict:
    """Devuelve {codigo: {'macropath', 'macro', 'desde', 'hasta'}} con las series horarias de la estación."""
    pagina = html.unescape(descargar(URL_ESTACION.format(id=id_estacion)))
    patron = re.compile(
        r"macropath=(?P<macropath>\./\w+/\w+/(?P<tipo>Cal|Met)/(?P<codigo>\w+))"
        r"&macro=(?P<macro>[^&]+)&from=(?P<desde>\d{6})&to=(?P<hasta>\d{6})"
    )
    series = {}
    for m in patron.finditer(pagina):
        codigo, macro = m["codigo"], m["macro"]
        if codigo not in VARIABLES:
            continue
        if m["tipo"] == "Cal" and macro != f"{codigo}.horario.horario":
            continue  # promedios diarios y muestreos discretos
        if m["tipo"] == "Met":
            if not macro.startswith("horario_"):
                continue
            if codigo == "WDIR":
                macro += "_spec"  # sin "_spec" el SINCA entrega la rosa de los vientos
        serie = {"macropath": m["macropath"], "macro": macro, "desde": m["desde"], "hasta": m["hasta"]}
        # La meteorología puede venir a varias alturas (ej: horario_000 y horario_003);
        # se usa la serie con el registro más reciente.
        anterior = series.get(codigo)
        if anterior is None or (a_fecha(serie["hasta"]), macro) > (a_fecha(anterior["hasta"]), anterior["macro"]):
            series[codigo] = serie
    return series


def leer_archivo(ruta: Path) -> dict:
    """Lee un CSV propio en {(fecha, hora): {columna: valor}}; acepta archivos con solo algunas columnas."""
    filas = {}
    if not ruta.exists():
        return filas
    lineas = ruta.read_text(encoding="latin-1").splitlines()
    if not lineas:
        return filas
    encabezado = lineas[0].rstrip(";").split(";")
    for linea in lineas[1:]:
        valores = linea.strip().rstrip(";").split(";")
        if len(valores) < 2:
            continue
        fila = dict(zip(encabezado, valores))
        filas[(fila[COLUMNAS_FECHA[0]], fila[COLUMNAS_FECHA[1]])] = fila
    return filas


def leer_descarga(texto: str, n_valores: int) -> dict:
    """Convierte el CSV del SINCA en {(fecha, hora): [valores]}."""
    filas = {}
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("FECHA"):
            continue
        partes = linea.split(";")
        if len(partes) < 3 or not re.fullmatch(r"\d{6}", partes[0]):
            continue
        valores = partes[2:2 + n_valores]
        filas[(partes[0], partes[1])] = valores + [""] * (n_valores - len(valores))
    return filas


def clave_orden(clave: tuple) -> tuple:
    # YYMMDD no ordena bien como texto: hay series desde 1997.
    return a_fecha(clave[0]), clave[1]


def anulados(fila: dict) -> set:
    """Contaminantes marcados como anulados en una fila."""
    return {nombre for nombre in fila.get(COLUMNA_ANULADOS, "").split(",") if nombre}


def combinar_contaminante(fila: dict, columnas: list, valores: list, nombre: str) -> bool:
    """
    Aplica a una fila los valores recién descargados de un contaminante, conservando la
    historia de la validación (ver "Historia de la validación" al inicio del archivo).
    `columnas` y `valores` vienen en el orden de ESTADOS: validado, preliminar, no validado.
    Devuelve True si la fila cambió.
    """
    antes = [fila.get(c, "") for c in columnas] + [fila.get(COLUMNA_ANULADOS, "")]
    marcados = anulados(fila)
    publicados = [i for i, valor in enumerate(valores) if valor]
    if publicados:
        vigente = min(publicados)  # estado vigente según el SINCA: el más avanzado con valor
        for i, columna in enumerate(columnas):
            if i < vigente:
                fila[columna] = ""  # el SINCA retrocedió el estado: se borran los más avanzados
            elif valores[i]:
                fila[columna] = valores[i]
            # Estados anteriores al vigente sin valor nuevo: se conserva su último valor publicado.
        marcados.discard(nombre)
    elif any(fila.get(c) for c in columnas):
        marcados.add(nombre)  # el SINCA eliminó un valor que había publicado
    fila[COLUMNA_ANULADOS] = ",".join(sorted(marcados))
    return antes != [fila.get(c, "") for c in columnas] + [fila.get(COLUMNA_ANULADOS, "")]


def actualizar_variable(filas: dict, codigo: str, serie: dict, dias_revision: int, completo: bool) -> bool:
    """Descarga una variable y la mezcla en `filas`. Devuelve True si hubo cambios."""
    columnas = VARIABLES[codigo]
    contaminante = NOMBRE_CONTAMINANTE.get(codigo)  # None en la meteorología
    con_datos = [k for k, fila in filas.items() if any(fila.get(c) for c in columnas)]
    hoy = date.today()
    inicio_sinca = a_fecha(serie["desde"])

    # Series cerradas: el SINCA informa una fecha "hasta" antigua.
    fin_sinca = a_fecha(serie["hasta"])
    activa = fin_sinca >= hoy - timedelta(days=7)
    hasta = hoy if activa else fin_sinca

    if completo or not con_datos:
        desde = inicio_sinca
    else:
        fin_archivo = a_fecha(max(con_datos, key=clave_orden)[0])
        if not activa and fin_archivo >= fin_sinca:
            print(f"    {columnas[0]}: serie cerrada y completa, se omite.")
            return False
        desde = max(fin_archivo - timedelta(days=dias_revision), inicio_sinca)
        if contaminante:
            # También desde el primer registro aún sin validar (y no anulado), para recibir
            # las validaciones tardías.
            sin_validar = [k for k in con_datos
                           if not filas[k].get(columnas[0]) and a_fecha(k[0]) >= INICIO_REVISION
                           and contaminante not in anulados(filas[k])]
            if sin_validar:
                desde = max(min(desde, a_fecha(min(sin_validar, key=clave_orden)[0])), inicio_sinca)

    url = URL_DESCARGA.format(
        macropath=serie["macropath"],
        macro=serie["macro"],
        desde=desde.strftime("%y%m%d"),
        hasta=hasta.strftime("%y%m%d"),
    )
    print(f"    {columnas[0]}: descargando {desde} -> {hasta}")
    nuevas = leer_descarga(descargar(url), len(columnas))
    if not nuevas:
        print("      El SINCA no devolvió datos.")
        return False

    agregadas = cambiadas = 0
    for (fecha, hora), valores in nuevas.items():
        fila = filas.get((fecha, hora))
        nueva = fila is None
        if nueva:
            fila = filas[(fecha, hora)] = {COLUMNAS_FECHA[0]: fecha, COLUMNAS_FECHA[1]: hora}
            agregadas += 1
        if contaminante:
            cambio = combinar_contaminante(fila, columnas, valores, contaminante)
        else:
            cambio = any(fila.get(c, "") != v for c, v in zip(columnas, valores))
            fila.update(zip(columnas, valores))
        cambiadas += cambio and not nueva
    print(f"      {agregadas} filas nuevas, {cambiadas} filas actualizadas")
    return True


def actualizar_archivo(ruta: Path, series: dict, dias_revision: int, completo: bool) -> None:
    print(f"  {ruta.name}")
    filas = leer_archivo(ruta)
    hubo_cambios = False
    for codigo in VARIABLES:
        if codigo not in series:
            continue  # la estación no mide esta variable
        try:
            hubo_cambios |= actualizar_variable(filas, codigo, series[codigo], dias_revision, completo)
        except Exception as e:  # que una variable con problemas no detenga al resto
            print(f"      ERROR en {VARIABLES[codigo][0]}: {e}")
    if not hubo_cambios:
        return
    guardar_archivo(ruta, filas)


def guardar_archivo(ruta: Path, filas: dict) -> None:
    """Escribe el CSV de la estación ordenado por fecha y hora (primero en .tmp, luego lo reemplaza)."""
    claves = sorted(filas, key=clave_orden)
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(
        ";".join(COLUMNAS) + ";\n"
        + "\n".join(";".join(filas[k].get(c, "") for c in COLUMNAS) + ";" for k in claves)
        + "\n",
        encoding="latin-1",
    )
    temporal.replace(ruta)
    print(f"    Guardado (hasta {claves[-1][0]})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dias-revision", type=int, default=DIAS_REVISION,
                        help=f"días hacia atrás que se vuelven a descargar (por defecto {DIAS_REVISION})")
    parser.add_argument("--completo", action="store_true",
                        help="re-descarga todo el historial de cada estación")
    args = parser.parse_args()

    print("Obteniendo estaciones desde el SINCA...")
    ids = obtener_ids_estaciones()

    # Las estaciones sin archivo se crean descargando todo su historial.
    CARPETA_DATOS.mkdir(parents=True, exist_ok=True)
    existentes = {normalizar(r.stem): r for r in CARPETA_DATOS.glob("*.csv")}
    for nombre, id_estacion in sorted(ids.items()):
        ruta = existentes.pop(normalizar(nombre), CARPETA_DATOS / f"{nombre}.csv")
        try:
            series = obtener_series(id_estacion)
            if "PM25" not in series:
                print(f"  {nombre}: no mide MP2.5, se omite.")
                continue
            actualizar_archivo(ruta, series, args.dias_revision, args.completo)
        except Exception as e:  # que una estación con problemas no detenga al resto
            print(f"    ERROR en {ruta.name}: {e}")

    for ruta in existentes.values():
        print(f"  {ruta.name}: estación no encontrada en el SINCA, se omite.")


if __name__ == "__main__":
    main()
