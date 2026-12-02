from flask import Flask, render_template, request, send_from_directory
from de29pares1 import analizar

app = Flask(__name__)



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

if __name__ == "__main__":
    app.run(debug=False)


    
