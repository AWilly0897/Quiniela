import pymysql
import config

from descarga_salida import data


conexion = pymysql.connect(
    host=config.HOST,
    port=config.PORT,
    user=config.USER,
    password=config.PASSWORD,
    database=config.DATABASE
)

print("Conectado")

cursor = conexion.cursor()

print("Cursor creado")

insertados = 0
omitidos = 0


for fila in data:

    anio = int(fila[0])
    mes = int(fila[1])
    dia = int(fila[2])
    dia_semana = fila[3].strip()

    digitos = []

    for numero in fila[4:]:

        numero = str(numero).zfill(4)

        digitos.extend([
            int(numero[0]),
            int(numero[1]),
            int(numero[2]),
            int(numero[3])
        ])

    sql = """
    INSERT IGNORE INTO datos(
        anio,
        mes,
        dia,
        dia_de_la_semana,

        pum,
        pc,
        pd,
        pu,

        prum,
        prc,
        prd,
        pru,

        mum,
        mc,
        md,
        mu,

        vum,
        vc,
        vd,
        vu,

        num,
        nc,
        nd,
        nu
    )
    VALUES(
        %s,%s,%s,%s,

        %s,%s,%s,%s,

        %s,%s,%s,%s,

        %s,%s,%s,%s,

        %s,%s,%s,%s,

        %s,%s,%s,%s
    );
    """

    valores = (
        anio,
        mes,
        dia,
        dia_semana,

        digitos[0],
        digitos[1],
        digitos[2],
        digitos[3],

        digitos[4],
        digitos[5],
        digitos[6],
        digitos[7],

        digitos[8],
        digitos[9],
        digitos[10],
        digitos[11],

        digitos[12],
        digitos[13],
        digitos[14],
        digitos[15],

        digitos[16],
        digitos[17],
        digitos[18],
        digitos[19]
    )

    cursor.execute(sql, valores)

    if cursor.rowcount == 1:
        insertados += 1
        print(
            f"Insertado {anio}-{mes:02d}-{dia:02d}"
        )
    else:
        omitidos += 1
        print(
            f"Omitido {anio}-{mes:02d}-{dia:02d}"
        )

conexion.commit()

cursor.close()
conexion.close()

print()
print("PROCESO FINALIZADO")
print("=" * 40)
print("Insertados:", insertados)
print("Omitidos  :", omitidos)
print("=" * 40)