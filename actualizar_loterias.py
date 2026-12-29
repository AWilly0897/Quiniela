import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# ==========================================
# CONFIGURACION
# ==========================================

CARPETA = Path(__file__).resolve().parent

PROCESOS = [
    "extraer_loteria.py",
    "guardar_mysql.py",

    # Cordoba La Turista
    "extraer_cordoba_turista.py",
    "guardar_cordoba_turista_mysql.py",

    # Otros juegos
    "extraer_telekino.py",
    "extraer_quini6.py",
    "extraer_brinco.py",
    "extraer_loto.py",
    "extraer_loto5.py",
    "extraer_poceada.py",

    # Sincronizacion con Render
    "migrar_postgres.py"
]



# ==========================================
# EJECUTAR CADA PROGRAMA
# ==========================================

def ejecutar(script):

    ruta = CARPETA / script

    print("\n" + "=" * 60)
    print(f"Ejecutando: {script}")
    print("=" * 60)

    if not ruta.is_file():
        print(f"ERROR: No existe {script}")
        return False

    inicio = time.time()

    try:
        resultado = subprocess.run(
            [sys.executable, str(ruta)],
            cwd=str(CARPETA),
            text=True,
            capture_output=True,
            errors="replace"
        )

        if resultado.stdout:
            print(resultado.stdout)

        if resultado.stderr:
            print(resultado.stderr)

        if resultado.returncode != 0:
            print(f"ERROR EN {script}")
            return False

        duracion = time.time() - inicio

        print(f"{script} finalizado correctamente")
        print(f"Duracion: {duracion:.2f} segundos")

        return True

    except Exception as error:

        print(f"Error ejecutando {script}: {error}")
        return False


# ==========================================
# PROCESO PRINCIPAL
# ==========================================

def main():

    print("\n" + "=" * 60)
    print("ACTUALIZADOR DE LAS SIETE LOTERIAS")
    print("=" * 60)

    print(
        "Fecha y hora:",
        datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    )

    inicio_total = time.time()

    for script in PROCESOS:

        if not ejecutar(script):

            print("\nACTUALIZACION INTERRUMPIDA")
            print("Los procesos siguientes no se ejecutaron.")

            return 1

    duracion = time.time() - inicio_total

    print("\n" + "=" * 60)
    print("ACTUALIZACION COMPLETADA")
    print("=" * 60)

    print("Extraccion: finalizada")
    print("MySQL: proceso finalizado")
    print("PostgreSQL: proceso finalizado")

    print(f"Duracion total: {duracion:.2f} segundos")

    print(
        "Finalizacion:",
        datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    )

    return 0


# ==========================================
# INICIO
# ==========================================

if __name__ == "__main__":
    sys.exit(main())