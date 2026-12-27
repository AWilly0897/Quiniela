import json, os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

CARPETA = Path(__file__).resolve().parent
ARCHIVO_CIUDAD = CARPETA / "ciudad.json"
ARCHIVO_JSON = CARPETA / "poceada.json"
ARCHIVO_HISTORIAL = CARPETA / "poceada_historial.json"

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

def generar_desde_ciudad():
    if not ARCHIVO_CIUDAD.exists():
        raise FileNotFoundError("No existe ciudad.json")
    ciudad = json.loads(ARCHIVO_CIUDAD.read_text(encoding="utf-8"))
    nocturna = ciudad.get("NOCTURNA", [])
    fecha = ciudad.get("fecha")
    if len(nocturna) < 20 or not fecha:
        raise ValueError("ciudad.json no tiene completa la NOCTURNA.")

    # Últimas 2 cifras de cada premio de Ciudad Nocturna, manteniendo orden y sin duplicados
    numeros = []
    for n in nocturna:
        decena = n[-2:]
        if decena not in numeros:
            numeros.append(decena)

    # Concurso incremental basado en el historial local (arranca en 9806 para el 2026-12-26)
    concurso = 9806
    if ARCHIVO_HISTORIAL.exists():
        hist = json.loads(ARCHIVO_HISTORIAL.read_text(encoding="utf-8")).get("sorteos", [])
        for s in hist:
            if s.get("fecha") == fecha:
                concurso = s["concurso"]
                break
        else:
            if hist:
                concurso = max(s["concurso"] for s in hist) + 1

    return {"juego": "Quiniela Poceada", "concurso": concurso, "fecha": fecha, "numeros": numeros}

def guardar_json_local(datos):
    ARCHIVO_JSON.write_text(json.dumps(datos, ensure_ascii=False, indent=4), encoding="utf-8")
    historial = json.loads(ARCHIVO_HISTORIAL.read_text(encoding="utf-8")) if ARCHIVO_HISTORIAL.exists() else {"sorteos": []}
    sorteos = historial.setdefault("sorteos", [])
    if not any(s.get("concurso") == datos["concurso"] or s.get("fecha") == datos["fecha"] for s in sorteos):
        sorteos.append({"concurso": datos["concurso"], "fecha": datos["fecha"], "numeros": datos["numeros"]})
        sorteos.sort(key=lambda x: x["fecha"], reverse=True)
        ARCHIVO_HISTORIAL.write_text(json.dumps(historial, ensure_ascii=False, indent=4), encoding="utf-8")

def guardar_en_bd(datos):
    conn = obtener_conexion()
    es_postgres = bool(DATABASE_URL)
    reg = [("Quiniela Poceada", datos["concurso"], datos["fecha"], "Tradicional", json.dumps(datos["numeros"]), json.dumps({}))]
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
        print(f"Base de datos actualizada ({'PostgreSQL' if es_postgres else 'MySQL'}): Quiniela Poceada Concurso N° {datos['concurso']}.")
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

def ejecutar():
    datos = generar_desde_ciudad()
    guardar_json_local(datos)
    guardar_en_bd(datos)
    return datos

if __name__ == "__main__":
    print(json.dumps(ejecutar(), indent=2, ensure_ascii=False))
