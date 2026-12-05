import subprocess
import sys
import time
from datetime import datetime

PROCESOS = [
    "carga_datos.py",    
    "descarga_salida.py",
    "importar_mysql.py",
    "pares_frecuentes.py",
    "pares_no_frecuentes.py",
    "pares_por_anio.py",
    "multi_ranking.py",
    "multi_objetivos.py",
    "quiniela.py"
]

def ejecutar(script):

    print("\n" + "=" * 70)
    print(f"Ejecutando: {script}")
    print("=" * 70)

    inicio = time.time()

    try:

        resultado = subprocess.run(
            [sys.executable, script],
            capture_output=True,
            text=True
        )

        duracion = time.time() - inicio

        if resultado.stdout:
            print(resultado.stdout)

        if resultado.stderr:
            print(resultado.stderr)

        if resultado.returncode != 0:
            print(f"\n❌ Error en {script}")
            return False

        print(f"✅ Finalizado ({duracion:.2f} s)")
        return True

    except Exception as e:
        print(f"\n❌ Excepción en {script}")
        print(e)
        return False


def main():

    print("\n")
    print("=" * 70)
    print("ACTUALIZADOR DE QUINELA")
    print("=" * 70)

    print(
        f"Inicio: "
        f"{datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    )

    inicio_total = time.time()

    exitos = 0

    for script in PROCESOS:

        resultado = ejecutar(script)

        if not resultado:
            print("\n⛔ Proceso interrumpido.")
            sys.exit(1)

        exitos += 1

    tiempo_total = time.time() - inicio_total

    print("\n")
    print("=" * 70)
    print("✅ ACTUALIZACIÓN COMPLETADA")
    print("=" * 70)

    print(f"Procesos ejecutados: {exitos}")
    print(f"Duración total: {tiempo_total:.2f} segundos")

    print(
        f"Fin: "
        f"{datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    )


if __name__ == "__main__":
    main()