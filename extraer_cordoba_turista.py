import json
import os
import re
from datetime import datetime, date, timedelta
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

# ==========================================
# CONFIGURACIÓN
# ==========================================

URL = "https://loteriacordoba.com.ar/juegos/turista/resultados"
CARPETA = Path(__file__).resolve().parent

ARCHIVO_JSON = CARPETA / "cordoba_turista.json"
ARCHIVO_HISTORIAL = CARPETA / "cordoba_turista_historial.json"

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4,
    "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
    "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12
}

# ==========================================
# EXTRAER UNA FECHA ESPECÍFICA
# ==========================================

def extraer_fecha(fecha_dt):
    fecha_str = fecha_dt.strftime("%Y-%m-%d")

    respuesta = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    respuesta.raise_for_status()

    soup = BeautifulSoup(respuesta.text, "html.parser")
    texto = soup.get_text(separator=" ", strip=True)

    # Buscar fecha en formato: "Martes 28 de Enero de 2025"
    patron_fecha = (
        r"(?:Lunes|Martes|Miércoles|Miercoles|Jueves|Viernes|Sábado|Sabado|Domingo)\s+"
        r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})"
    )
    match_fecha = re.search(patron_fecha, texto, re.IGNORECASE)

    if not match_fecha:
        return None

    dia = int(match_fecha.group(1))
    mes = MESES.get(match_fecha.group(2).lower())
    anio = int(match_fecha.group(3))

    fecha_encontrada = datetime(anio, mes, dia).strftime("%Y-%m-%d")

    if fecha_encontrada != fecha_str:
        return None

    # Extraer los 20 números del Turista
    numeros = re.findall(r"\b\d{2}\b", texto)

    if len(numeros) < 20:
        return None

    numeros = numeros[:20]

    return {
        "fecha": fecha_str,
        "numeros": numeros
    }

# ==========================================
# GUARDAR JSON
# ==========================================

def guardar_json(archivo, datos):
    archivo.write_text(json.dumps(datos, ensure_ascii=False, indent=4), encoding="utf-8")

# ==========================================
# ACTUALIZAR HISTORIAL COMPLETO
# ==========================================

def actualizar_historial():
    hoy = date.today()
    fecha_inicio = date(2024, 1, 1)

    if ARCHIVO_HISTORIAL.exists():
        historial = json.loads(ARCHIVO_HISTORIAL.read_text(encoding="utf-8"))
    else:
        historial = []

    fechas_guardadas = {item["fecha"] for item in historial}

    dia = fecha_inicio
    nuevos = 0

    while dia <= hoy:
        fecha_str = dia.strftime("%Y-%m-%d")

        if fecha_str not in fechas_guardadas:
            datos = extraer_fecha(dia)
            if datos:
                historial.append(datos)
                nuevos += 1

        dia = dia.replace(day=dia.day + 1) if dia.day < 28 else dia + timedelta(days=1)

    if nuevos > 0:
        historial.sort(key=lambda x: x["fecha"])
        guardar_json(ARCHIVO_HISTORIAL, historial)
        print("Historial actualizado:", nuevos, "nuevos sorteos.")
    else:
        print("Historial ya estaba completo.")

# ==========================================
# PUNTO DE ENTRADA
# ==========================================

if __name__ == "__main__":
    # Importamos verificación de meses
    from verificar_mes_turista import verificar_dos_meses

    verificar_dos_meses()      # Completa mes actual + anterior
    actualizar_historial()     # Completa todo el historial