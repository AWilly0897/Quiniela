import json
import os
import re
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

# ==========================================
# CONFIGURACION DE ARCHIVOS Y URL
# ==========================================

URL = "https://cas.gob.ar/juegos/sorteos/resultados?juego=brinco"
CARPETA = Path(__file__).resolve().parent

ARCHIVO_JSON = CARPETA / "brinco.json"
ARCHIVO_HISTORIAL = CARPETA / "brinco_historial.json"

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4,
    "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
    "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12
}

# ==========================================
# CONEXION A BASE DE DATOS (POSTGRES / MYSQL)
# ==========================================

DATABASE_URL = os.getenv("DATABASE_URL")
HOST = os.getenv("MYSQL_HOST", "localhost")
PORT = int(os.getenv("MYSQL_PORT") or 3306)
USER = os.getenv("MYSQL_USER")
PASSWORD = os.getenv("MYSQL_PASSWORD")
DATABASE = os.getenv("MYSQL_DATABASE")

def obtener_conexion():
    if DATABASE_URL:
        import psycopg2
        url = DATABASE_URL.replace("postgres://", "postgresql://", 1)
        return psycopg2.connect(url)
    else:
        import mysql.connector
        return mysql.connector.connect(
            host=HOST,
            port=PORT,
            user=USER,
            password=PASSWORD,
            database=DATABASE
        )

# ==========================================
# EXTRACCION OFICIAL BRINCO
# ==========================================

def extraer_datos_oficiales(url=URL):
    respuesta = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    respuesta.raise_for_status()

    soup = BeautifulSoup(respuesta.text, "html.parser")
    texto = soup.get_text(separator=" ", strip=True)

    # 1. Extraer Fecha
    patron_fecha = (
        r"(?:Lunes|Martes|Miércoles|Miercoles|Jueves|Viernes|Sábado|Sabado|Domingo)\s+"
        r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})"
    )
    match_fecha = re.search(patron_fecha, texto, re.IGNORECASE)
    fecha = None
    if match_fecha:
        dia = int(match_fecha.group(1))
        mes = MESES.get(match_fecha.group(2).lower())
        anio = int(match_fecha.group(3))
        if mes:
            fecha = datetime(anio, mes, dia).strftime("%Y-%m-%d")

    # 2. Extraer Concurso y los 6 números de Brinco Tradicional y Brinco Junior (00 al 39)
    patron_sorteos = r"Sorteo\s*N[°º]\s*(\d+)\s+((?:\d{2}\s+){5}\d{2})"
    bloques = re.findall(patron_sorteos, texto, re.IGNORECASE)

    if len(bloques) < 2:
        raise ValueError(f"Se esperaban al menos 2 bloques de números para Brinco, se encontraron {len(bloques)}.")

    concurso = int(bloques[0][0])
    tradicional = bloques[0][1].split()
    junior = bloques[1][1].split()

    for nums in (tradicional, junior):
        if len(set(nums)) != 6 or not all(0 <= int(n) <= 39 for n in nums):
            raise ValueError(f"Números inválidos detectados en Brinco: {nums}")

    if not all([concurso, fecha]):
        raise ValueError("No se pudo extraer el número de concurso o la fecha del Brinco.")

    return {
        "juego": "Brinco",
        "concurso": concurso,
        "fecha": fecha,
        "tradicional": tradicional,
        "junior": junior
    }

# ==========================================
# GUARDADO EN JSON Y BASE DE DATOS
# ==========================================

def guardar_json_local(datos):
    ARCHIVO_JSON.write_text(json.dumps(datos, ensure_ascii=False, indent=4), encoding="utf-8")

    if ARCHIVO_HISTORIAL.exists():
        historial = json.loads(ARCHIVO_HISTORIAL.read_text(encoding="utf-8"))
    else:
        historial = {"sorteos": []}

    sorteos = historial.setdefault("sorteos", [])
    existe = any(s.get("concurso") == datos["concurso"] or s.get("fecha") == datos["fecha"] for s in sorteos)

    if not existe:
        sorteos.append({
            "concurso": datos["concurso"],
            "fecha": datos["fecha"],
            "tradicional": datos["tradicional"],
            "junior": datos["junior"]
        })
        sorteos.sort(key=lambda x: x["fecha"], reverse=True)
        ARCHIVO_HISTORIAL.write_text(json.dumps(historial, ensure_ascii=False, indent=4), encoding="utf-8")

def guardar_en_bd(datos):
    conn = obtener_conexion()
    es_postgres = bool(DATABASE_URL)

    registros = [
        ("Brinco", datos["concurso"], datos["fecha"], "Tradicional", json.dumps(datos["tradicional"]), json.dumps({})),
        ("Brinco", datos["concurso"], datos["fecha"], "Junior Siempre Sale", json.dumps(datos["junior"]), json.dumps({}))
    ]

    try:
        cursor = conn.cursor()

        if es_postgres:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sorteos_poceados (
                    id SERIAL PRIMARY KEY,
                    juego VARCHAR(50) NOT NULL,
                    concurso INTEGER NOT NULL,
                    fecha DATE NOT NULL,
                    modalidad VARCHAR(50) NOT NULL,
                    numeros TEXT NOT NULL,
                    premios TEXT,
                    UNIQUE (juego, concurso, modalidad)
                );
            """)
            query = """
                INSERT INTO sorteos_poceados (juego, concurso, fecha, modalidad, numeros, premios)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (juego, concurso, modalidad) DO NOTHING;
            """
        else:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sorteos_poceados (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    juego VARCHAR(50) NOT NULL,
                    concurso INT NOT NULL,
                    fecha DATE NOT NULL,
                    modalidad VARCHAR(50) NOT NULL,
                    numeros TEXT NOT NULL,
                    premios TEXT,
                    UNIQUE KEY unique_sorteo (juego, concurso, modalidad)
                );
            """)
            query = """
                INSERT IGNORE INTO sorteos_poceados (juego, concurso, fecha, modalidad, numeros, premios)
                VALUES (%s, %s, %s, %s, %s, %s);
            """

        cursor.executemany(query, registros)
        conn.commit()
        print(f"Base de datos actualizada ({'PostgreSQL' if es_postgres else 'MySQL'}): Brinco Concurso N° {datos['concurso']}.")
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()

# ==========================================
# PUNTO DE ENTRADA DEL MODULO
# ==========================================

def ejecutar():
    datos = extraer_datos_oficiales()
    guardar_json_local(datos)
    guardar_en_bd(datos)
    return datos

if __name__ == "__main__":
    resultado = ejecutar()
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
