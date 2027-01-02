import json
from datetime import date, timedelta
from pathlib import Path

# Importamos funciones del extractor principal
from extraer_cordoba_turista import extraer_fecha, guardar_json, ARCHIVO_HISTORIAL


# -------------------------------
# CARGAR HISTORIAL
# -------------------------------
def cargar_historial():
    if not ARCHIVO_HISTORIAL.exists():
        return []
    with open(ARCHIVO_HISTORIAL, "r", encoding="utf-8") as f:
        return json.load(f)


# -------------------------------
# GENERAR TODAS LAS FECHAS DE UN MES
# -------------------------------
def generar_fechas_mes(anio, mes):
    fechas = []
    dia = date(anio, mes, 1)
    while dia.month == mes:
        fechas.append(dia)
        dia += timedelta(days=1)
    return fechas


# -------------------------------
# COMPLETAR LOS DÍAS FALTANTES DE UN MES
# -------------------------------
def completar_mes(anio, mes, historial):
    fechas_guardadas = {item["fecha"] for item in historial}
    fechas_mes = generar_fechas_mes(anio, mes)

    nuevos = 0

    for fecha_dt in fechas_mes:
        fecha_texto = fecha_dt.strftime("%Y-%m-%d")

        # Si ya está guardado, seguimos
        if fecha_texto in fechas_guardadas:
            continue

        print(f"Verificando {fecha_texto}…")

        datos = extraer_fecha(fecha_dt)

        if datos:
            historial.append(datos)
            nuevos += 1
            print("Recuperado:", datos["numeros"])
        else:
            print("No hubo sorteo ese día.")

    return nuevos


# -------------------------------
# VERIFICAR MES ACTUAL
# -------------------------------
def verificar_mes_completo():
    historial = cargar_historial()

    hoy = date.today()
    anio = hoy.year
    mes = hoy.month

    nuevos = completar_mes(anio, mes, historial)

    if nuevos > 0:
        historial.sort(key=lambda x: x["fecha"])
        guardar_json(ARCHIVO_HISTORIAL, historial)
        print("Huecos completados este mes:", nuevos)
    else:
        print("No había huecos este mes.")


# -------------------------------
# VERIFICAR MES ANTERIOR
# -------------------------------
def verificar_mes_anterior():
    historial = cargar_historial()

    hoy = date.today()
    anio = hoy.year
    mes = hoy.month

    # Calcular mes anterior
    if mes == 1:
        mes_anterior = 12
        anio_anterior = anio - 1
    else:
        mes_anterior = mes - 1
        anio_anterior = anio

    nuevos = completar_mes(anio_anterior, mes_anterior, historial)

    if nuevos > 0:
        historial.sort(key=lambda x: x["fecha"])
        guardar_json(ARCHIVO_HISTORIAL, historial)
        print("Huecos completados mes anterior:", nuevos)
    else:
        print("No había huecos en el mes anterior.")


# -------------------------------
# FUNCIÓN FINAL: VERIFICAR DOS MESES
# -------------------------------
def verificar_dos_meses():
    print("Verificando mes actual…")
    verificar_mes_completo()

    print("Verificando mes anterior…")
    verificar_mes_anterior()