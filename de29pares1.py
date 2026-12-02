import pandas as pd
from descarga_salida import data

def analizar(par_objetivo):

    # ============================
    # 1. Crear DataFrame
    # ============================
    df = pd.DataFrame(
        data,
        columns=[
            "anio",
            "mes",
            "dia",
            "dia_semana",
            "valor1",
            "valor2",
            "valor3",
            "valor4",
            "valor5"
        ]
    )

    # ============================
    # 2. Limpiar espacios
    # ============================
    df["anio"] = df["anio"].str.strip().astype(int)
    df["mes"] = df["mes"].str.strip().astype(int)
    df["dia"] = df["dia"].str.strip().astype(int)
    df["dia_semana"] = df["dia_semana"].str.strip()

    # ============================
    # 3. Crear fecha y weekday
    # ============================
    df["fecha"] = pd.to_datetime(
        df["anio"].astype(str)
        + "-"
        + df["mes"].astype(str)
        + "-"
        + df["dia"].astype(str)
    )

    df["weekday"] = df["fecha"].dt.weekday

    # Excluir domingos
    df = df[df["weekday"] != 6]

    # ============================
    # 4. Extraer pares
    # ============================
    for i in range(1, 6):
        df[f"par{i}"] = df[f"valor{i}"].astype(str).str[-2:]

    # ============================
    # 5. Generar bloques
    # ============================
    bloques = []

    i = 0

    while i < len(df):

        fila = df.iloc[i]

        pares = [fila[f"par{j}"] for j in range(1, 6)]

        if par_objetivo in pares:

            bloque = [fila]

            j = i + 1

            while j < len(df) and len(bloque) < 6:

                fila_sig = df.iloc[j]

                pares_sig = [
                    fila_sig[f"par{k}"]
                    for k in range(1, 6)
                ]

                bloque.append(fila_sig)

                if par_objetivo in pares_sig and len(bloque) > 1:

                    bloques.append(bloque[:-1])

                    bloque = [fila_sig]

                j += 1

            bloques.append(bloque)

            i = j

        else:
            i += 1

    # ============================
    # 6. Ranking
    # ============================
    lista_pares = []

    for bloque in bloques:

        for row in bloque:

            for i in range(1, 6):

                par = row[f"par{i}"]

                if par != par_objetivo:
                    lista_pares.append(par)

    if len(lista_pares) > 0:

        conteo = (
            pd.Series(lista_pares)
            .value_counts()
            .reset_index()
        )

        conteo.columns = [
            "par",
            "repeticiones"
        ]

        total_tablas = len(bloques)

        conteo["porcentaje"] = (
            conteo["repeticiones"]
            * 100
            / total_tablas
        ).round(2)

    else:

        conteo = pd.DataFrame(
            columns=[
                "par",
                "repeticiones",
                "porcentaje"
            ]
        )

    # ============================
    # 7. Generar salida texto
    # ============================
    salida = []

    salida.append("=== BLOQUES GENERADOS ===")
    salida.append("")

    for idx, bloque in enumerate(bloques, start=1):

        salida.append(
            f"Bloque {idx} "
            f"(inicia {bloque[0]['fecha'].date()})"
        )

        for row in bloque:

            pares = [
                row[f"par{i}"]
                for i in range(1, 6)
            ]

            dia = row['dia_semana']

            salida.append(
                    f"{row['fecha'].date()} ({dia:<10}) : {pares}"
    )

        salida.append("")

    salida.append("")
    salida.append("=== RANKING ===")
    salida.append(f"Objetivo: {par_objetivo}")
    salida.append("")

    if len(conteo) > 0:

        for idx, row in conteo.iterrows():

                salida.append(
                    f"{idx+1:02d}. "
                    f"Par {row['par']} | "
                    f"Reps: {int(row['repeticiones']):02d} | "
                    f"{row['porcentaje']:,.2f}%"
                )
    else:

        salida.append(
            "No se encontraron resultados."
        )

    # ============================
    # 8. Guardar archivo
    # ============================
    with open(
        "29pares.txt",
        "w",
        encoding="utf-8"
    ) as f:

        f.write("\n".join(salida))

    return "\n".join(salida)