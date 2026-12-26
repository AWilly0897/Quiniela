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

URL = "https://cas.gob.ar/juegos/sorteos/resultados?juego=quini6"
CARPETA = Path(__file__).resolve().parent

ARCHIVO_JSON = CARPETA / "quini6.json"
ARCHIVO_HISTORIAL = CARPETA / "quini6_historial.json"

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
# EXTRACCION OFICIAL QUINI 6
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

    # 2. Extraer Concurso y las 4 modalidades (6 números cada una del 00 al 45)
    patron_sorteos = r"Sorteo\s*N[°º]\s*(\d+)\s+((?:\d{2}\s+){5}\d{2})"
    bloques = re.findall(patron_sorteos, texto, re.IGNORECASE)

    if len(bloques) < 4:
        raise ValueError(f"Se esperaban al menos 4 bloques de números, se encontraron {len(bloques)}.")

    concurso = int(bloques[0][0])
    modalidades_raw = [bloques[i][1].split() for i in range(4)]

    # Validar que cada modalidad tenga 6 números distintos entre 00 y 45
    for nums in modalidades_raw:
        if len(set(nums)) != 6 or not all(0 <= int(n) <= 45 for n in nums):
            raise ValueError(f"Números inválidos detectados en Quini 6: {nums}")

    tradicional, segunda, revancha, siempre_sale = modalidades_raw

    # 3. Calcular Pozo Extra (números únicos de Tradicional + Segunda + Revancha)
    pozo_extra = sorted(list(set(tradicional + segunda + revancha)), key=lambda x: int(x))

    if not all([concurso, fecha]):
        raise ValueError("No se pudo extraer el número de concurso o la fecha del Quini 6.")

    return {
        "juego": "Quini 6",
        "concurso": concurso,
        "fecha": fecha,
        "tradicional": tradicional,
        "segunda": segunda,
        "revancha": revancha,
        "siempre_sale": siempre_sale,
        "pozo_extra": pozo_extra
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
            "segunda": datos["segunda"],
            "revancha": datos["revancha"],
            "siempre_sale": datos["siempre_sale"],
            "pozo_extra": datos["pozo_extra"]
        })
        sorteos.sort(key=lambda x: x["fecha"], reverse=True)
        ARCHIVO_HISTORIAL.write_text(json.dumps(historial, ensure_ascii=False, indent=4), encoding="utf-8")

def guardar_en_bd(datos):
    conn = obtener_conexion()
    es_postgres = bool(DATABASE_URL)

    registros = [
        ("Quini 6", datos["concurso"], datos["fecha"], "Tradicional", json.dumps(datos["tradicional"]), json.dumps({})),
        ("Quini 6", datos["concurso"], datos["fecha"], "Segunda Vuelta", json.dumps(datos["segunda"]), json.dumps({})),
        ("Quini 6", datos["concurso"], datos["fecha"], "Revancha", json.dumps(datos["revancha"]), json.dumps({})),
        ("Quini 6", datos["concurso"], datos["fecha"], "Siempre Sale", json.dumps(datos["siempre_sale"]), json.dumps({})),
        ("Quini 6", datos["concurso"], datos["fecha"], "Pozo Extra", json.dumps(datos["pozo_extra"]), json.dumps({}))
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
        print(f"Base de datos actualizada ({'PostgreSQL' if es_postgres else 'MySQL'}): Quini 6 Concurso N° {datos['concurso']}.")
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
