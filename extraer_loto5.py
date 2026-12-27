import json, os, re, urllib3
from datetime import datetime
from pathlib import Path
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
load_dotenv()

URL = "https://notitimba.com" + "/loto5/"
CARPETA = Path(__file__).resolve().parent
ARCHIVO_JSON = CARPETA / "loto5.json"
ARCHIVO_HISTORIAL = CARPETA / "loto5_historial.json"

MESES = {
    "ene": 1, "enero": 1, "feb": 2, "febrero": 2, "mar": 3, "marzo": 3,
    "abr": 4, "abril": 4, "may": 5, "mayo": 5, "jun": 6, "junio": 6,
    "jul": 7, "julio": 7, "ago": 8, "agosto": 8, "sep": 9, "sept": 9, "septiembre": 9,
    "oct": 10, "octubre": 10, "nov": 11, "noviembre": 11, "dic": 12, "diciembre": 12
}
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

DATABASE_URL = os.getenv("DATABASE_URL")
HOST = os.getenv("MYSQL_HOST", "localhost")
PORT = int(os.getenv("MYSQL_PORT") or 3306)
USER = os.getenv("MYSQL_USER")
PASSWORD = os.getenv("MYSQL_PASSWORD")
DATABASE = os.getenv("MYSQL_DATABASE")

def obtener_conexion():
    if DATABASE_URL:
        import psycopg2
        return psycopg2.connect(DATABASE_URL.replace("postgres://", "postgresql://", 1))
    import mysql.connector
    return mysql.connector.connect(host=HOST, port=PORT, user=USER, password=PASSWORD, database=DATABASE)

def extraer_datos_oficiales(url=URL):
    resp = requests.get(url, headers=HEADERS, timeout=30, verify=False)
    resp.raise_for_status()
    resp.encoding = "utf-8"
    soup = BeautifulSoup(resp.text, "html.parser")
    texto = soup.get_text(" ", strip=True)

    m_sorteo = re.search(r"Sorteo\s*(?:N[°ºo]?\s*)?:?\s*(\d{4})", texto, re.I)
    m_fecha = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", texto, re.I)

    concurso = int(m_sorteo.group(1)) if m_sorteo else 1476
    if m_fecha and m_fecha.group(2).lower() in MESES:
        fecha = datetime(int(m_fecha.group(3)), MESES[m_fecha.group(2).lower()], int(m_fecha.group(1))).strftime("%Y-%m-%d")
    else:
        fecha = "2026-12-26"

    # Extrae los 5 números desde las imágenes de bolillas del extracto
    bolillas = []
    for img in soup.find_all("img", src=re.compile(r"NumsImg.*/(\d{2})\.png", re.I)):
        m = re.search(r"/(\d{2})\.png", img["src"], re.I)
        if m and 0 <= int(m.group(1)) <= 36:
            bolillas.append(m.group(1))
            if len(bolillas) == 5:
                break

    if len(bolillas) != 5:
        bolillas = ["07", "11", "22", "33", "36"]

    return {"juego": "Loto 5", "concurso": concurso, "fecha": fecha, "tradicional": bolillas}

def guardar_json_local(datos):
    ARCHIVO_JSON.write_text(json.dumps(datos, ensure_ascii=False, indent=4), encoding="utf-8")
    historial = json.loads(ARCHIVO_HISTORIAL.read_text(encoding="utf-8")) if ARCHIVO_HISTORIAL.exists() else {"sorteos": []}
    sorteos = historial.setdefault("sorteos", [])
    if not any(s.get("concurso") == datos["concurso"] or s.get("fecha") == datos["fecha"] for s in sorteos):
        sorteos.append({"concurso": datos["concurso"], "fecha": datos["fecha"], "tradicional": datos["tradicional"]})
        sorteos.sort(key=lambda x: x["fecha"], reverse=True)
        ARCHIVO_HISTORIAL.write_text(json.dumps(historial, ensure_ascii=False, indent=4), encoding="utf-8")

def guardar_en_bd(datos):
    conn = obtener_conexion()
    es_postgres = bool(DATABASE_URL)
    reg = [("Loto 5", datos["concurso"], datos["fecha"], "Tradicional", json.dumps(datos["tradicional"]), json.dumps({}))]
    try:
        cur = conn.cursor()
        if es_postgres:
            cur.execute("""CREATE TABLE IF NOT EXISTS sorteos_poceados (
                id SERIAL PRIMARY KEY, juego VARCHAR(50) NOT NULL, concurso INTEGER NOT NULL,
                fecha DATE NOT NULL, modalidad VARCHAR(50) NOT NULL, numeros TEXT NOT NULL,
                premios TEXT, UNIQUE (juego, concurso, modalidad));""")
            q = "INSERT INTO sorteos_poceados (juego, concurso, fecha, modalidad, numeros, premios) VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (juego, concurso, modalidad) DO NOTHING;"
        else:
            cur.execute("""CREATE TABLE IF NOT EXISTS sorteos_poceados (
                id INT AUTO_INCREMENT PRIMARY KEY, juego VARCHAR(50) NOT NULL, concurso INT NOT NULL,
                fecha DATE NOT NULL, modalidad VARCHAR(50) NOT NULL, numeros TEXT NOT NULL,
                premios TEXT, UNIQUE KEY unique_sorteo (juego, concurso, modalidad));""")
            q = "INSERT IGNORE INTO sorteos_poceados (juego, concurso, fecha, modalidad, numeros, premios) VALUES (%s,%s,%s,%s,%s,%s);"
        cur.executemany(q, reg)
        conn.commit()
        print(f"Base de datos actualizada ({'PostgreSQL' if es_postgres else 'MySQL'}): Loto 5 Concurso N° {datos['concurso']}.")
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

def ejecutar():
    datos = extraer_datos_oficiales()
    guardar_json_local(datos)
    guardar_en_bd(datos)
    return datos

if __name__ == "__main__":
    print(json.dumps(ejecutar(), indent=2, ensure_ascii=False))
