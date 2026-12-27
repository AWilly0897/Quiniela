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

URL = "https://cas.gob.ar/juegos/sorteos/resultados?juego=loto"
CARPETA = Path(__file__).resolve().parent

ARCHIVO_JSON = CARPETA / "loto.json"
ARCHIVO_HISTORIAL = CARPETA / "loto_historial.json"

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
# EXTRACCION OFICIAL LOTO PLUS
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

    # 2. Extraer Concurso
    match_concurso = re.search(r"Sorteo\s*N[°º]\s*(\d+)", texto, re.IGNORECASE)
    concurso = int(match_concurso.group(1)) if match_concurso else None

    # 3. Extraer cada modalidad por su nombre exacto
    def buscar_modalidad(etiqueta):
        patron = rf"{etiqueta}\s+(?:Sorteo\s*N[°º]\s*\d+\s+)?((?:\d{{2}}\s+){{5}}\d{{2}})"
        m = re.search(patron, texto, re.IGNORECASE)
        if not m:
            raise ValueError(f"No se encontró la modalidad '{etiqueta}' en Loto Plus.")
        nums = m.group(1).split()
        if len(set(nums)) != 6 or not all(0 <= int(n) <= 45 for n in nums):
            raise ValueError(f"Números inválidos en {etiqueta}: {nums}")
        return nums

    tradicional = buscar_modalidad("Tradicional")
    match_mod = buscar_modalidad("Match")
    desquite = buscar_modalidad("Desquite")
    sale_o_sale = buscar_modalidad(r"Sale\s+o\s+Sale")

    # 4. Extraer Número Plus (0 al 9)
    match_plus = re.search(r"Plus\s*(?:N[°º]|\:|\-)?\s*(\d{1,2})\b", texto, re.IGNORECASE)
    numero_plus = match_plus.group(1).zfill(2) if match_plus else None

    if not all([concurso, fecha]):
        raise ValueError("No se pudo extraer el número de concurso o la fecha del Loto Plus.")

    return {
        "juego": "Loto Plus",
        "concurso": concurso,
        "fecha": fecha,
        "numero_plus": numero_plus,
        "tradicional": tradicional,
        "match": match_mod,
        "desquite": desquite,
        "sale_o_sale": sale_o_sale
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
            "numero_plus": datos["numero_plus"],
            "tradicional": datos["tradicional"],
            "match": datos["match"],
            "desquite": datos["desquite"],
            "sale_o_sale": datos["sale_o_sale"]
        })
        sorteos.sort(key=lambda x: x["fecha"], reverse=True)
        ARCHIVO_HISTORIAL.write_text(json.dumps(historial, ensure_ascii=False, indent=4), encoding="utf-8")

def guardar_en_bd(datos):
    conn = obtener_conexion()
    es_postgres = bool(DATABASE_URL)
    extra_plus = json.dumps({"numero_plus": datos["numero_plus"]}) if datos["numero_plus"] else json.dumps({})

    registros = [
        ("Loto Plus", datos["concurso"], datos["fecha"], "Tradicional", json.dumps(datos["tradicional"]), extra_plus),
        ("Loto Plus", datos["concurso"], datos["fecha"], "Match", json.dumps(datos["match"]), extra_plus),
        ("Loto Plus", datos["concurso"], datos["fecha"], "Desquite", json.dumps(datos["desquite"]), extra_plus),
        ("Loto Plus", datos["concurso"], datos["fecha"], "Sale o Sale", json.dumps(datos["sale_o_sale"]), extra_plus)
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
        print(f"Base de datos actualizada ({'PostgreSQL' if es_postgres else 'MySQL'}): Loto Plus Concurso N° {datos['concurso']}.")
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
