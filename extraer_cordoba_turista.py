import json
import re
import time
import requests

from datetime import datetime, date, timedelta
from pathlib import Path
from bs4 import BeautifulSoup


# =====================================================
# CONFIGURACION
# =====================================================

CARPETA = Path(__file__).resolve().parent

BASE_URL = "https://quesalio.com.ar/quiniela/cordoba"

FECHA_INICIO = date(2026, 12, 14)

ARCHIVO_ACTUAL = CARPETA / "cordoba_turista.json"

ARCHIVO_HISTORIAL = CARPETA / "cordoba_turista_historial.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


# =====================================================
# EXTRAER UN SORTEO POR FECHA
# =====================================================

def extraer_fecha(fecha):

    fecha_texto = fecha.strftime("%Y-%m-%d")

    url = f"{BASE_URL}/{fecha_texto}"

    respuesta = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    respuesta.raise_for_status()

    soup = BeautifulSoup(
        respuesta.text,
        "html.parser"
    )

    texto = soup.get_text(" ", strip=True)

    # Buscar exclusivamente los 20 premios de La Turista
    patron = (
        r"Los 20 n[uú]meros de la Quiniela de C[oó]rdoba,"
        r"\s*La Turista\s*"
        r"Pos\.\s*N[uú]mero\s*Pos\.\s*N[uú]mero\s*"
        r"((?:\d{1,2}\s+\d{4}\s*){20})"
    )

    coincidencia = re.search(
        patron,
        texto,
        re.IGNORECASE
    )

    if not coincidencia:
        return None

    bloque = coincidencia.group(1)

    pares = re.findall(
        r"(\d{1,2})\s+(\d{4})",
        bloque
    )

    if len(pares) != 20:
        return None

    premios = {}

    for posicion, numero in pares:

        posicion = int(posicion)

        if posicion in premios:
            return None

        if not 1 <= posicion <= 20:
            return None

        premios[posicion] = numero

    if len(premios) != 20:
        return None

    numeros = [
        premios[posicion]
        for posicion in range(1, 21)
    ]

    return {
        "juego": "Cordoba Turista",
        "fecha": fecha_texto,
        "turno": "TURISTA",
        "numeros": numeros
    }


# =====================================================
# GUARDAR JSON SEGURO
# =====================================================

def guardar_json(ruta, datos):

    temporal = ruta.with_suffix(".json.tmp")

    with open(
        temporal,
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            datos,
            archivo,
            ensure_ascii=False,
            indent=4
        )

    temporal.replace(ruta)


# =====================================================
# CARGAR HISTORIAL EXISTENTE
# =====================================================

def cargar_historial():

    if not ARCHIVO_HISTORIAL.exists():
        return []

    with open(
        ARCHIVO_HISTORIAL,
        "r",
        encoding="utf-8"
    ) as archivo:

        datos = json.load(archivo)

    if not isinstance(datos, list):
        raise ValueError(
            "El historial debe ser una lista."
        )

    return datos


# =====================================================
# ACTUALIZAR HISTORIAL
# =====================================================

def actualizar_historial():

    print("=" * 60)
    print("EXTRACTOR CORDOBA LA TURISTA")
    print("=" * 60)

    historial = cargar_historial()

    fechas_guardadas = {
        sorteo["fecha"]
        for sorteo in historial
    }

    fecha_actual = FECHA_INICIO

    hoy = date.today()

    nuevos = 0

    ultimo_sorteo = None

    while fecha_actual <= hoy:

        fecha_texto = fecha_actual.strftime("%Y-%m-%d")

        print(f"Consultando: {fecha_texto}")

        if fecha_texto in fechas_guardadas:

            print("Ya existe en el historial.")

            fecha_actual += timedelta(days=1)
            continue

        try:

            datos = extraer_fecha(fecha_actual)

            if datos:

                historial.append(datos)

                fechas_guardadas.add(
                    fecha_texto
                )

                ultimo_sorteo = datos

                nuevos += 1

                print(
                    "TURISTA:",
                    datos["numeros"]
                )

            else:

                print("Sin sorteo disponible.")

        except Exception as error:

            print(
                f"Error consultando {fecha_texto}: {error}"
            )

        fecha_actual += timedelta(days=1)

        time.sleep(0.5)

    # Ordenar historial
    historial.sort(
        key=lambda x: x["fecha"]
    )

    # Guardar historial
    guardar_json(
        ARCHIVO_HISTORIAL,
        historial
    )

    # Guardar el sorteo mas reciente
    if historial:

        ultimo_sorteo = historial[-1]

        guardar_json(
            ARCHIVO_ACTUAL,
            ultimo_sorteo
        )

    print("\n" + "=" * 60)

    print("EXTRACCION FINALIZADA")

    print("Sorteos nuevos:", nuevos)

    print("Total historial:", len(historial))

    print("=" * 60)


# =====================================================
# INICIO
# =====================================================

if __name__ == "__main__":

    actualizar_historial()