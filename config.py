from dotenv import load_dotenv
import os
import mysql.connector

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

HOST = os.getenv("MYSQL_HOST", "localhost")
PORT = int(os.getenv("MYSQL_PORT") or 3306)
USER = os.getenv("MYSQL_USER")
PASSWORD = os.getenv("MYSQL_PASSWORD")
DATABASE = os.getenv("MYSQL_DATABASE")

def obtener_conexion():
    if DATABASE_URL:
        import psycopg2
        # Render a veces entrega la URL empezando con postgres:// y psycopg2 prefiere postgresql://
        url = DATABASE_URL.replace("postgres://", "postgresql://", 1)
        return psycopg2.connect(url)
    else:
        return mysql.connector.connect(
            host=HOST,
            port=PORT,
            user=USER,
            password=PASSWORD,
            database=DATABASE
        )
