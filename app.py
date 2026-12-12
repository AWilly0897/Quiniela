from flask import Flask, render_template, request, send_from_directory
from de29pares1 import analizar
from datos_provincia import PROVINCIA
from datos_cordoba import CORDOBA

app = Flask(__name__)


print("ESTE ES MI APP.PY")
print(app.url_map)


@app.route("/", methods=["GET", "POST"])
def inicio():

    resultado = ""

    if request.method == "POST":

        par = request.form["par"].strip()

        resultado = analizar(par)

    return render_template(
        "index.html",
        resultado=resultado
    )

@app.route("/pares_frecuentes")
def pares_frecuentes():
    return render_template("pares_frecuentes.html")

@app.route("/pares_no_frecuentes")
def pares_no_frecuentes():
    return render_template("pares_no_frecuentes.html")

@app.route("/pares_por_anio")
def pares_por_anio():
    return render_template("pares_por_anio.html")

@app.route("/multi_ranking")
def multi_ranking():
    return render_template("multi_ranking.html")

@app.route("/multi_objetivos")
def multi_objetivos():
    return render_template("multi_objetivos.html")

@app.route("/quiniela")
def quiniela():
    return render_template("quiniela.html")

@app.route("/provincia")
def provincia():

    fecha = request.args.get("fecha", "2026-12-10")
    turno = request.args.get("turno", "Previa")

    numeros = PROVINCIA.get(fecha, {}).get(turno, [])

    premios = []

    for posicion, numero in enumerate(numeros, start=1):
        premios.append({
            "posicion": posicion,
            "numero": numero
        })

    return render_template(
        "provincia.html",
        premios=premios,
        fecha=fecha,
        turno=turno,
        fechas=sorted(PROVINCIA.keys(), reverse=True)
    )
@app.route("/cordoba")
def cordoba():

    fecha = request.args.get("fecha", "2026-12-10")
    turno = request.args.get("turno", "Previa")

    numeros = CORDOBA.get(fecha, {}).get(turno, [])

    premios = []

    for posicion, numero in enumerate(numeros, start=1):
        premios.append({
            "posicion": posicion,
            "numero": numero
        })

    return render_template(
        "cordoba.html",
        premios=premios,
        fecha=fecha,
        turno=turno,
        fechas=sorted(CORDOBA.keys(), reverse=True)
    )

if __name__ == "__main__":
    app.run(debug=False)


    
