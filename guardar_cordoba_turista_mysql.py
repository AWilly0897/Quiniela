import json
import re
import mysql.connector

from pathlib import Path
from datetime import datetime

from config import HOST, PORT, USER, PASSWORD, DATABASE


# ==========================================
# CONFIGURACION
# ==========================================

CARPETA = Path(__file__).resolve().parent

ARCHIVO_HISTORIAL = CARPETA / "cordoba_turista_historial.json"

TABLA = "cordoba_turista"


# ==========================================
# VALIDAR SORTEO
# ==========================================

def validar_sorteo(sorteo):

    if not isinstance(sorteo, dict):
        return False

    if sorteo.get("turno") != "TURISTA":
        return False

    fecha = sorteo.get("fecha")

    try:
        datetime.strptime(fecha, "%Y-%m-%d")
    except (ValueError, TypeError):
        return False

    numeros = sorteo.get("numeros")

    if not isinstance(numeros, list):
        return False

    if len(numeros) != 20:
        return False

    for numero in numeros:

        if not isinstance(numero, str):
            return False

        if not re.fullmatch(r"\d{4}", numero):
            return False

    return True


# ==========================================
# CARGAR HISTORIAL
# ==========================================

def cargar_historial():

    if not ARCHIVO_HISTORIAL.is_file():
        raise FileNotFoundError(
            f"No existe {ARCHIVO_HISTORIAL.name}"
        )

    with ARCHIVO_HISTORIAL.open(
        "r",
        encoding="utf-8"
    ) as archivo:

        historial = json.load(archivo)

    if not isinstance(historial, list):
        raise ValueError(
            "El historial debe contener una lista."
        )

    return historial


# ==========================================
# GUARDAR EN MYSQL
# ==========================================

def guardar_mysql():

    print("=" * 55)
    print("CARGADOR MYSQL - CORDOBA LA TURISTA")
    print("=" * 55)

    historial = cargar_historial()

    sorteos = {}

    for sorteo in historial:

        if not validar_sorteo(sorteo):
            raise ValueError(
                f"Sorteo invalido: {sorteo}"
            )

        fecha = sorteo["fecha"]

        if fecha in sorteos:
            raise ValueError(
                f"Fecha duplicada en historial: {fecha}"
            )

        sorteos[fecha] = sorteo["numeros"]

    if not sorteos:
        print("No hay sorteos para cargar.")
        return

    conexion = mysql.connector.connect(
        host=HOST,
        port=PORT,
        user=USER,
        password=PASSWORD,
        database=DATABASE
    )

    cursor = conexion.cursor()

    registros = 0

    try:

        conexion.start_transaction()

        for fecha, numeros in sorted(sorteos.items()):

            for posicion, numero in enumerate(
                numeros,
                start=1
            ):

                cursor.execute(
                    """
                    INSERT INTO cordoba_turista
                    (fecha, turno, posicion, numero)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        numero = VALUES(numero)
                    """,
                    (
                        fecha,
                        "TURISTA",
                        posicion,
                        numero
                    )
                )

                registros += 1

            print(
                f"{fecha}: 20 numeros procesados"
            )

        conexion.commit()

        print("\nCARGA FINALIZADA")
        print("Sorteos:", len(sorteos))
        print("Registros procesados:", registros)

    except Exception:

        conexion.rollback()
        print("ERROR: operacion cancelada.")
        raise

    finally:

        cursor.close()
        conexion.close()


# ==========================================
# INICIO
# ==========================================

if __name__ == "__main__":

    guardar_mysql()