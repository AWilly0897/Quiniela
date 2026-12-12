from datos_provincia import PROVINCIA
import mysql.connector

from dotenv import load_dotenv
import os

load_dotenv()

HOST = os.getenv("MYSQL_HOST")
PORT = int(os.getenv("MYSQL_PORT"))
USER = os.getenv("MYSQL_USER")
PASSWORD = os.getenv("MYSQL_PASSWORD")
DATABASE = os.getenv("MYSQL_DATABASE")

# CONEXION
conexion = mysql.connector.connect(
    host=HOST,
    port=PORT,
    user=USER,
    password=PASSWORD,
    database=DATABASE
)

cursor = conexion.cursor()

registros = 0

for fecha, turnos in PROVINCIA.items():

    for turno, numeros in turnos.items():

        for posicion, numero in enumerate(numeros, start=1):

            cursor.execute("""
                SELECT id
                FROM provincia
                WHERE fecha=%s
                AND turno=%s
                AND posicion=%s
            """, (fecha, turno, posicion))

            existe = cursor.fetchone()

            if existe:
                continue

            cursor.execute("""
                INSERT INTO provincia
                (fecha, turno, posicion, numero)
                VALUES (%s,%s,%s,%s)
            """, (fecha, turno, posicion, numero))

            registros += 1

conexion.commit()

cursor.close()
conexion.close()

print(f"Registros cargados: {registros}")